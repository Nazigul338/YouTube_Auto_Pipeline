"""4 өзүнчө Gemini ачкычынын ИНТЕГРАЦИЯ СЫНАГЫ (TEST гана, 2026-11-29; production'го тийбейт, видео жасалбайт).

Чыныгы код жолдору менен эң кичине суроолор:
  Мотивация  frame_check  → MOTIVATION_FRAME_API_KEY   (1 суроо, 64×64 сүрөт)
             visual_beats → MOTIVATION_FRAME_API_KEY   (1 суроо, «ОК» деп жооп бер)
             tts          → MOTIVATION_TTS_API_KEY     (1 суроо, ~1 сөз)
             script_draft → негизги ачкыч (бул сыноодо ЖАРАКСЫЗ белги-ачкыч → ага чейин жеткен суроо ката берет)
  Poultry    text         → POULTRY_GEMINI_API_KEY    (1 суроо)
             tts          → POULTRY_TTS_API_KEY        (1 суроо)
Ар суроодо ЧЫНЫГЫ колдонулган ачкыч ушул суроонун өзүндө ушаланат (SDK клиентинин ачкычы / HTTP баш тамга) жана
күтүлгөн ачкыч менен кайтарылгыс из (sha256[:8]) боюнча салыштырылат. Ачкыч маанилери эч жерге чыкпайт.
Колдонулган МОДЕЛЬ да суроодон алынат. Моделге кайра/запас өтүү өчүрүлгөн (бир суроо = бир модель).
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

SENTINEL = "unused-sentinel-not-a-real-key"        # негизги ачкыч ордуна: ага жеткен суроо ийгиликсиз болот


def fp(v) -> str:
    return hashlib.sha256(str(v).encode()).hexdigest()[:8] if v else "жок"


TINY_JPG = base64.b64decode("/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDABALDA4MChAODQ4SERATGCgaGBYWGDEjJR0oOjM9PDkzODdASFxOQERXRTc4UG1RV19iZ2hnPk1xeXBkeFxlZ2P/2wBDARESEhgVGC8aGi9jQjhCY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2P/wAARCAAgACADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwCSiiivGPWCiiigAooooAKKKKAP/9k=")   # 32×32 JPEG (PIL/ffmpeg керек эмес)


def _tiny_jpg() -> bytes:
    return TINY_JPG


def _attempt(label: str, expected_env: str, calls: list, env: dict, fn) -> dict:
    n0 = len(calls)
    row = {"test": label, "expected_secret": expected_env, "expected_fp": fp(env.get(expected_env))}
    try:
        fn()
        row["ok"] = True
    except Exception as e:                                   # ачкыч/URL чыкпашы үчүн тип гана
        row["ok"] = False
        row["error"] = f"{type(e).__name__}: {str(e)[:160]}".replace(env.get(expected_env) or "\0", "***")
    made = calls[n0:]
    row["requests"] = len(made)
    row["used"] = [{"model": c["model"], "key_fp": c["key_fp"], "status": c.get("status"), "tokens": c.get("tokens")}
                   for c in made]
    row["key_correct"] = bool(made) and all(c["key_fp"] == row["expected_fp"] for c in made)
    return row


PARTS = {"MOTIVATION_FRAME_API_KEY": ("Мотивация", "кадр тандоо"), "MOTIVATION_TTS_API_KEY": ("Мотивация", "TTS"),
         "POULTRY_GEMINI_API_KEY": ("Poultry", "текст"), "POULTRY_TTS_API_KEY": ("Poultry", "TTS")}


def summarize(rows: list[dict], preferred: dict[str, str]) -> dict:
    """Долбоор/бөлүк боюнча: суроо саны, колдонулган моделдер, ката коддору, 3.8→3.5 запас белгиси, токен."""
    out: dict = {}
    for r in rows:
        pp = PARTS.get(r["expected_secret"])
        if not pp:
            continue
        proj, part = pp
        d = out.setdefault(proj, {}).setdefault(part, {"requests": 0, "ok": 0, "failed": {}, "models": {}, "tokens": 0,
                                                       "key_fp": r["expected_fp"]})
        for u in r["used"]:
            d["requests"] += 1
            d["models"][u["model"]] = d["models"].get(u["model"], 0) + 1
            if u.get("status") == 200:
                d["ok"] += 1
                d["tokens"] += u.get("tokens") or 0
            else:
                k = str(u.get("status"))
                d["failed"][k] = d["failed"].get(k, 0) + 1
        want = preferred.get(r["expected_secret"])
        served = [u["model"] for u in r["used"] if u.get("status") == 200]
        d["preferred_model"] = want
        d["fallback_used"] = bool(served) and served[-1] != want
        d["note"] = (f"⚠️ {want} жеткиликсиз/ката → автоматтык запас: {served[-1]}" if d["fallback_used"]
                     else ("✅ тандалган модель иштеди" if served else "❌ ийгиликтүү жооп жок"))
    for proj in out.values():
        proj["_total_requests"] = sum(v["requests"] for k, v in proj.items() if not k.startswith("_"))
    return out


def run(env: dict | None = None) -> dict:
    env = dict(os.environ if env is None else env)
    calls: list[dict] = []
    rows: list[dict] = []

    # ---- Мотивация (google-genai SDK; ачкыч клиенттен окулат)
    from pipeline import gemini as G
    from pipeline.config import Config
    first_text, first_tts = Config.__dataclass_fields__["text_models"].default[0], \
        Config.__dataclass_fields__["tts_models"].default[0]
    # KEY_TEST_CHAIN=1: текст суроолору үчүн долбоордун ЭЛЕ БАР модель чынжыры (503/504'те кийинки модель, жаңы модель кошулбайт)
    # KEY_TEST_ONLY=text: TTS жана белги-ачкыч сыноолору кайталанбайт (мурунку run'до өттү — квотаны үнөмдөө)
    chain = env.get("KEY_TEST_CHAIN") == "1"
    only_text = env.get("KEY_TEST_ONLY") == "text"
    text_chain = tuple(Config.__dataclass_fields__["text_models"].default) if chain else (first_text,)
    cfg = type("C", (), {"text_models": text_chain, "tts_models": (first_tts,), "embed_model": "x"})()
    os.environ.update({k: env.get(k, "") for k in ("MOTIVATION_FRAME_API_KEY", "MOTIVATION_TTS_API_KEY")})
    os.environ["GOOGLE_API_KEY"] = SENTINEL
    g = G.from_config(cfg, log=lambda s: None)
    g.sleep = lambda s: None
    for role, cl in g.clients.items():
        orig = cl.models.generate_content

        def spy(*a, _o=orig, _cl=cl, **kw):
            c = {"model": kw.get("model") or (a[0] if a else "?"),
                 "key_fp": fp(getattr(getattr(_cl, "_api_client", None), "api_key", None))}
            calls.append(c)
            try:
                r = _o(*a, **kw)
            except Exception as e:
                c["status"] = getattr(e, "code", None) or type(e).__name__
                raise
            c["status"] = 200
            um = getattr(r, "usage_metadata", None)
            c["tokens"] = getattr(um, "total_token_count", None)
            return r
        cl.models.generate_content = spy
    jpg = _tiny_jpg()
    rows.append(_attempt("Мотивация: кадр тандоо (frame_check)", "MOTIVATION_FRAME_API_KEY", calls, env,
                         lambda: g.rate_frames([(jpg, "Человек идёт по улице утром.")])))
    rows.append(_attempt("Мотивация: кадр идеялары (visual_beats)", "MOTIVATION_FRAME_API_KEY", calls, env,
                         lambda: g.json('Return JSON {"ok": true}', purpose="visual_beats", temperature=0)))
    if not only_text:
        rows.append(_attempt("Мотивация: TTS", "MOTIVATION_TTS_API_KEY", calls, env,
                             lambda: g.tts("Проверка.", voice="Algenib", style="calm", variant=2, models=[first_tts])))
        rows.append(_attempt("Мотивация: негизги роль (script_draft) — ЖАРАКСЫЗ белги-ачкыч менен", "GOOGLE_API_KEY", calls,
                             {**env, "GOOGLE_API_KEY": SENTINEL},
                             lambda: g.json('Return JSON {"ok": true}', purpose="script_draft", temperature=0)))
        # негизги ролдун суроосу ийгиликсиз болушу КЕРЕК (белги-ачкыч) — «GOOGLE_API_KEY'ге жашырын өтпөйт» далили
        rows[-1]["expected_to_fail"] = True
        rows[-1]["ok"] = not rows[-1]["ok"]

    # ---- Poultry (REST; ачкыч HTTP баш тамгадан окулат)
    from poultry_ig_agent import llm, video
    os.environ["POULTRY_GEMINI_API_KEY"] = env.get("POULTRY_GEMINI_API_KEY", "")
    os.environ["POULTRY_TTS_API_KEY"] = env.get("POULTRY_TTS_API_KEY", "")
    real_open = urllib.request.urlopen

    def spy_open(req, *a, **kw):
        if hasattr(req, "header_items"):
            h = {k.lower(): v for k, v in req.header_items()}
            m = urlparse(req.full_url).path.split("/models/")[-1].split(":")[0]
            c = {"model": m, "key_fp": fp(h.get("x-goog-api-key"))}
            calls.append(c)
            try:
                r = real_open(req, *a, **kw)
            except urllib.error.HTTPError as e:
                c["status"] = e.code
                raise
            except Exception as e:
                c["status"] = type(e).__name__
                raise
            c["status"] = getattr(r, "status", 200)
            return r
        return real_open(req, *a, **kw)
    urllib.request.urlopen = spy_open
    try:
        rows.append(_attempt("Poultry: Gemini текст (generate_json)", "POULTRY_GEMINI_API_KEY", calls, env,
                             lambda: llm.generate_json('Return JSON {"ok": true}', models=(list(llm.config.TEXT_MODELS) if chain
                                                                else [llm.config.TEXT_MODELS[0]]), retries=0)))
        out = str(Path(tempfile.mkdtemp()) / "t.wav")
        if not only_text:
            rows.append(_attempt("Poultry: TTS", "POULTRY_TTS_API_KEY", calls, env,
                                 lambda: video.GeminiTTS(tries=1, wait=0, allow_fallback=False).synth("Тест.", out)))
    finally:
        urllib.request.urlopen = real_open

    keys = ["MOTIVATION_FRAME_API_KEY", "MOTIVATION_TTS_API_KEY", "POULTRY_GEMINI_API_KEY", "POULTRY_TTS_API_KEY"]
    fps = [fp(env.get(k)) for k in keys]
    preferred = {"MOTIVATION_FRAME_API_KEY": first_text, "POULTRY_GEMINI_API_KEY": first_text,
                 "MOTIVATION_TTS_API_KEY": first_tts, "POULTRY_TTS_API_KEY": first_tts}
    return {"per_project": summarize(rows, preferred),
            "quota_note": "Бекер деңгээлдин RPD/RPM/TPM чегин API окутпайт (AI Studio → Rate limits); бул жерде — ушул "
                          "сыноодо ар долбоорго кеткен чыныгы суроо/токен саны жана 429 болгон-болбогону.",
            "rows": rows, "total_requests": len(calls),
            "key_fingerprints": dict(zip(keys, fps)),
            "all_four_distinct": len(set(fps)) == 4 and "жок" not in fps,
            "any_429": any(str(u.get("status")) == "429" for r in rows for u in r["used"]),
            "all_ok": all(r["ok"] and r["key_correct"] for r in rows)}


def main() -> int:
    rep = run()
    out = json.dumps(rep, ensure_ascii=False, indent=1)
    for k in ("MOTIVATION_FRAME_API_KEY", "MOTIVATION_TTS_API_KEY", "POULTRY_GEMINI_API_KEY", "POULTRY_TTS_API_KEY"):
        v = os.environ.get(k, "").strip()
        if v:
            out = out.replace(v, "***")
    print(out)
    return 0 if rep["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
