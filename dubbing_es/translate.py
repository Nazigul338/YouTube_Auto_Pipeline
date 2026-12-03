"""Англисче → испанча котормо. Демейки: Gemini (акысыз деңгээл); Claude — DUB_TRANSLATOR=claude болсо гана.

Толук транскрипт ар суроодо контекст катары берилет (кэштелет), котормо бөлүк-бөлүк (40 фраза)
жасалат — маани, эмоция, диалог жана баяндоо сакталат; эч бир фраза түшүрүлбөйт же кыскартылбайт.
"""
from __future__ import annotations

import json
import os
import re
import time

from .asr import Unit
from .media import DubError

SYSTEM = """You are a senior audiovisual translator and dubbing adapter (English → Spanish).
You translate transcripts of videos so they can be re-voiced by a professional Spanish voice actor.

Rules (all mandatory):
1. Translate EVERY segment completely and faithfully. Never skip, merge, summarize or shorten content.
   Every idea, name, number, joke, question and emotion in the English must be present in the Spanish.
2. Write natural, fluent, spoken neutral Latin-American Spanish (as a native dubbing script would sound),
   not a literal word-by-word rendering. Keep the speaker's tone: emotion, humor, tension, warmth.
3. Preserve storytelling and dialogue: questions stay questions, exclamations stay exclamations,
   direct speech stays direct speech. Keep names; adapt units/idioms only when needed for meaning.
4. Lip/scene timing: each segment has a time slot. Aim for a Spanish line that can be spoken naturally
   within the slot (target_chars is a guide, ~14-15 characters per second). Prefer concise natural
   wording over padding, but NEVER drop information to meet the target.
5. A segment may end mid-sentence (the sentence continues in the next segment). Translate it so the
   Spanish also flows across the boundary; do not move content between segments.
6. Output only Spanish text meant to be spoken: no notes, brackets, stage directions or speaker labels.
   Write numbers as they should be read aloud when ambiguity is possible.

7. For each segment also give "delivery": 2-6 English words of acting direction for the voice actor
   (emotion, intensity, pace), e.g. "warm, welcoming, smiling", "tense, quiet, slow", "excited, quick".

Return ONLY a JSON object: {"segments": [{"id": <int>, "es": "<spanish>", "delivery": "<direction>"}, ...]}
with exactly the ids given."""

SHORTEN = """This Spanish dubbing line is too long for its time slot ({slot:.2f} s, about {chars} characters).
Rewrite it more compactly in natural spoken Spanish while keeping EVERY piece of information,
the emotion and the meaning of the English original. Do not summarize or omit anything.
English: {en}
Current Spanish: {es}
Return ONLY a JSON object: {{"es": "<new spanish>"}}"""


def _json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("JSON табылган жок")
    return json.loads(m.group(0))


class _Translator:
    """translate()/shorten() — _ask_json() ар бир провайдерде өзүнчө."""

    def _ask_json(self, system: str, user: str, context: str = "") -> dict:
        raise NotImplementedError

    MIN_SPLIT = 20

    def translate(self, units: list[Unit], chunk: int = 40, cps: float = 14.5, log=print) -> dict[int, str]:
        context = "FULL ENGLISH TRANSCRIPT (for context, tone and continuity):\n" + "\n".join(
            f"[{u.id}] {u.en}" for u in units)
        out: dict[int, str] = {}
        self.delivery: dict[int, str] = {}
        for i in range(0, len(units), chunk):
            self._part(units, units[i:i + chunk], out, context, cps, log)
            log(f"   ✓ {len(out)}/{len(units)} фраза которулду")
        return out

    def _part(self, units, part, out, context, cps, log) -> None:
        """Бир бөлүктү которот. Сервер жүктөлгөндө (503/504) чоң бөлүк экиге бөлүнүп кайра суралат —
        run #47159874728: 88 фразалык бир суроо 20 мүн бою 503 алган; кичине суроолор оңой өтөт."""
        from .gemini_free import QuotaExhausted
        i = units.index(part[0])
        prev = [{"id": u.id, "es": out[u.id]} for u in units[max(0, i - 4):i] if u.id in out]
        todo = part
        try:
            for attempt in range(3):
                payload = {"previous_spanish_lines": prev, "segments": [
                    {"id": u.id, "start": round(u.start, 2), "slot_seconds": round(_slot(units, u), 2),
                     "target_chars": int(_slot(units, u) * cps), "en": u.en} for u in todo]}
                try:
                    data = self._ask_json(SYSTEM, "Translate these segments:\n" +
                                          json.dumps(payload, ensure_ascii=False), context)
                    got = {int(s["id"]): s for s in data.get("segments", [])}
                except (ValueError, KeyError, TypeError, AttributeError):
                    got = {}
                for u in todo:
                    es = str((got.get(u.id) or {}).get("es", "")).strip()
                    if es:
                        out[u.id] = es
                        self.delivery[u.id] = str(got[u.id].get("delivery", "")).strip()[:60]
                todo = [u for u in todo if not out.get(u.id)]
                if not todo:
                    return
                log(f"   ⚠ {len(todo)} фраза которулган жок — кайра сурайм ({attempt + 1}/3)")
        except QuotaExhausted:
            raise
        except DubError as e:
            if "503/504" not in str(e) or len(todo) <= self.MIN_SPLIT:
                raise
            half = len(todo) // 2
            log(f"   ↘ сервер жүктөлгөн — {len(todo)} фразаны {half}+{len(todo) - half} бөлүккө бөлүп кайра сурайм")
            self._part(units, todo[:half], out, context, cps, log)
            self._part(units, todo[half:], out, context, cps, log)
            return
        raise DubError(f"Котормо толук эмес: {[u.id for u in todo]}")

    def shorten(self, unit: Unit, slot: float, cps: float = 14.5) -> str:
        data = self._ask_json(SHORTEN.format(slot=slot, chars=int(slot * cps), en=unit.en, es=unit.es), "Rewrite.")
        es = str(data.get("es", "")).strip()
        if not es:
            raise DubError(f"кыскартуу бош кайтты (фраза {unit.id})")
        return es


