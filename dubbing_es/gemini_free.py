"""Gemini — АКЫСЫЗ деңгээл гана (котормо + TTS).

Ачкыч: DUBBING_GEMINI_API_KEY (өзүнчө акысыз AI Studio долбоору, сунушталат) же учурдагы GOOGLE_API_KEY.
Коопсуздук:
  * Моделдер ак тизмеден гана (FREE_TEXT / FREE_TTS) — pro/акы төлөнүүчү модель чакырылбайт.
  * Күнүмдүк акысыз квота бүтсө (429 …PerDay…) — ТОКТОЙТ (QuotaExhausted), башка моделге/billing'ге өтпөйт.
    Котормодо ак тизмедеги кийинки АКЫСЫЗ текст модели гана сыналат; TTS моделин алмаштырбайт (үн бирдейлиги).
"""
from __future__ import annotations

import io
import json
import os
import re
import time
import wave

from .media import DubError

FREE_TEXT = ("gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite")
FREE_TTS = ("gemini-3.8-flash-tts",)


class BadOutput(Exception):
    """Модель туура эмес JSON кайтарды — кайра суралат (503 сыяктуу), видео токтобойт."""


def parse_json(text: str):
    """Жооптогу БИРИНЧИ JSON объектин окуйт; андан кийинки «ашыкча» текст эсепке алынбайт.
    run #47276650643: 3.1-flash-lite JSON'дон кийин дагы текст кошуп, «Extra data» менен көрүү токтогон."""
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        raise BadOutput(f"JSON жок: {text[:120]}")
    try:
        data, _ = json.JSONDecoder().raw_decode(text[min(starts):])
        return data
    except json.JSONDecodeError as e:
        raise BadOutput(f"JSON бузук: {e}") from e


class _AllTransient(DubError):
    """Бардык моделдер 503/504/таймаут берди (квота эмес)."""


class QuotaExhausted(DubError):
    """Акысыз күнүмдүк квота бүттү — дубляж токтоду (акы төлөнүүчү жолго өтүлгөн жок)."""


def _code(exc: Exception) -> int | None:
    c = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    try:
        return int(c)
    except (TypeError, ValueError):
        return None


def quota_info(exc: Exception) -> dict:
    t = str(exc)
    qid = re.findall(r"quotaId['\"]?\s*:\s*['\"]([A-Za-z0-9_\-]+)", t)
    delay = re.search(r"retryDelay['\"]?\s*:\s*['\"](\d+(?:\.\d+)?)s", t)
    return {"per_day": any("PerDay" in q for q in qid) or ("PerDay" in t and not qid),
            "free_tier": any("FreeTier" in q for q in qid),
            "delay": float(delay.group(1)) if delay else None, "quota": ",".join(qid) or "?"}


def key_source() -> tuple[str, str]:
    for name in ("DUBBING_GEMINI_API_KEY", "GOOGLE_API_KEY"):
        v = os.environ.get(name, "").strip()
        if v:
            return name, v
    return "", ""


