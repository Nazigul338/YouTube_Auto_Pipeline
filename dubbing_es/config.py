"""Дубляждын жөндөөлөрү (баары бир жерде)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env(name: str, default: str) -> str:
    v = os.environ.get(name, "").strip()
    return v or default


@dataclass
class DubConfig:
    # Whisper (faster-whisper). medium.en — сапат/ылдамдык тең салмагы CPU'да.
    whisper_model: str = field(default_factory=lambda: _env("DUB_WHISPER_MODEL", "medium.en"))
    qa_whisper_model: str = field(default_factory=lambda: _env("DUB_QA_WHISPER_MODEL", "small"))
    # Demucs: үн менен фонду (музыка + эффекттер) бөлөт
    demucs_model: str = field(default_factory=lambda: _env("DUB_DEMUCS_MODEL", "htdemucs"))
    # Котормо: gemini (акысыз, демейки) | claude (ANTHROPIC_API_KEY керек)
    translator: str = field(default_factory=lambda: _env("DUB_TRANSLATOR", "gemini"))
    claude_model: str = field(default_factory=lambda: _env("DUB_CLAUDE_MODEL", "claude-opus-5-5"))
    claude_effort: str = field(default_factory=lambda: _env("DUB_CLAUDE_EFFORT", "high"))
    chunk_units: int = 100           # 12 мүн видео (≈90 фраза) = 1 котормо суроосу (мурун 40 → 3 суроо)
    # Gemini TTS (акысыз деңгээл). Orus — бекем, табигый эркек үн (мурунку үн лабораториясында дикция 99%)
    voice_id: str = field(default_factory=lambda: _env("DUB_VOICE_ID", "Orus"))
    tts_model: str = field(default_factory=lambda: _env("DUB_TTS_MODEL", "gemini-3.8-flash-tts"))
    tts_block_chars: int = field(default_factory=lambda: int(_env("DUB_TTS_BLOCK_CHARS", "3000")))  # ≈3.3 мүн үн/суроо; 12 мүн видео ≈4 суроо (мурун 1500 → 8)
    align_whisper_model: str = field(default_factory=lambda: _env("DUB_ALIGN_WHISPER_MODEL", "small"))
    # Испанча TTS болжолдуу ылдамдыгы (символ/сек) — котормонун көлөмүн пландоо үчүн гана
    es_chars_per_sec: float = 14.5
    # Синхрон
    lead: float = 0.15          # үн англисче сүйлөмдөн бир аз эрте башталышы мүмкүн
    gap: float = 0.08           # эки фразанын ортосундагы минималдуу тыныштык
    borrow: float = 0.35        # кийинки фразанын башталышына чейин «карызга» алса болот
    max_tempo: float = 1.15     # мындан тез — табигый эмес; ашса котормо кыскартылат
    hard_tempo: float = 1.22    # акыркы чек (кыскартуудан кийин да ашса)
    max_drift: float = 1.0      # фраза баштапкы убакытынан канча кечиксе QA FAIL
    # Видеого күйгүзүлгөн англисче текст: auto (табылса алмаштырат) | off
    burned_text: str = field(default_factory=lambda: _env("DUB_BURNED_TEXT", "auto"))
    # Аралаштыруу
    target_lufs: float = -14.0
    voice_lufs: float = -16.0
    sample_rate: int = 48000
    # QA босоголору
    min_back_asr_recall: float = 0.85
    min_speech_coverage: float = 0.80
    warn_speech_coverage: float = 0.90
    max_residual_en: float = 0.08
    warn_residual_en: float = 0.03
    max_av_diff: float = 0.10
    min_align_coverage: float = 0.85     # TTS блогу ↔ текст дал келүүсү
    min_placement_heard: float = 0.90    # фразалардын канчасы өз ордунда угулат (кайра угуу)
    min_voice_over_bg: float = 6.0       # LU: үн фондон канчалык катуу
    lufs_tolerance: float = 1.5
