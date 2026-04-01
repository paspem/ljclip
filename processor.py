import os
import re
import json
import math
import subprocess
import traceback
from pathlib import Path
from .moment_detector import MomentDetector
from .subtitle_generator import SubtitleGenerator


class VideoProcessor:
    def __init__(self, job_id, job_manager):
        self.job_id = job_id
        self.jm = job_manager
        self.output_dir = Path("outputs") / job_id
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _update(self, stage, progress, **kw):
        self.jm.update(self.job_id, stage=stage, progress=progress, **kw)
        print(f"[{self.job_id}] [{progress}%] {stage}")

    def run(self, url, options):
        try:
            self.jm.update(self.job_id, status="running")
            # ── 1. Get video info ──────────────────────────────────────
            self._update("🔍 Mengambil info video...", 5)
            info = self._get_video_info(url)
            title = info.get("title", "video")
            duration = info.get("duration", 0)
            thumbnail = info.get("thumbnail", "")
            self.jm.update(
                self.job_id,
                video_title=title,
                video_duration=duration,
                thumbnail=thumbnail,
            )

            # ── 2. Download video ──────────────────────────────────────
            self._update("⬇️ Mengunduh video...", 10)
            video_path = self._download_video(url)

            # ── 3. Extract audio ───────────────────────────────────────
            self._update("🎵 Mengekstrak audio...", 30)
            audio_path = self._extract_audio(video_path)

            # ── 4. Transcribe ──────────────────────────────────────────
            self._update("📝 Transkripsi audio (Whisper)...", 40)
            transcript = self._transcribe(audio_path)

            # ── 5. Detect moments ──────────────────────────────────────
            self._update("🤖 Mendeteksi momen penting...", 60)
            detector = MomentDetector()
            n_clips = int(options.get("n_clips", 5))
            clip_duration = int(options.get("clip_duration", 60))
            moments = detector.detect(transcript, duration, n_clips, clip_duration)

            if not moments:
                raise ValueError("Tidak ada momen penting yang terdeteksi.")

            # ── 6. Cut clips ───────────────────────────────────────────
            vertical = options.get("vertical", True)
            add_subtitle = options.get("subtitle", True)
            sub_gen = SubtitleGenerator(transcript) if add_subtitle else None

            for i, moment in enumerate(moments):
                pct = 65 + int((i / len(moments)) * 30)
                self._update(
                    f"✂️ Memotong clip {i+1}/{len(moments)}: {moment['title']}",
                    pct,
                )
                clip_path = self._cut_clip(
                    video_path, moment, i, vertical, sub_gen
                )
                self.jm.add_clip(
                    self.job_id,
                    {
                        "index": i + 1,
                        "title": moment["title"],
                        "score": round(moment["score"], 2),
                        "start": moment["start"],
                        "end": moment["end"],
                        "duration": round(moment["end"] - moment["start"], 1),
                        "filename": clip_path.name,
                        "url": f"/outputs/{self.job_id}/{clip_path.name}",
                        "reason": moment.get("reason", ""),
                    },
                )

            self._update("✅ Selesai!", 100, status="done")

        except Exception as e:
            tb = traceback.format_exc()
            print(f"[{self.job_id}] ERROR: {tb}")
            self.jm.update(
                self.job_id,
                status="error",
                error=str(e),
                stage=f"❌ Error: {str(e)}",
            )

    # ── Helpers ────────────────────────────────────────────────────────

    def _get_video_info(self, url):
        cmd = [
            "yt-dlp", "--dump-json", "--no-download",
            "--no-playlist", url,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            raise RuntimeError(f"yt-dlp gagal: {result.stderr[:300]}")
        return json.loads(result.stdout)

    def _download_video(self, url):
        out_tmpl = str(self.output_dir / "source.%(ext)s")
        cmd = [
            "yt-dlp",
            "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "--merge-output-format", "mp4",
            "--no-playlist",
            "-o", out_tmpl,
            url,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode != 0:
            raise RuntimeError(f"Download gagal: {result.stderr[:400]}")
        # find the downloaded file
        for f in self.output_dir.glob("source.*"):
            return f
        raise FileNotFoundError("File video tidak ditemukan setelah download")

    def _extract_audio(self, video_path):
        audio_path = self.output_dir / "audio.wav"
        cmd = [
            "ffmpeg", "-y", "-i", str(video_path),
            "-vn", "-acodec", "pcm_s16le",
            "-ar", "16000", "-ac", "1",
            str(audio_path),
        ]
        subprocess.run(cmd, capture_output=True, timeout=300, check=True)
        return audio_path

    def _transcribe(self, audio_path):
        try:
            import whisper
            model = whisper.load_model("base")
            result = model.transcribe(
                str(audio_path),
                word_timestamps=True,
                verbose=False,
            )
            return result
        except ImportError:
            return self._transcribe_fallback(audio_path)

    def _transcribe_fallback(self, audio_path):
        """Fallback: use faster-whisper or whisper-cpp via CLI."""
        try:
            result = subprocess.run(
                ["whisper", str(audio_path), "--model", "base",
                 "--output_format", "json", "--output_dir", str(self.output_dir)],
                capture_output=True, text=True, timeout=600,
            )
            json_path = self.output_dir / (audio_path.stem + ".json")
            if json_path.exists():
                with open(json_path) as f:
                    return json.load(f)
        except Exception:
            pass
        # Last resort: empty transcript (timestamp-based splitting)
        return {"segments": [], "text": ""}

    def _cut_clip(self, video_path, moment, index, vertical, sub_gen):
        start = moment["start"]
        end = moment["end"]
        safe_title = re.sub(r"[^a-zA-Z0-9_]", "_", moment["title"])[:30]
        out_name = f"clip_{index+1:02d}_{safe_title}.mp4"
        out_path = self.output_dir / out_name

        # Build ffmpeg filter chain
        filters = []
        if vertical:
            # Crop to 9:16 centered
            filters.append(
                "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black"
            )

        # Add subtitle burn-in
        if sub_gen:
            srt_path = self.output_dir / f"clip_{index+1:02d}.srt"
            sub_gen.write_srt(srt_path, start, end)
            escaped = str(srt_path).replace("\\", "/").replace(":", "\\:")
            subtitle_filter = (
                f"subtitles={escaped}:force_style='"
                "FontName=Arial,FontSize=14,PrimaryColour=&H00FFFFFF,"
                "OutlineColour=&H00000000,Outline=2,Bold=1,"
                "MarginV=40,Alignment=2'"
            )
            filters.append(subtitle_filter)

        vf_str = ",".join(filters) if filters else None

        cmd = [
            "ffmpeg", "-y",
            "-ss", str(start),
            "-to", str(end),
            "-i", str(video_path),
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "128k",
        ]
        if vf_str:
            cmd += ["-vf", vf_str]
        cmd.append(str(out_path))

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg clip gagal: {result.stderr[-300:]}")
        return out_path
