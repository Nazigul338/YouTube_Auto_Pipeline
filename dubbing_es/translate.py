"""Англисче → испанча котормо (Claude, Anthropic SDK).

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

Return ONLY a JSON object: {"segments": [{"id": <int>, "es": "<spanish>"}, ...]} with exactly the ids given."""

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


class ClaudeTranslator:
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

    def translate(self, units: list[Unit], chunk: int = 40, cps: float = 14.5, log=print) -> dict[int, str]:
        context = "FULL ENGLISH TRANSCRIPT (for context, tone and continuity):\n" + "\n".join(
            f"[{u.id}] {u.en}" for u in units)
        out: dict[int, str] = {}
        for i in range(0, len(units), chunk):
            part = units[i:i + chunk]
            prev = [{"id": u.id, "es": out[u.id]} for u in units[max(0, i - 4):i] if u.id in out]
            todo = part
            for attempt in range(3):
                payload = {"previous_spanish_lines": prev, "segments": [
                    {"id": u.id, "start": round(u.start, 2), "slot_seconds": round(_slot(units, u), 2),
                     "target_chars": int(_slot(units, u) * cps), "en": u.en} for u in todo]}
                text = self._ask(SYSTEM, "Translate these segments:\n" + json.dumps(payload, ensure_ascii=False),
                                 context)
                try:
                    got = {int(s["id"]): str(s["es"]).strip() for s in _json(text).get("segments", [])}
                except (ValueError, KeyError, TypeError):
                    got = {}
                for u in todo:
                    if got.get(u.id):
                        out[u.id] = got[u.id]
                todo = [u for u in todo if not out.get(u.id)]
                if not todo:
                    break
                log(f"   ⚠ {len(todo)} фраза которулган жок — кайра сурайм ({attempt + 1}/3)")
            if todo:
                raise DubError(f"Котормо толук эмес: {[u.id for u in todo]}")
            log(f"   ✓ {min(i + chunk, len(units))}/{len(units)} фраза которулду")
        return out

    def shorten(self, unit: Unit, slot: float, cps: float = 14.5) -> str:
        text = self._ask(SHORTEN.format(slot=slot, chars=int(slot * cps), en=unit.en, es=unit.es), "Rewrite.")
        es = str(_json(text).get("es", "")).strip()
        if not es:
            raise DubError(f"кыскартуу бош кайтты (фраза {unit.id})")
        return es


def _slot(units: list[Unit], u: Unit) -> float:
    """Фраза үчүн жеткиликтүү убакыт: ушул фразанын башынан кийинкисинин башына чейин."""
    idx = units.index(u)
    nxt = units[idx + 1].start if idx + 1 < len(units) else u.end + 1.0
    return max(u.dur, nxt - u.start - 0.1)
