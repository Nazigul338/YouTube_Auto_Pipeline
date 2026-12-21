"""Системанын жалпы жөндөөлөрү.

Бардык өзгөрмө параметрлер ушул жерде жана `niches/<ниша>.yaml` ичинде.
Код ичинде жолдор, моделдер же үн аттары катуу жазылбайт.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

NICHES_DIR = Path(__file__).parent / "niches"

# Жергиликтүү иштөө папкасы (GitHub Actions runner'де). Drive — storage.py аркылуу.
DEFAULT_DRIVE_ROOT = "work"


@dataclass
class Config:
    # --- Жолдор ---
    drive_root: str = DEFAULT_DRIVE_ROOT
    videos_dirname: str = "Videos"          # ар бир видеонун папкасы ушул жерде
    music_dirname: str = "Music"            # YouTube Audio Library'ден жүктөлгөн музыка

    # --- Видео ---
    width: int = 1920
    height: int = 1080
    fps: int = 30
    shot_min_sec: float = 2.5               # эреже 5: орточо ~3 сек,
    shot_max_sec: float = 3.5               # чеги ой/сүйлөмгө жараша жылат
    min_duration_sec: int = 490             # 8:10 — орто-реклама үчүн 8:00дөн ашык

    # --- Моделдер (ирети = артыкчылык; биринчиси иштебесе — кийинкиси) ---
    # Тизме probe сыноосунун жыйынтыгы боюнча (2026-11-16).
    # 3.7/3.6-flash сыноодо 29 мүнөт жооп бербей калган → тизмеде жок.
    text_models: tuple = ("gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite")
    tts_models: tuple = ("gemini-3.8-flash-tts", "gemini-2.5-flash-preview-tts")
    embed_model: str = "gemini-embedding-001"
    tts_voice: str = "Algenib"
    whisper_model: str = "small"            # GitHub runner: 4 CPU

    # --- Сценарий ---
    language: str = "ru"
    words_min: int = 1100
    words_max: int = 1200

    # --- Аудио ---
    voice_lufs: float = -14.0
    music_db: float = -20.0                 # музыка үнгө салыштырмалуу

    # --- Ниша ---
    niche: str = "motivation"
    niche_data: dict[str, Any] = field(default_factory=dict)

    @property
    def videos_root(self) -> Path:
        return Path(self.drive_root) / self.videos_dirname

    @property
    def music_root(self) -> Path:
        return Path(self.drive_root) / self.music_dirname


def load_niche(name: str) -> dict[str, Any]:
    path = NICHES_DIR / f"{name}.yaml"
    if not path.exists():
        available = sorted(p.stem for p in NICHES_DIR.glob("*.yaml"))
        raise FileNotFoundError(
            f"'{name}' нишасы табылган жок. Бар нишалар: {available}"
        )
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_config(niche: str = "motivation", drive_root: str | None = None,
                **overrides: Any) -> Config:
    """Нишанын YAML файлын окуп, Config түзөт.

    Ырааттуулук: демейки маанилер → ниша YAML'дагы `config:` → overrides.
    """
    data = load_niche(niche)
    cfg = Config(niche=niche, niche_data=data)

    for key, value in (data.get("config") or {}).items():
        if not hasattr(cfg, key):
            raise KeyError(f"{niche}.yaml: белгисиз параметр '{key}'")
        setattr(cfg, key, value)

    apply_target_minutes(cfg)

    root = drive_root or os.environ.get("YTA_DRIVE_ROOT")
    if root:
        cfg.drive_root = root

    for key, value in overrides.items():
        if not hasattr(cfg, key):
            raise KeyError(f"Белгисиз параметр: '{key}'")
        setattr(cfg, key, value)
    return cfg


WPM_TARGET = 148   # Gemini TTS (Algenib) орточо ылдамдыгы, сөз/мүн (Video_007 өлчөмү)


def apply_target_minutes(cfg: Config) -> bool:
    """YTA_TARGET_MINUTES=2 → кыска видео: сөз саны жана минималдуу узактык ошого жараша (1–15 мүн).

    Бош/жок болсо — ниша профили өзгөрүүсүз (8 мүн). Туура эмес маани — жимжирт эмес, ката."""
    raw = os.environ.get("YTA_TARGET_MINUTES", "").strip()
    if not raw:
        return False
    try:
        m = float(raw.replace(",", "."))
    except ValueError:
        raise ValueError(f"YTA_TARGET_MINUTES='{raw}' — сан керек (мис. 2)")
    if not 1 <= m <= 15:
        raise ValueError(f"YTA_TARGET_MINUTES={m}: 1–15 мүнөт аралыгында болушу керек")
    mid = m * WPM_TARGET
    cfg.words_min = int(mid * 0.95)
    cfg.words_max = int(mid * 1.08)
    cfg.min_duration_sec = int(m * 60 * 0.92)      # 2 мүн → 1:50
    return True


def get_secret(name: str) -> str | None:
    """API ачкычын чөйрө өзгөрмөсүнөн алуу (GitHub Secrets → env).

    Ачкычтар эч качан кодго, логго же Drive'га жазылбайт.
    """
    value = os.environ.get(name, "").strip()
    return value or None
