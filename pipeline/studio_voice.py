"""Сырткы (aiTrends 2D Studio) видеолору үчүн Gemini TTS үнүн чыгаруу.

Ачкыч: MOTIVATION_TTS_API_KEY (GitHub Secret) — логго/файлга жазылбайт (fp гана).
Текст КЫСКАРТЫЛБАЙТ: узун текст сүйлөмдөр боюнча бөлүнүп, баары окулат, паузалар менен бириктирилет.
Чыгуу: out/voice.wav + out/voice.mp3 + out/report.json
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

MAX_CHARS = 1500  # бир TTS суроосуна


def split_text(text: str, max_chars: int = MAX_CHARS) -> list[str]:
    """Сүйлөм чек араларында бөлөт; бир да белги жоголбойт (' '.join(parts) == нормалдаштырылган текст)."""
    text = re.sub(r"\s+", " ", text).strip()
    sents = re.split(r"(?<=[.!?…])\s+", text)
    parts, cur = [], ""
    for s in sents:
        while len(s) > max_chars:  # өтө узун сүйлөм: үтүр/боштук боюнча
            cut = s.rfind(",", 0, max_chars)
            cut = cut if cut > 0 else s.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            if cur:
                parts.append(cur)
                cur = ""
            parts.append(s[:cut + 1].strip())
            s = s[cut + 1:].strip()
        if cur and len(cur) + 1 + len(s) > max_chars:
            parts.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        parts.append(cur)
    return [p for p in parts if p]


def main() -> int:
    key = os.environ.get("MOTIVATION_TTS_API_KEY", "").strip()
    if not key:
        print("::error::MOTIVATION_TTS_API_KEY secret жок")
        return 1
    text = os.environ.get("VOICE_TEXT", "").strip()
    if not text and os.environ.get("VOICE_TEXT_FILE"):
        text = Path(os.environ["VOICE_TEXT_FILE"]).read_text(encoding="utf-8").strip()
    if not text:
        print("::error::VOICE_TEXT бош")
        return 1
    lang = os.environ.get("VOICE_LANG", "English")
    voice = os.environ.get("VOICE_NAME", "Algenib")
    out = Path(os.environ.get("VOICE_OUT", "out"))
    out.mkdir(parents=True, exist_ok=True)

    from .config import Config
    from .gemini import Gemini

    g = Gemini(key, text_models=[], tts_models=list(Config.__dataclass_fields__["tts_models"].default), log=print)
    parts = split_text(text)
    print(f"текст: {len(text.split())} сөз → {len(parts)} TTS суроо ({lang}, {voice})")
    pcm_all, rate, gap = [], 24000, None
    for i, p in enumerate(parts, 1):
        pcm, rate = g.tts(p, voice=voice, style="calm, steady documentary narrator", variant=2, lang=lang)
        gap = gap or b"\x00\x00" * int(rate * 0.35)
        pcm_all.append(pcm)
        print(f"  {i}/{len(parts)} ✓ {len(pcm) / 2 / rate:.1f} сек")
    pcm = gap.join(pcm_all)
    wav = out / "voice.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-c:a", "libmp3lame", "-b:a", "192k", str(out / "voice.mp3")], check=True)
    rep = {"words": len(text.split()), "parts": len(parts), "seconds": round(len(pcm) / 2 / rate, 2), "rate": rate,
           "voice": voice, "lang": lang, "key_fp": hashlib.sha256(key.encode()).hexdigest()[:8],
           "models_used": sorted({u.get("model") for u in g.usage if u.get("model")}), "requests": g.requests}
    (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps(rep, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
