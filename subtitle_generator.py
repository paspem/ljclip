"""
Subtitle Generator — membuat file SRT dari output Whisper
lalu dibakar ke video dengan FFmpeg.
"""

import re
from pathlib import Path
from typing import Dict, Any, Optional


def _fmt_time(seconds: float) -> str:
    """Convert seconds to SRT timestamp: HH:MM:SS,mmm"""
    s = max(0, seconds)
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = int(s % 60)
    ms = int(round((s - int(s)) * 1000))
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"


class SubtitleGenerator:
    def __init__(self, transcript: Dict[str, Any]):
        self.transcript = transcript
        self._entries = self._build_entries()

    def _build_entries(self):
        """Build list of (start, end, text) from word-level or segment-level data."""
        entries = []

        segments = self.transcript.get("segments", [])
        for seg in segments:
            words = seg.get("words", [])
            if words:
                # Word-level: group into ~5-word subtitle lines
                group = []
                for w in words:
                    group.append(w)
                    if len(group) >= 5:
                        t_start = group[0].get("start", 0)
                        t_end = group[-1].get("end", t_start + 1)
                        text = " ".join(
                            w.get("word", "").strip() for w in group
                        ).strip()
                        if text:
                            entries.append((t_start, t_end, text))
                        group = []
                if group:
                    t_start = group[0].get("start", 0)
                    t_end = group[-1].get("end", t_start + 1)
                    text = " ".join(
                        w.get("word", "").strip() for w in group
                    ).strip()
                    if text:
                        entries.append((t_start, t_end, text))
            else:
                # Segment-level: wrap long lines
                t_start = seg.get("start", 0)
                t_end = seg.get("end", t_start + 2)
                text = seg.get("text", "").strip()
                if text:
                    # Split into max 40-char lines
                    for chunk in self._chunk_text(text, max_chars=40):
                        dur = (t_end - t_start) / max(
                            1, len(self._chunk_text(text, 40))
                        )
                        entries.append((t_start, t_start + dur, chunk))
                        t_start += dur

        return entries

    def _chunk_text(self, text: str, max_chars: int = 40):
        words = text.split()
        lines = []
        current = []
        for w in words:
            if sum(len(x) + 1 for x in current) + len(w) > max_chars and current:
                lines.append(" ".join(current))
                current = [w]
            else:
                current.append(w)
        if current:
            lines.append(" ".join(current))
        return lines

    def write_srt(self, path: Path, clip_start: float, clip_end: float):
        """Write SRT file for a given clip window (timestamps adjusted to clip-relative)."""
        relevant = [
            (s, e, t) for (s, e, t) in self._entries
            if s >= clip_start and e <= clip_end + 1
        ]

        with open(path, "w", encoding="utf-8") as f:
            for i, (s, e, text) in enumerate(relevant, 1):
                adj_s = s - clip_start
                adj_e = min(e - clip_start, clip_end - clip_start)
                f.write(f"{i}\n")
                f.write(f"{_fmt_time(adj_s)} --> {_fmt_time(adj_e)}\n")
                f.write(f"{text}\n\n")
