"""ElevenLabs TTS (REST). Ачкыч — GitHub Secret `SH_ELEVENLABS_API_KEY` (кодго/логго жазылбайт).

Ниша профилинде: tts_provider: elevenlabs, elevenlabs_voice_id, elevenlabs_model.
Чыгуу: PCM s16le моно 24 кГц (output_format=pcm_24000) — s3 мурунку Gemini жолу менен бирдей иштетет.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

API = "https://api.elevenlabs.io/v1/text-to-speech"
KEY_ENV = "SH_ELEVENLABS_API_KEY"
RATE = 24000


class ElevenLabsError(RuntimeError):
    pass


def provider(niche: dict | None) -> str:
    return str((niche or {}).get("tts_provider", "gemini")).lower()


def settings(niche: dict) -> tuple[str, str]:
    vid = str(niche.get("elevenlabs_voice_id") or "").strip()
    if not vid:
        raise ElevenLabsError("ниша профилинде elevenlabs_voice_id жок")
    return vid, str(niche.get("elevenlabs_model") or "eleven_multilingual_v2")


def synth(text: str, voice_id: str, model: str, *, previous_text: str = "", next_text: str = "",
          key: str | None = None, retries: int = 3, opener=urllib.request.urlopen) -> tuple[bytes, int]:
    key = key or os.environ.get(KEY_ENV, "").strip()
    if not key:
        raise ElevenLabsError(f"{KEY_ENV} секрети жок (Settings → Secrets and variables → Actions)")
    body = {"text": text, "model_id": model,
            "voice_settings": {"stability": 0.55, "similarity_boost": 0.8, "style": 0.15, "use_speaker_boost": True}}
    if previous_text:
        body["previous_text"] = previous_text[-400:]
    if next_text:
        body["next_text"] = next_text[:400]
    req = urllib.request.Request(f"{API}/{voice_id}?output_format=pcm_{RATE}", data=json.dumps(body).encode(),
                                 headers={"xi-api-key": key, "Content-Type": "application/json",
                                          "Accept": "audio/pcm"}, method="POST")
    last = ""
    for a in range(1, retries + 1):
        try:
            with opener(req, timeout=180) as r:
                pcm = r.read()
            if len(pcm) < RATE:                                  # <0.5 сек — бузук жооп
                raise ElevenLabsError(f"өтө кыска аудио ({len(pcm)} байт)")
            return pcm, RATE
        except urllib.error.HTTPError as e:
            detail = e.read()[:300].decode("utf-8", "replace")
            last = f"HTTP {e.code}: {detail}"
            if e.code in (401, 402, 403, 404, 422):              # кайталоонун мааниси жок
                raise ElevenLabsError(last)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = str(e)
        time.sleep(3 * a)
    raise ElevenLabsError(f"ElevenLabs {retries} аракеттен кийин да жооп берген жок: {last}")