SHORTEN_MANY = """These Spanish dubbing lines are too long for their time slots. For each one, rewrite it more compactly
in natural spoken Spanish so it fits about max_chars characters, while keeping EVERY piece of information,
the emotion and the meaning of the English original. Do not summarize or omit anything; do not merge lines.
Return ONLY a JSON object: {"segments": [{"id": <int>, "es": "<new spanish>"}, ...]} with exactly the ids given."""


def _shorten_many(self, items) -> dict[int, str]:
    payload = {"segments": [{"id": u.id, "en": u.en, "es": u.es, "slot_seconds": round(slot, 2), "max_chars": chars}
                            for u, slot, chars in items]}
    data = self._ask_json(SHORTEN_MANY, json.dumps(payload, ensure_ascii=False))
    out = {}
    for s in data.get("segments", []):
        try:
            es = str(s["es"]).strip()
            if es:
                out[int(s["id"])] = es
        except (KeyError, TypeError, ValueError):
            continue
    return out


_Translator.shorten_many = _shorten_many


class GeminiTranslator(_Translator):
    """Акысыз Gemini текст модели (gemini_free ак тизмеси)."""
    name = "gemini"

    def __init__(self, gem=None):
        from .gemini_free import FREE_TEXT, GeminiFree
        self.gem = gem or GeminiFree()
        self.model = FREE_TEXT[0]
        self.usage = self.gem.requests

    def _ask_json(self, system: str, user: str, context: str = "") -> dict:
        return self.gem.json((context + "\n\n" + user) if context else user, system)


class ClaudeTranslator(_Translator):
    name = "claude"

    def __init__(self, model: str = "claude-opus-5-5", effort: str = "high", client=None):
        self.model, self.effort = model, effort
        if client is None:
            if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
                raise DubError("ANTHROPIC_API_KEY жок — котормо (Claude) иштебейт. "
                               "GitHub → Settings → Secrets → Actions → ANTHROPIC_API_KEY кошуңуз.")
            import anthropic
            client = anthropic.Anthropic(max_retries=4, timeout=600)
        self.client = client
        self.usage = {"input_tokens": 0, "output_tokens": 0, "requests": 0}

    def _ask(self, system: str, user: str, context: str = "") -> str:
        import anthropic
        sys_blocks = [{"type": "text", "text": system}]
        if context:
            sys_blocks.append({"type": "text", "text": context, "cache_control": {"type": "ephemeral"}})
        for attempt in range(4):
            try:
                r = self.client.beta.messages.create(
                    model=self.model, max_tokens=16000, system=sys_blocks,
                    messages=[{"role": "user", "content": user}],
                    output_config={"effort": self.effort},
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default")
            except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError):
                time.sleep(10 * (attempt + 1))
                continue
            except anthropic.APIStatusError as e:
                raise DubError(f"Claude API катасы {e.status_code}: {e.message}") from e
            self.usage["requests"] += 1
            u = getattr(r, "usage", None)
            if u:
                self.usage["input_tokens"] += int(getattr(u, "input_tokens", 0) or 0)
                self.usage["output_tokens"] += int(getattr(u, "output_tokens", 0) or 0)
            if r.stop_reason == "refusal":
                raise DubError("Claude котормодон баш тартты (refusal)")
            if r.stop_reason == "max_tokens":
                raise DubError("Claude жообу кесилип калды (max_tokens)")
            return "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
        raise DubError("Claude API жеткиликсиз (4 аракет)")

    def _ask_json(self, system: str, user: str, context: str = "") -> dict:
        return _json(self._ask(system, user, context))


def _slot(units: list[Unit], u: Unit) -> float:
    """Фраза үчүн жеткиликтүү убакыт: ушул фразанын башынан кийинкисинин башына чейин."""
    idx = units.index(u)
    nxt = units[idx + 1].start if idx + 1 < len(units) else u.end + 1.0
    return max(u.dur, nxt - u.start - 0.1)