class GeminiFree:
    def __init__(self, client=None, sleep=time.sleep, log=print):
        self.key_name, key = key_source()
        if client is None:
            if not key:
                raise DubError("Gemini ачкычы жок (DUBBING_GEMINI_API_KEY же GOOGLE_API_KEY)")
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=key, http_options=types.HttpOptions(api_version="v1beta",
                                                                            timeout=300_000))
            text_client = genai.Client(api_key=key, http_options=types.HttpOptions(api_version="v1beta",
                                                                                 timeout=150_000))
        else:
            text_client = client
        self.client, self.text_client, self.sleep, self.log = client, text_client, sleep, log
        self.requests: dict[str, int] = {}
        self.free_tier_seen = False
        self.quota_events: list[str] = []
        self.exhausted: set[str] = set()
        self.last_model = ""

    # Сервер жүктөлгөндө (бардык моделдер 503/504) канча жолу, канча күтүп кайталоо. run #46925926600: 503 толкуну
    # 90 сек'тен узун созулуп, видео бүтпөй калган → 4 айлампа, 2→4→6 мүн (квота эмес — суроолор катка кирбейт).
    TRANSIENT_WAITS = (120, 240, 360)

    def _call(self, models, fn, what: str):
        waits = list(self.TRANSIENT_WAITS)
        while True:
            try:
                return self._call_once(models, fn, what)
            except QuotaExhausted:
                raise
            except _AllTransient as e:
                if not waits:
                    raise DubError(f"Gemini {what}: сервер жүктөлгөн (503/504), кийинчерээк кайра иштетиңиз") from e
                w = waits.pop(0)
                self.log(f"   ⏳ Gemini {what}: сервер жүктөлгөн (503/504) — {w // 60} мүн күтүп кайталайм")
                self.sleep(w)

    def _call_once(self, models, fn, what: str):
        for m in models:
            if m not in FREE_TEXT + FREE_TTS:
                raise DubError(f"{m} акысыз ак тизмеде жок — чакырылбайт")
        daily = [m for m in models if m in self.exhausted]
        transient_models = []
        # 503/таймаут: запас акысыз модель бар болсо 2 аракеттен кийин ошого өтөт (run #46281829893: 3.8-flash
        # 503 менен котормо 495 сек созулду); TTS'те запас жок (үн бирдейлиги) — 5 аракет
        transient_max = 2 if len(models) > 1 else 5
        for model in models:
            if model in self.exhausted:            # бүгүн квотасы бүткөн моделге кайра суроо жиберилбейт
                continue
            transient = 0
            for attempt in range(8):
                try:
                    self.requests[model] = self.requests.get(model, 0) + 1
                    out = fn(model)
                    self.last_model = model
                    return out
                except Exception as e:                       # noqa: BLE001
                    code = _code(e)
                    if code == 429:
                        q = quota_info(e)
                        self.free_tier_seen |= q["free_tier"]
                        self.quota_events.append(f"{model}: 429 {q['quota']}")
                        if q["per_day"]:
                            daily.append(model)
                            self.exhausted.add(model)
                            self.log(f"   ⛔ {model}: акысыз КҮНҮМДҮК квота бүттү ({q['quota']})")
                            break
                        w = min(90.0, (q["delay"] or 20.0) + 2)
                        self.log(f"   ⏳ {model}: мүнөттүк лимит, {w:.0f} сек күтөм")
                        self.sleep(w)
                        continue
                    if isinstance(e, BadOutput) or code in (500, 502, 503, 504) or \
                            code is None and "timed out" in str(e).lower():
                        transient += 1
                        self.quota_events.append(f"{model}: {'bad JSON' if isinstance(e, BadOutput) else code or 'timeout'}")
                        if transient >= transient_max:
                            transient_models.append(model)
                            self.log(f"   ⚠ {model}: {code or 'таймаут'} ×{transient} — кийинки акысыз моделге")
                            break
                        self.sleep(10 * transient)
                        continue
                    if code == 404:
                        self.log(f"   ⚠ {model}: модель жеткиликсиз (404)")
                        break
                    raise DubError(f"Gemini {what} катасы ({model}, HTTP {code}): {str(e)[:300]}") from e
        # Бардык модель КҮНҮМДҮК бүтсө гана токтойт; кээ бири жөн гана жүктөлгөн (503) болсо — күтүп кайталоо.
        # run #47161514828: 3.8-flash күнүмдүк бүттү, 3.5/3.1-lite 503 эле → жаңылыш «квота бүттү» деп токтогон.
        if transient_models:
            raise _AllTransient(f"Gemini {what}: сервер жүктөлгөн ({', '.join(transient_models)})")
        if daily:
            raise QuotaExhausted(
                f"Gemini акысыз күнүмдүк квотасы бүттү ({', '.join(daily)}). Дубляж ТОКТОДУ — акы төлөнүүчү "
                "моделге/billing'ге өтүлгөн жок. Квота Тынч океан убактысы 00:00'дө (≈07:00–08:00 UTC) жаңыланат; "
                "кайра иштеткенде даяр бөлүктөр кэштен алынат.")
        raise _AllTransient(f"Gemini {what}: бардык моделдер жеткиликсиз")

    def json(self, prompt: str, system: str, models=FREE_TEXT) -> dict:
        from google.genai import types

        def fn(model):
            r = self.text_client.models.generate_content(
                model=model, contents=prompt,
                config=types.GenerateContentConfig(system_instruction=system, temperature=0.4,
                                                   response_mime_type="application/json"))
            data = parse_json(r.text or "")
            return data if isinstance(data, dict) else {"segments": data}
        return self._call(list(models), fn, "текст")

    def vision_json(self, prompt: str, images: list[bytes], models=FREE_TEXT) -> dict:
        """Сүрөттөр (JPEG) + суроо → JSON. Акысыз текст модели (сүрөт кабыл алат)."""
        from google.genai import types

        def fn(model):
            parts = []
            for i, img in enumerate(images):
                parts.append(f"Frame {i}:")
                parts.append(types.Part.from_bytes(data=img, mime_type="image/jpeg"))
            parts.append(prompt)
            r = self.text_client.models.generate_content(
                model=model, contents=parts,
                config=types.GenerateContentConfig(temperature=0.1, response_mime_type="application/json"))
            data = parse_json(r.text or "")
            return data if isinstance(data, dict) else {"frames": data}
        return self._call(list(models), fn, "көрүү")

    def tts(self, prompt: str, voice: str, models=FREE_TTS) -> tuple[bytes, int]:
        """-> (PCM s16le моно, жыштык)"""
        from google.genai import types

        def fn(model):
            r = self.client.models.generate_content(
                model=model, contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
            part = r.candidates[0].content.parts[0].inline_data
            data, mime = part.data or b"", part.mime_type or ""
            if data[:4] == b"RIFF":
                with wave.open(io.BytesIO(data)) as w:
                    rate, pcm = w.getframerate(), w.readframes(w.getnframes())
            else:
                mm = re.search(r"rate=(\d+)", mime)
                rate, pcm = (int(mm.group(1)) if mm else 24000), data
            if len(pcm) < rate:
                raise DubError("Gemini TTS бош же өтө кыска аудио кайтарды")
            return pcm, rate
        return self._call(list(models), fn, "TTS")
