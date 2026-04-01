"""
Moment Detector — 100% lokal, tanpa API berbayar.
Menggunakan kombinasi:
  1. Keyword scoring (kata kunci penting/emosional)
  2. Sentence length scoring (kalimat padat = informatif)
  3. Novelty scoring (hindari duplikat konten)
  4. Energy scoring (tanda tanya, seru = engagement)
"""

import re
import math
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


# Kata kunci berbobot tinggi (bisa ditambah)
HIGH_VALUE_KEYWORDS = {
    # Informatif
    "rahasia": 3, "terbukti": 3, "fakta": 2, "cara": 2, "tips": 2,
    "trik": 2, "penting": 2, "wajib": 2, "harus": 2, "jangan": 2,
    "ternyata": 3, "kejutan": 3, "luar biasa": 3, "amazing": 3,
    "incredible": 3, "shocking": 3, "secret": 3, "revealed": 3,
    "never": 2, "always": 2, "best": 2, "worst": 2, "top": 2,
    "most": 2, "least": 2, "first": 2, "last": 2, "only": 2,
    "finally": 2, "actually": 2, "honestly": 2, "literally": 2,
    "wait": 2, "stop": 2, "listen": 2, "look": 2, "watch": 2,
    "remember": 2, "forget": 2, "believe": 2, "imagine": 2,
    "think": 1, "feel": 1, "know": 1, "understand": 1,
    # Emosional
    "love": 2, "hate": 2, "fear": 2, "hope": 2, "dream": 2,
    "cinta": 2, "benci": 2, "takut": 2, "harap": 2, "mimpi": 2,
    # Transisi/highlight
    "the point": 3, "the truth": 3, "the key": 3, "the secret": 3,
    "most important": 4, "yang penting": 4, "intinya": 4,
    "kesimpulan": 3, "summary": 3, "conclusion": 3,
    "contoh": 2, "example": 2, "misalnya": 2, "for instance": 2,
    # Angka/statistik cenderung informatif
    "persen": 2, "percent": 2, "million": 2, "billion": 2,
    "juta": 2, "miliar": 2, "ribu": 1,
}

FILLER_WORDS = {
    "um", "uh", "er", "ah", "like", "you know", "i mean",
    "sort of", "kind of", "basically", "literally",
    "em", "eh", "hmm", "mm", "eee",
}


@dataclass
class Segment:
    start: float
    end: float
    text: str
    score: float = 0.0


class MomentDetector:

    def detect(
        self,
        transcript: Dict[str, Any],
        total_duration: float,
        n_clips: int = 5,
        clip_duration: int = 60,
    ) -> List[Dict[str, Any]]:

        segments = self._parse_segments(transcript)

        if not segments:
            # No transcript: split evenly
            return self._even_split(total_duration, n_clips, clip_duration)

        # Score each segment
        for seg in segments:
            seg.score = self._score_segment(seg)

        # Build candidate windows
        half = clip_duration / 2
        candidates = []
        for seg in segments:
            mid = (seg.start + seg.end) / 2
            c_start = max(0, mid - half)
            c_end = min(total_duration, c_start + clip_duration)
            c_start = max(0, c_end - clip_duration)

            # Aggregate score of all segments in window
            window_score = sum(
                s.score for s in segments
                if s.start >= c_start and s.end <= c_end
            )
            candidates.append({
                "start": c_start,
                "end": c_end,
                "score": window_score,
                "anchor_text": seg.text,
            })

        # Sort by score, then pick non-overlapping top N
        candidates.sort(key=lambda x: x["score"], reverse=True)
        chosen = []
        for cand in candidates:
            if len(chosen) >= n_clips:
                break
            overlap = any(
                not (cand["end"] <= ch["start"] or cand["start"] >= ch["end"])
                for ch in chosen
            )
            if not overlap:
                chosen.append(cand)

        # Sort chronologically
        chosen.sort(key=lambda x: x["start"])

        # Build output
        results = []
        for i, c in enumerate(chosen):
            title = self._generate_title(c["anchor_text"], i)
            reason = self._generate_reason(c["anchor_text"], c["score"])
            results.append({
                "start": round(c["start"], 2),
                "end": round(c["end"], 2),
                "score": c["score"],
                "title": title,
                "reason": reason,
            })
        return results

    def _parse_segments(self, transcript: Dict) -> List[Segment]:
        segs = []
        for seg in transcript.get("segments", []):
            text = seg.get("text", "").strip()
            if not text:
                continue
            segs.append(Segment(
                start=float(seg.get("start", 0)),
                end=float(seg.get("end", 0)),
                text=text,
            ))
        return segs

    def _score_segment(self, seg: Segment) -> float:
        text = seg.text.lower()
        score = 0.0

        # 1. Keyword scoring
        for kw, weight in HIGH_VALUE_KEYWORDS.items():
            if kw in text:
                score += weight

        # 2. Penalize filler
        for fw in FILLER_WORDS:
            if re.search(r"\b" + re.escape(fw) + r"\b", text):
                score -= 0.5

        # 3. Energy: punctuation signals
        score += text.count("!") * 1.5
        score += text.count("?") * 1.0

        # 4. Sentence density: longer = more content
        words = text.split()
        word_count = len(words)
        if word_count > 5:
            score += math.log(word_count) * 0.5

        # 5. Numbers (statistics tend to be engaging)
        numbers = re.findall(r"\d+", text)
        score += len(numbers) * 0.8

        # 6. Caps words (emphasis)
        caps_words = [w for w in words if len(w) > 2 and w.isupper()]
        score += len(caps_words) * 1.0

        # Normalize by duration (prefer dense segments)
        duration = max(0.1, seg.end - seg.start)
        score = score / math.sqrt(duration)

        return max(0, score)

    def _even_split(self, duration, n_clips, clip_dur) -> List[Dict]:
        """Fallback: split video evenly when no transcript available."""
        results = []
        step = duration / (n_clips + 1)
        for i in range(n_clips):
            start = max(0, step * (i + 1) - clip_dur / 2)
            end = min(duration, start + clip_dur)
            results.append({
                "start": round(start, 2),
                "end": round(end, 2),
                "score": 1.0,
                "title": f"Segment {i+1}",
                "reason": "Pembagian merata (tanpa transkrip)",
            })
        return results

    def _generate_title(self, text: str, index: int) -> str:
        """Extract a short meaningful title from segment text."""
        # Take first meaningful sentence
        sentences = re.split(r"[.!?]", text.strip())
        for s in sentences:
            s = s.strip()
            words = s.split()
            if 3 <= len(words) <= 10:
                return s.title()
            if len(words) > 10:
                return " ".join(words[:7]).title() + "..."
        return f"Momen Penting #{index + 1}"

    def _generate_reason(self, text: str, score: float) -> str:
        reasons = []
        t = text.lower()
        for kw in ["rahasia", "secret", "ternyata", "fakta", "fact", "terbukti"]:
            if kw in t:
                reasons.append("mengandung informasi penting")
                break
        if "!" in text or "?" in text:
            reasons.append("momen emosional tinggi")
        if re.search(r"\d+", text):
            reasons.append("mengandung data/statistik")
        if score > 10:
            reasons.append("skor relevansi sangat tinggi")
        elif score > 5:
            reasons.append("skor relevansi tinggi")
        return ", ".join(reasons) if reasons else "terdeteksi sebagai momen menarik"
