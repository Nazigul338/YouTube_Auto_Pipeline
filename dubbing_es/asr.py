"""Whisper (faster-whisper) — сөз деңгээлиндеги убакыт белгилери менен."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path

from . import media

_MODELS: dict = {}


@dataclass
class Word:
    w: str
    start: float
    end: float
    prob: float = 1.0


@dataclass
class Unit:
    """Бир дубляж фразасы (англисче сүйлөм/фраза + анын убактысы)."""
    id: int
    start: float
    end: float
    en: str
    es: str = ""
    delivery: str = ""      # дикторго актёрдук көрсөтмө (эмоция/темп)

    @property
    def dur(self) -> float:
        return self.end - self.start

    def to_dict(self) -> dict:
        return asdict(self)


def _model(name: str):
    if name not in _MODELS:
        from faster_whisper import WhisperModel
        _MODELS[name] = WhisperModel(name, device="cpu", compute_type="int8")
    return _MODELS[name]


def transcribe(path: Path, model: str = "medium.en", language: str = "en",
               vad: bool = True) -> list[Word]:
    audio = media.decode(path, 16000, 1)
    segs, _ = _model(model).transcribe(
        audio, language=language, word_timestamps=True, beam_size=5, vad_filter=vad,
        vad_parameters={"min_silence_duration_ms": 400}, condition_on_previous_text=False)
    out: list[Word] = []
    for s in segs:
        for w in s.words or []:
            t = w.word.strip()
            if t:
                out.append(Word(t, float(w.start), float(w.end), float(getattr(w, "probability", 1.0))))
    return out


def detect_language(path: Path, model: str = "small") -> tuple[str, float]:
    """Аудионун башкы ~60 секундунун тили (multilingual Whisper). -> (код, ыктымалдык)"""
    audio = media.decode(path, 16000, 1)
    _, info = _model(model).transcribe(audio[: 16000 * 60], beam_size=1, vad_filter=True)
    return info.language, float(info.language_probability)


END_RE = re.compile(r"[.!?…]['\")\]]*$")
SOFT_RE = re.compile(r"[,;:—–-]['\")\]]*$")


def build_units(words: list[Word], max_pause: float = 0.7, soft_max: float = 7.0,
                hard_max: float = 14.0) -> list[Unit]:
    """Сөздөрдү дубляж фразаларына бөлөт: тыныштык, сүйлөм аягы же узундук боюнча."""
    units: list[Unit] = []
    cur: list[Word] = []

    def flush():
        if cur:
            units.append(Unit(len(units) + 1, round(cur[0].start, 3), round(cur[-1].end, 3),
                              " ".join(w.w for w in cur).strip()))
            cur.clear()

    for w in words:
        if cur:
            pause = w.start - cur[-1].end
            dur = cur[-1].end - cur[0].start
            last = cur[-1].w
            if (pause > max_pause or (END_RE.search(last) and (pause > 0.25 or dur > 4.0))
                    or (dur > soft_max and (END_RE.search(last) or SOFT_RE.search(last)))
                    or dur > hard_max):
                flush()
        cur.append(w)
    flush()
    return units
