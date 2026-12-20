"""Gemini API менен ишенимдүү иштөө.

Сыноолордо (probe) аныкталган чындыктар:
  - TTS (`speech_config`) v1beta'да гана иштейт → бардык суроолор v1beta аркылуу.
  - `gemini-3.8-flash` көп учурда 503 «high demand» берет → запас моделдер тизмеси.
  - 429 RESOURCE_EXHAUSTED: мүнөттүк лимит (күтүү жардам берет) же күнүмдүк
    квота / акысыз деңгээлде жок функция (күтүү жардам бербейт).
  - Суроо илинип калышы мүмкүн → ар бир суроого timeout.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Callable

from .errors import QuotaExhausted, StageError, TransientError

TRANSIENT_CODES = {408, 429, 500, 502, 503, 504}


def _code(exc: Exception) -> int | None:
    c = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    try:
        return int(c)
    except (TypeError, ValueError):
        return None


def quota_info(exc: Exception) -> dict:
    """429 жообунан: күнүмдүк квотабы (PerDay), канча күтүү сунушталды (retryDelay).

    Эскертүү: акысыз деңгээлде «check your plan and billing» ар бир 429'да болот —
    ал күнүмдүк квотаны билдирбейт. Ошондуктан quotaId'ни окуйбуз.
    """
    t = str(exc)
    qid = re.findall(r"quotaId['\"]?\s*:\s*['\"]([A-Za-z0-9_\-]+)", t)
    delay = re.search(r"retryDelay['\"]?\s*:\s*['\"](\d+(?:\.\d+)?)s", t)
    per_day = any("PerDay" in q for q in qid) or ("PerDay" in t and not qid)
    return {"per_day": per_day, "delay": float(delay.group(1)) if delay else None,
            "quota": ",".join(qid) or "?"}


def error_details(exc: Exception, secrets: tuple[str, ...] = ()) -> dict:
    """API катасынын ТОЛУК, бирок коопсуз мазмуну (2026-11-28, TTS 429 диагностикасы): HTTP код, status,
    билдирүү, квота метрикасы/ID, өлчөмдөр (модель, жайгашуу), лимиттин мааниси, retryDelay, project номуру
    (акыркы 4 цифра гана). Ачкычтар (`secrets`) жана `key=` параметрлери ар дайым *** менен алмашат."""
    det = getattr(exc, "details", None)
    err = (det or {}).get("error", det) if isinstance(det, dict) else {}
    out: dict = {"http": _code(exc), "status": getattr(exc, "status", None) or (err or {}).get("status"),
                 "message": str(getattr(exc, "message", None) or (err or {}).get("message") or exc)[:400]}
    viol, retry = [], None
    for d in (err or {}).get("details") or []:
        if not isinstance(d, dict):
            continue
        for v in d.get("violations") or []:
            viol.append({k: v.get(k) for k in ("quotaMetric", "quotaId", "quotaDimensions", "quotaValue") if k in v})
        if d.get("retryDelay"):
            retry = d["retryDelay"]
    if not viol:                                   # жооп JSON эмес болсо — тексттен
        t = str(exc)
        for k in ("quotaMetric", "quotaId", "quotaValue"):
            m = re.findall(rf"{k}['\"]?\s*:\s*['\"]([^'\"]+)", t)
            if m:
                viol = viol or [{}]
                viol[0][k] = m[0]
        m = re.search(r"retryDelay['\"]?\s*:\s*['\"]([^'\"]+)", t)
        retry = retry or (m.group(1) if m else None)
    out["violations"], out["retry_delay"] = viol, retry
    proj = re.findall(r"projects/(\d+)", json.dumps(det) if det is not None else str(exc))
    out["project"] = f"…{proj[0][-4:]}" if proj else None
    blob = json.dumps(out, ensure_ascii=False)
    for sec in secrets:
        if sec:
            blob = blob.replace(sec, "***")
    blob = re.sub(r"key=[A-Za-z0-9_\-]+", "key=***", blob)
    blob = re.sub(r"projects/(\d+)", lambda m: "projects/…" + m.group(1)[-4:], blob)   # толук номур жок
    return json.loads(blob)


def _is_daily_quota(exc: Exception) -> bool:
    return quota_info(exc)["per_day"]


def _is_timeout(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    return "timeout" in name or "timed out" in str(exc).lower()


def _short(exc: Exception) -> str:
    return f"{type(exc).__name__} [{_code(exc)}]: {str(exc)[:200]}"


# Ар ишке өз Google долбоору (колдонуучунун чечими 2026-11-29): ачкычы берилген ролдор ЖАЛГЫЗ ошол ачкычты колдонот
# (башка ачкычка өтпөйт); берилбесе — негизги ачкыч (мурунку жүрүм). Квота ар долбоорго өзүнчө эсептелет.
ROLE_OF = {"tts": "tts", "frame_check": "frame", "visual_beats": "frame",
           # s1 сценарий (колдонуучунун ачкычы MOTIVATION_SCRIPT_API, 2026-12-01) — негизги ачкычтын жүгүн азайтуу
           **{p: "script" for p in ("script_draft", "script_plan", "script_section", "length", "format_map", "format_fix", "fact_check", "dedupe",
                                    "retention_review", "retention_fix", "sources_pick", "fact_verify", "fact_fix",
                                    "story_outline", "story_character", "story_acts", "story_hook_fix")}}


class Gemini:
    def __init__(self, api_key: str, *, text_models: list[str], tts_models: list[str],
                 embed_model: str = "gemini-embedding-001", timeout_s: int = 180,
                 log: Callable[[str], None] = print, sleep: Callable[[float], None] = time.sleep,
                 client: Any = None, role_keys: dict[str, str] | None = None,
                 role_clients: dict[str, Any] | None = None):
        self.text_models = text_models
        self.tts_models = tts_models
        self.embed_model = embed_model
        self.log = log
        self.sleep = sleep
        if client is None:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key, http_options=types.HttpOptions(
                api_version="v1beta", timeout=timeout_s * 1000))
        self.client = client
        self.clients: dict[str, Any] = {"main": client}
        for role, k in (role_keys or {}).items():
            if k:
                from google import genai
                from google.genai import types

                self.clients[role] = genai.Client(api_key=k, http_options=types.HttpOptions(
                    api_version="v1beta", timeout=timeout_s * 1000))
        self.clients.update(role_clients or {})          # тесттер үчүн
        self._keys = tuple(k for k in [api_key, *(role_keys or {}).values()] if k)
        self.usage: list[dict] = []   # кайсы модель эмне үчүн колдонулду (AI отчету үчүн)
        self.errors_log: list[dict] = []   # 429 жооптордун толук (коопсуз) мазмуну — диагностика
        self._key = api_key or ""          # логдон жашыруу үчүн гана; эч жерге жазылбайт
        self.requests_by_role: dict[str, int] = {}
        self.requests = 0             # бардык жиберилген суроолор (ийгиликсиздери да) — квотаны өлчөө үчүн
        self.skip_until: dict[str, float] = {}   # иштебеген моделдер: убактылуу четке кагылат

    def role(self, purpose: str) -> str:
        r = ROLE_OF.get(purpose, "main")
        return r if r in self.clients else "main"

    def client_for(self, purpose: str) -> Any:
        return self.clients[self.role(purpose)]

    # ------------------------------------------------------------ жалпы
    def _call(self, models: list[str], fn: Callable[[str], Any], purpose: str,
              attempts: int = 2) -> Any:
        errors: list[str] = []
        all_transient = True
        daily: list[str] = []
        role = self.role(purpose)
        sk = (lambda m: m) if role == "main" else (lambda m: f"{role}:{m}")   # квота: долбоор × модель
        candidates = [m for m in models if self.skip_until.get(sk(m), 0) < time.time()] or models
        rate_attempts = 6   # мүнөттүк лимитте ошол эле моделди күтүп кайра суроо
        for model in candidates:
            for attempt in range(1, max(attempts, rate_attempts) + 1):
                try:
                    self.requests += 1
                    self.requests_by_role[role] = self.requests_by_role.get(role, 0) + 1
                    result = fn(model)
                    self.usage.append({"purpose": purpose, "model": model, "project": role})
                    return result
                except StageError:
                    raise
                except Exception as e:
                    code = _code(e)
                    errors.append(f"{model}: {_short(e)}")
                    if code == 429:
                        q = quota_info(e)
                        info = error_details(e, getattr(self, "_keys", ()) or (getattr(self, "_key", ""),))
                        self.errors_log.append({"purpose": purpose, "model": model, "key_role": role, **info})
                        v = (info["violations"] or [{}])[0]
                        self.log(f"   🔎 429 {model} ({purpose}, долбоор {role}): {info['status']}; метрика {v.get('quotaMetric')}; "
                                 f"quotaId {v.get('quotaId')}; лимит {v.get('quotaValue')}; "
                                 f"өлчөм {v.get('quotaDimensions')}; retry {info['retry_delay']}; project {info['project']}")
                        if q["per_day"]:
                            self.log(f"   ⚠ {model}: КҮНҮМДҮК квота бүттү ({q['quota']}) → кийинки модель")
                            self.skip_until[sk(model)] = time.time() + 6 * 3600
                            daily.append(model)
                            break
                        if attempt < rate_attempts:
                            wait = min(90.0, (q["delay"] or 20.0 * attempt) + 2)
                            self.log(f"   ⏳ {model}: мүнөттүк лимит ({q['quota']}) — {wait:.0f} сек күтүү")
                            self.sleep(wait)
                            continue
                        self.log(f"   ⚠ {model}: лимит бошободу → кийинки модель")
                        break
                    if _is_timeout(e):
                        self.log(f"   ⚠ {model}: жооп бербей калды (timeout) → кийинки модель")
                        self.skip_until[sk(model)] = time.time() + 20 * 60
                        break
                    if code in TRANSIENT_CODES or code is None:
                        if attempt < attempts:
                            wait = 10 * attempt
                            self.log(f"   ⚠ {model}: {code or type(e).__name__} — {wait} сек кийин кайра")
                            self.sleep(wait)
                            continue
                        self.log(f"   ⚠ {model}: {attempts} аракет ийгиликсиз → кийинки модель "
                                 f"(10 мүн четке кагылат)")
                        self.skip_until[sk(model)] = time.time() + 10 * 60
                        break
                    all_transient = False  # 400/403/404 — бул модель жарабайт
                    self.log(f"   ⚠ {model}: {code} — кийинки модель")
                    break
        detail = "\n".join(errors[-6:])
        if daily and len(daily) == len(candidates):
            raise QuotaExhausted(
                f"Gemini ({purpose}): КҮНҮМДҮК акысыз квота бүттү ({', '.join(daily)}). "
                f"Квота болжол менен Тынч океан убактысы боюнча түн жарымында жаңыланат. "
                f"Эртең ушул эле video_id менен улантыңыз — бүткөн иштер сакталды.")
        msg = f"Gemini ({purpose}) иштеген жок. Акыркы каталар:\n{detail}"
        raise (TransientError if all_transient else StageError)(msg)

    # ------------------------------------------------------------ текст
    def text(self, prompt: str, *, purpose: str = "text", temperature: float = 0.9,
             system: str | None = None, models: list[str] | None = None) -> str:
        from google.genai import types

        cl = self.client_for(purpose)

        def fn(model: str) -> str:
            r = cl.models.generate_content(
                model=model, contents=prompt,
                config=types.GenerateContentConfig(temperature=temperature,
                                                   system_instruction=system))
            text = (r.text or "").strip()
            if not text:
                raise RuntimeError("бош жооп")
            return text

        return self._call(models or self.text_models, fn, purpose)

    def json(self, prompt: str, *, purpose: str = "json", temperature: float = 0.7,
             system: str | None = None) -> Any:
        from google.genai import types

        cl = self.client_for(purpose)

        def fn(model: str) -> Any:
            r = cl.models.generate_content(
                model=model, contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=temperature, system_instruction=system,
                    response_mime_type="application/json"))
            return parse_json(r.text or "")

        return self._call(self.text_models, fn, purpose)

    # ------------------------------------------------------------ үн
    TTS_PROMPTS = (
        # 0: англисче режиссёрдук нускама + текст (нускаманы окубоо эскертилет)
        "Read the following {lang} text aloud as a narrator. Voice direction (do NOT read "
        "it aloud): {style}\n\n{text}",
        # 1: (алынды — сыноодо «Say in a deep…» деп ОКУЛУП калды) → таза текст
        "{text}",
        # 2: таза текст — нускама эч качан окулбайт (стиль үн тандоосунан гана)
        "{text}",
    )

    def tts(self, text: str, *, voice: str, style: str, variant: int = 0,
            models: list[str] | None = None, lang: str = "Russian") -> tuple[bytes, int]:
        """PCM s16le моно байттары жана жыштыгы. Gemini WAV да, таза PCM да кайтара алат."""
        import io
        import wave

        from google.genai import types

        style_short = "Say in a deep, calm, confident voice"
        prompt = self.TTS_PROMPTS[variant].format(style=style.strip(), style_short=style_short, lang=lang,
                                                  text=text.strip())

        cl = self.client_for("tts")

        def fn(model: str) -> tuple[bytes, int]:
            r = cl.models.generate_content(
                model=model, contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
            part = r.candidates[0].content.parts[0].inline_data
            data, mime = part.data or b"", part.mime_type or ""
            if data[:4] == b"RIFF":
                with wave.open(io.BytesIO(data)) as w:
                    if w.getsampwidth() != 2 or w.getnchannels() != 1:
                        raise RuntimeError(f"күтүлбөгөн WAV: {w.getsampwidth()}B×{w.getnchannels()}ch")
                    rate, pcm = w.getframerate(), w.readframes(w.getnframes())
            else:
                m = re.search(r"rate=(\d+)", mime)
                rate, pcm = (int(m.group(1)) if m else 24000), data
            if len(pcm) < rate:  # < 0.5 сек
                raise RuntimeError("аудио бош же өтө кыска")
            return pcm, rate

        return self._call(models or self.tts_models, fn, "tts")

    # ------------------------------------------------------------ башка
    def embed(self, texts: list[str]) -> list[list[float]]:
        def fn(model: str) -> list[list[float]]:
            out = []
            for t in texts:
                r = self.client.models.embed_content(model=model, contents=t[:8000])
                out.append(list(r.embeddings[0].values))
            return out

        return self._call([self.embed_model], fn, "embedding")

    # Колдонуучунун чечими 2026-11-23 (run #45002414086, #45137988688: так кадр-кадр баалоодо ~2.0/5 — бекер сток
    # ойдон чыгарылган окуяны так көрсөтө албайт): АТМОСФЕРАЛЫК кино-тил — кадр окуянын ЖАЙЫН жана МААНАЙЫН берет.
    FILM_RULE = (" This is a FACELESS, ATMOSPHERIC short film: the story is told by the narrator, the picture shows the "
                 "PLACE, LIGHT, OBJECTS and MOOD of each moment (rooms, city, hands, back, silhouette, point of view, "
                 "details, visual metaphors) - not a literal re-enactment. Each narration comes with the PLANNED FILM "
                 "SHOT as a hint. Rate as a film editor: 5 = matches the planned shot's place, action/object and mood, "
                 "4 = matches the place or a key object AND the mood, 3 = the atmosphere/emotion of this moment is "
                 "right (a fitting visual metaphor or setting counts), 2 = neutral, generic or emotionally off, "
                 "1 = contradicts the story (opposite mood, clearly wrong setting, cartoon, on-screen text/logos, "
                 "the protagonist shown with the wrong gender). A visible face is NOT a reason to lower the score here.")

    def rate_frames(self, items: list[tuple[bytes, str]], film: bool = False) -> list[int]:
        """Кадр сценарийдин ошол бөлүгүнө канчалык дал келет: 1–5 упай.
        film=True (кино-окуя): кадр режиссёрдун ошол көз ирмемге пландаган кадры катары бааланат."""
        from google.genai import types

        def fn(model: str) -> list[int]:
            contents: list[Any] = [
                "You check a video edit. For each numbered frame, rate 1-5 how well the image "
                "illustrates the narration text next to it (5 = clearly matches the meaning, "
                "3 = acceptable mood match, 1 = unrelated). Always rate 1 if the frame shows a "
                "brand logo or trademark (e.g. YouTube, social networks), a watermark, or a "
                "cartoon/clip-art illustration in the footage itself (ignore subtitles and "
                "title-card text added by the editor). Rate at most 2 if the frame is a generic stock cliche "
                "(chess pieces, handshake, light bulb, statue or monument, puzzle, trophy, abstract particles) "
                "that the narration does not literally mention."
                + (self.FILM_RULE if film else "") + " Return JSON array of integers only."]
            for k, (jpg, text) in enumerate(items, 1):
                contents += [f"Frame {k}. Narration (Russian): {text[:450 if film else 300]}",
                             types.Part.from_bytes(data=jpg, mime_type="image/jpeg")]
            r = self.client_for("frame_check").models.generate_content(
                model=model, contents=contents,
                config=types.GenerateContentConfig(response_mime_type="application/json",
                                                   temperature=0.1))
            scores = parse_json(r.text or "[]")
            return [int(s) for s in scores][:len(items)]

        return self._call(self.text_models, fn, "frame_check")

    def judge_image(self, jpg: bytes | list[bytes], prompt: str, *, purpose: str = "image_check") -> Any:
        """Сүрөт(тер) + нускама → JSON (мис. обложканы көрүүчүнүн көзү менен баалоо). Тизме болсо «Image N» белгиси менен."""
        from google.genai import types

        imgs = jpg if isinstance(jpg, list) else [jpg]

        def fn(model: str) -> Any:
            contents: list[Any] = [prompt]
            for k, b in enumerate(imgs):
                if len(imgs) > 1:
                    contents.append(f"Image {k}")
                contents.append(types.Part.from_bytes(data=b, mime_type="image/jpeg"))
            r = self.client_for(purpose).models.generate_content(
                model=model, contents=contents,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.1))
            return parse_json(r.text or "{}")

        return self._call(self.text_models, fn, purpose)

    def ask_about_file(self, path: Path, prompt: str, *, purpose: str = "file") -> str:
        def fn(model: str) -> str:
            f = self.client.files.upload(file=str(path))
            try:
                for _ in range(60):
                    f = self.client.files.get(name=f.name)
                    if str(getattr(f, "state", "")).endswith("ACTIVE"):
                        break
                    self.sleep(1)
                r = self.client.models.generate_content(model=model, contents=[f, prompt])
                return (r.text or "").strip()
            finally:
                try:
                    self.client.files.delete(name=f.name)
                except Exception:
                    pass

        return self._call(self.text_models, fn, purpose)


def parse_json(text: str) -> Any:
    """Моделдин жообунан JSON'ду бөлүп алат (```json блогу болсо да)."""
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=-1)
        if start >= 0:
            end = max(text.rfind("}"), text.rfind("]"))
            return json.loads(text[start:end + 1])
        raise


def from_config(cfg, log: Callable[[str], None] = print) -> Gemini:
    from .config import get_secret

    key = get_secret("GOOGLE_API_KEY")
    if not key:
        raise StageError("GOOGLE_API_KEY жок (GitHub Secrets'ке кошуңуз)")
    # Өзүнчө долбоорлор: workflow бул секреттерди берсе гана күйөт (берилбесе — мурункудай бир ачкыч)
    role_keys = {"frame": get_secret("MOTIVATION_FRAME_API_KEY"), "tts": get_secret("MOTIVATION_TTS_API_KEY") or get_secret("SH_TTS_API_KEY"),   # SH_ — Survival History өзүнчө Gemini долбоору
                
                 "script": get_secret("MOTIVATION_SCRIPT_API")}   # колдонуучунун секретинин аты так ушундай (_KEY жок)
    on = [r for r, k in role_keys.items() if k]
    if on:
        log(f"   🔑 Gemini өзүнчө долбоорлор: {', '.join(on)} (калганы — негизги ачкыч)")
    return Gemini(key, text_models=list(cfg.text_models), tts_models=list(cfg.tts_models),
                  embed_model=cfg.embed_model, log=log, role_keys=role_keys)
