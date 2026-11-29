"""ElevenLabs испанча үн (REST API, бир эле voice_id — үн бирдейлиги).

Ачкыч: ELEVENLABS_API_KEY (workflow'до DUBBING_ELEVENLABS_API_KEY, жок болсо учурдагы
POULTRY_ELEVENLABS_API_KEY колдонулат). Ар фраза кэштелет: кайра иштетүүдө кредит кайра коротулбайт.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from .media import DubError

API = "https://api.elevenlabs.io/v1"


class ElevenLabsTTS:
    name = "elevenlabs"

    def __init__(self, voice_id: str, model: str = "eleven_multilingual_v2", key: str | None = None,
                 session=None):
        import requests
        self.key = (key or os.environ.get("ELEVENLABS_API_KEY", "")).strip()
        if not self.key:
            raise DubError("ELEVENLABS_API_KEY жок")
        self.voice_id, self.model = voice_id, model
        self.s = session or requests.Session()
        self.s.headers.update({"xi-api-key": self.key})
        self.chars_used = 0
        self.voice_name = voice_id

    def _get(self, path: str):
        r = self.s.get(API + path, timeout=60)
        if r.status_code >= 400:
            raise DubError(f"ElevenLabs {path}: HTTP {r.status_code} {r.text[:200]}")
        return r.json()

    def credits(self) -> tuple[int, int]:
        """(колдонулган, лимит) — бул айдагы символдор."""
        sub = self._get("/user/subscription")
        return int(sub.get("character_count", 0)), int(sub.get("character_limit", 0))

    def resolve_voice(self, log=print) -> str:
        """Тандалган үн ушул аккаунтта иштейби — текшерет; болбосо испанча/көп тилдүү үн тандайт."""
        try:
            v = self._get(f"/voices/{self.voice_id}")
            self.voice_name = v.get("name", self.voice_id)
            return self.voice_id
        except DubError as e:
            log(f"   ⚠ үн {self.voice_id} жеткиликсиз ({str(e)[:80]}) — башкасын издейм")
        voices = self._get("/voices").get("voices", [])
        def score(v):
            lab = {k: str(x).lower() for k, x in (v.get("labels") or {}).items()}
            return (lab.get("language") == "es", "spanish" in (v.get("name", "") + v.get("description", "")).lower(),
                    v.get("category") == "premade", lab.get("gender") == "male")
        if not voices:
            raise DubError("ElevenLabs аккаунтунда бир да үн жок")
        best = max(voices, key=score)
        self.voice_id, self.voice_name = best["voice_id"], best.get("name", best["voice_id"])
        log(f"   → үн: {self.voice_name}")
        return self.voice_id

    def settings(self, speed: float = 1.0) -> dict:
        return {"stability": 0.5, "similarity_boost": 0.8, "style": 0.2, "use_speaker_boost": True,
                "speed": round(max(0.7, min(1.2, speed)), 2)}

    def speak(self, text: str, out: Path, prev: str = "", nxt: str = "", speed: float = 1.0) -> Path:
        body = {"text": text, "model_id": self.model, "voice_settings": self.settings(speed),
                "previous_text": prev[-300:] or None, "next_text": nxt[:300] or None, "seed": 20261129}
        # previous/next_text кэш ачкычына кирбейт: коңшу фраза өзгөрсө да бул фраза кайра төлөнбөйт
        key = hashlib.sha1(json.dumps([self.voice_id, self.model, text, body["voice_settings"]],
                                      sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
        meta = out.with_suffix(".json")
        if out.exists() and meta.exists() and json.loads(meta.read_text()).get("key") == key:
            return out
        out.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(5):
            r = self.s.post(f"{API}/text-to-speech/{self.voice_id}", params={"output_format": "mp3_44100_128"},
                            json=body, timeout=180)
            if r.status_code == 200 and r.content:
                out.write_bytes(r.content)
                meta.write_text(json.dumps({"key": key, "text": text}, ensure_ascii=False))
                self.chars_used += len(text)
                return out
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(5 * (attempt + 1))
                continue
            raise DubError(f"ElevenLabs TTS HTTP {r.status_code}: {r.text[:300]}")
        raise DubError("ElevenLabs TTS жеткиликсиз (5 аракет)")
