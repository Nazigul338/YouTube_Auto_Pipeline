"""Тарых-карта Shorts'тору үчүн Gemini TTS (өзүнчө долбоор/ачкыч: HISTORY_MAP_GEMINI_API_KEY).

Негизги видео конвейерине ТИЙБЕЙТ: өз ачкычы, өз workflow'у («🗺 History Map: Gemini TTS»), Drive'га жазбайт.
Бир текстти бир же бир нече үн менен окутат → `out/history_map_tts/<үн>.wav` жана `.mp3` (run'дын Artifacts'ы).

Коопсуздук: ачкычтын мааниси эч качан чыгарылбайт; API катасынын билдирүүсүнөн ачкыч тазаланат.
Квота: ар үн = 1 суроо; 429 болсо кийинки моделге өтөт, күтпөйт (акысыз тарифтин күнүмдүк лимитин үнөмдөйт).

Иштетүү: python -m pipeline.history_map_tts   (TEXT, VOICES, STYLE, MODELS — env аркылуу)
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import struct
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODELS = ("gemini-2.5-flash-preview-tts", "gemini-3.8-flash-tts")  # 2.5 биринчи: 3.8 стиль көрсөтмөсүн үн менен окуп коёт (колдонуучу бекитти 2026-11-30)
DEFAULT_VOICES = ("Algenib",)  # колдонуучу тандады 2026-11-30 (испанча тарых-карта Shorts)
DEFAULT_STYLE = ("Lee en español latinoamericano, con acento mexicano neutro, como el narrador de un "
                 "video animado de historia: claro, con energía y un toque de humor, sin exagerar")
RATE = 24000  # Gemini TTS: PCM s16le, 24 kHz, mono


def build_body(text: str, voice: str, style: str) -> dict:
    prompt = f"{style}:\n\n{text}" if style else text
    return {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}


def pcm_to_wav(pcm: bytes, rate: int = RATE) -> bytes:
    hdr = b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16)
    return hdr + b"data" + struct.pack("<I", len(pcm)) + pcm


def scrub(msg: str, key: str) -> str:
    return msg.replace(key, "***") if key else msg


def extract_pcm(resp: dict) -> bytes:
    for c in resp.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            d = p.get("inlineData") or p.get("inline_data")
            if d and d.get("data"):
                return base64.b64decode(d["data"])
    raise ValueError("жоопто үн жок: " + json.dumps(resp)[:300])


def synth(text: str, voice: str, style: str, key: str, models, timeout: int = 300) -> tuple[bytes, str]:
    errors = []
    for m in models:
        req = urllib.request.Request(API.format(model=m), data=json.dumps(build_body(text, voice, style)).encode(),
                                     headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return extract_pcm(json.load(r)), m
        except urllib.error.HTTPError as e:
            body = scrub(e.read().decode(errors="replace"), key)[:500]
            errors.append(f"{m}: HTTP {e.code} {body}")
            if e.code in (404, 429, 500, 503):
                continue  # модель жок / квота / убактылуу → кийинки модель
            break
        except Exception as e:  # тармак ж.б.
            errors.append(f"{m}: {scrub(str(e), key)[:300]}")
    raise RuntimeError(" | ".join(errors))


def main() -> int:
    key = os.environ.get("HISTORY_MAP_GEMINI_API_KEY", "").strip()
    text = os.environ.get("TEXT", "").strip()
    voices = [v.strip() for v in os.environ.get("VOICES", ",".join(DEFAULT_VOICES)).split(",") if v.strip()]
    style = os.environ.get("STYLE", DEFAULT_STYLE).strip()
    models = [m.strip() for m in os.environ.get("MODELS", ",".join(DEFAULT_MODELS)).split(",") if m.strip()]
    out = Path(os.environ.get("OUT_DIR", "out/history_map_tts"))
    if not key:
        print("❌ HISTORY_MAP_GEMINI_API_KEY секрети жок (Settings → Secrets and variables → Actions)")
        return 1
    if not text:
        print("❌ text бош")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    report, ok = {"chars": len(text), "voices": {}}, 0
    for v in voices:
        try:
            pcm, model = synth(text, v, style, key, models)
            wav = out / f"{v}.wav"
            wav.write_bytes(pcm_to_wav(pcm))
            if shutil.which("ffmpeg"):
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "192k", str(out / f"{v}.mp3")], check=True)
            report["voices"][v] = {"ok": True, "model": model, "seconds": round(len(pcm) / (RATE * 2), 2)}
            ok += 1
            print(f"✅ {v}: {report['voices'][v]['seconds']} сек ({model})")
        except Exception as e:
            report["voices"][v] = {"ok": False, "error": scrub(str(e), key)}
            print(f"❌ {v}: {report['voices'][v]['error']}")
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
