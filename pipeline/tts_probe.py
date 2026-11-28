"""Gemini TTS квота диагностикасы (2026-11-28; окуу + БИР кыска TTS суроо, production'го тийбейт).

Секреттердин маанилери ЭЧ КАЧАН чыгарылбайт: бар/жок, бири-бирине барабарбы (sha256 салыштыруу), жана
кайтарылгыс кыска «из» (sha256'нын алгачкы 8 белгиси) гана — бир ачкыч ар кайсы run'да ошол эле экенин
салыштыруу үчүн.
Текшерет:
  1. долбоор колдонгон TTS модели (config.tts_models) жана API'деги TTS моделдеринин тизмеси (бекер);
  2. кайсы env өзгөрмө колдонулат (код: GOOGLE_API_KEY, ачык `api_key=` менен — SDK'нын тартиби иштебейт);
  3. GOOGLE_API_KEY / GEMINI_API_KEY / POULTRY_GEMINI_API_KEY — бар/жок жана бирдейби;
  4. бир TTS суроо (≈1 сек текст) → ийгилик же 429'дун ТОЛУК мазмуну (`gemini.error_details`).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

from .config import Config
from .gemini import Gemini, error_details

NAMES = ("GOOGLE_API_KEY", "GEMINI_API_KEY", "POULTRY_GEMINI_API_KEY")


def fp(v: str) -> str:
    return hashlib.sha256(v.encode()).hexdigest()[:8]


def main() -> int:
    vals = {n: os.environ.get(n, "").strip() for n in NAMES}
    rep: dict = {"secrets": {n: {"set": bool(v), "fingerprint": fp(v) if v else None} for n, v in vals.items()}}
    g, ge, po = vals["GOOGLE_API_KEY"], vals["GEMINI_API_KEY"], vals["POULTRY_GEMINI_API_KEY"]
    rep["same"] = {"GOOGLE==GEMINI": (g == ge) if g and ge else None,
                   "GOOGLE==POULTRY": (g == po) if g and po else None}
    rep["used_by_code"] = "GOOGLE_API_KEY (pipeline/gemini.py → genai.Client(api_key=...))"
    rep["sdk_precedence_if_no_explicit_key"] = "GOOGLE_API_KEY > GEMINI_API_KEY (google-genai)"
    cfg_models = list(Config.__dataclass_fields__["tts_models"].default)
    rep["project_tts_models"] = cfg_models
    if not g:
        rep["error"] = "GOOGLE_API_KEY жок"
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return 1
    logs: list[str] = []
    gem = Gemini(g, text_models=[], tts_models=cfg_models[:1], log=logs.append, sleep=lambda s: None)
    try:
        names = [m.name for m in gem.client.models.list() if "tts" in (m.name or "")]
        rep["api_tts_models"] = names
        rep["configured_model_exists"] = any(n.endswith(cfg_models[0]) for n in names)
    except Exception as e:
        rep["api_tts_models_error"] = error_details(e, (g,))
    t0 = time.monotonic()
    model = cfg_models[0]
    try:
        # БИР суроо, кайра аракетсиз (gem._call'ды айланып өтүп — 429'да күтпөйт, башка моделге өтпөйт)
        from google.genai import types
        r = gem.client.models.generate_content(
            model=model, contents="Say in a calm voice: Проверка связи.",
            config=types.GenerateContentConfig(response_modalities=["AUDIO"], speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Algenib")))))
        data = r.candidates[0].content.parts[0].inline_data.data or b""
        usage = getattr(r, "usage_metadata", None)
        rep["tts_probe"] = {"model": model, "ok": True, "bytes": len(data), "seconds": round(time.monotonic() - t0, 2),
                            "usage": {k: getattr(usage, k, None) for k in
                                      ("prompt_token_count", "candidates_token_count", "total_token_count")} if usage else None}
    except Exception as e:
        rep["tts_probe"] = {"model": model, "ok": False, "seconds": round(time.monotonic() - t0, 2),
                            **error_details(e, (g, ge, po))}
    out = json.dumps(rep, ensure_ascii=False, indent=1)
    for v in (g, ge, po):
        if v:
            out = out.replace(v, "***")
    print(out)
    os.makedirs("tts_probe", exist_ok=True)
    with open("tts_probe/report.json", "w", encoding="utf-8") as f:
        f.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
