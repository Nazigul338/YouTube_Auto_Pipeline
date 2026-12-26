"""Сырткы (aiTrends 2D Studio) видеолору үчүн Gemini TTS үнүн чыгаруу.

Ачкыч: MOTIVATION_TTS_API_KEY (GitHub Secret) — логго/файлга жазылбайт (fp гана).
Текст КЫСКАРТЫЛБАЙТ: узун текст сүйлөмдөр боюнча бөлүнүп, баары окулат, паузалар менен бириктирилет.
Чыгуу: out/voice.wav + out/voice.mp3 + out/report.json
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

MAX_CHARS = 1500  # бир TTS суроосуна
LANG_CODES = {"english": "en", "russian": "ru", "spanish": "es", "german": "de", "french": "fr"}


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


NEUTRAL = "calm, steady documentary narrator"
BASE = "professional male storyteller, natural and human, never flat, never like reading aloud, no overacting; "
EMOTIONS = {
    "curious": "curious and intriguing, leaning in with a secret; a small lift on the surprising words",
    "mystery": "hushed, deep and suspenseful; slow, with meaningful pauses",
    "whispering": "almost a whisper, close to the microphone, but every word stays clear",
    "worried": "worried and tense; the voice tightens and slows as the bad news sinks in",
    "fear": "tense and nervous, short breaths, quicker and quieter",
    "serious": "low, serious and heavy; slow, with a long pause before the hardest sentence",
    "urgent": "urgent and powerful; faster, pushing forward, strong stress on the key words",
    "shocked": "genuinely shocked, wide pitch jumps, a held breath before the reveal",
    "excited": "bright, energetic and joyful; fast, with rising pitch",
    "triumphant": "swelling from quiet awe into joyful triumph, louder and higher with every sentence",
    "sad": "soft, tender and sad; slow, falling pitch",
    "emotional": "tender and moved, warm, close to tears of relief",
    "warm": "warm and proud, with a smile in the voice",
    "playful": "dry, playful humour with perfect comic timing; pause before the punch line",
    "calm": "calm, warm and unhurried",
}


def parse_segments(raw: str) -> list[tuple[str, str]]:
    """«[Curious] текст» → [(стиль, текст)]. Белги ЭЧ КАЧАН окула турган текстке кирбейт.

    Белгиси жок текст мурункудай бир нейтралдуу бөлүк болот. Бир нече белги: [Serious, whispering].
    """
    out: list[tuple[str, str]] = []
    pieces = re.split(r"\[([^\[\]]{1,300})\]", raw)
    if pieces[0].strip():
        out.append((NEUTRAL, re.sub(r"\s+", " ", pieces[0]).strip()))
    for tag, text in zip(pieces[1::2], pieces[2::2]):
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue
        names = [t.strip().lower() for t in tag.split(",") if t.strip()]
        out.append((BASE + "; ".join(EMOTIONS.get(n, n) for n in names), text))
    return out


def level(pcm: bytes, target: float = 0.09, limit: float = 0.89) -> bytes:
    """Бөлүктөрдү бирдей үн деңгээлине жакындатат: өзүнчө суроолордо деңгээл секирип кетпесин."""
    import array

    a = array.array("h", pcm)
    peak = max((abs(v) for v in a), default=0)
    if peak < 100:
        return pcm
    loud = [v for v in a[::7] if abs(v) > peak * 0.05]  # паузалар эсепке кирбейт
    rms = (sum(v * v for v in loud) / len(loud)) ** 0.5 / 32768
    k = min(target / rms, limit / (peak / 32768))
    return array.array("h", (int(v * k) for v in a)).tobytes()


_ONES = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen".split())}
_TENS = {w: i * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}


def _number_parts(w: str) -> list[int] | None:
    """«ninetynine» → [90, 9]; «hundred» → [100]; сан эмес болсо None."""
    w = w.replace("-", "")  # norm_word «ninety-nine» сызыкчасын калтырат
    if w in _ONES:
        return [_ONES[w]]
    if w in _TENS:
        return [_TENS[w]]
    if w in ("hundred", "thousand"):
        return [100 if w == "hundred" else 1000]
    for t, v in _TENS.items():
        if w.startswith(t) and 0 < _ONES.get(w[len(t):], 0) < 10:
            return [v, _ONES[w[len(t):]]]
    return None


def fold_numbers(words: list[str]) -> list[tuple[str, int]]:
    """Англисче сан сөздөрүн цифрага жыйнайт: [(сөз, анын баштапкы индекси)].

    Whisper «one hundred and ninety-nine» дегенди «199» деп жазат: жыйнабаса жакшы үн «дал келбейт» деп
    четке кагылат (run 51940134939, WI-09).
    """
    out, i = [], 0
    while i < len(words):
        if _number_parts(words[i]) is None:
            out.append((words[i], i))
            i += 1
            continue
        total, cur, room, j = 0, 0, 1000, i  # room: кийинки бөлүк ушундан кичине болушу керек
        while j < len(words):
            k = j + 1 if (words[j] == "and" and j > i and room >= 100 and j + 1 < len(words)
                          and words[j - 1] in ("hundred", "thousand")) else j
            nums = _number_parts(words[k])
            if nums is None:
                break
            if nums == [100]:
                if not 0 < cur < 10:
                    break
                cur, room = cur * 100, 100
            elif nums == [1000]:
                if not cur or total:
                    break
                total, cur, room = cur * 1000, 0, 1000
            elif nums[0] < room and (room >= 100 or nums[0] < 10):
                cur += sum(nums)
                room = 10 if len(nums) == 1 and nums[0] >= 20 else 1
            else:
                break
            j = k + 1
        if j == i:  # жалгыз «hundred»
            out.append((words[i], i))
            j = i + 1
        else:
            out.append((str(total + cur), i))
        i = j
    return out


def text_start(expect: list[str], heard: list[str]) -> tuple[int, float]:
    """Угулган сөздөрдүн кайсынысынан чыныгы текст башталат жана канчасы дал келди (0–1).

    Сыноодо (run 51923173719) TTS эмоция нускамасын да үн чыгарып окуган: анда текст аягында турат.
    """
    if not expect or not heard:
        return 0, 0.0
    best, score = 0, -1.0
    for s in range(len(heard)):
        r = difflib.SequenceMatcher(None, expect, heard[s:], autojunk=False).ratio()
        if r >= score:
            best, score = s, r
    sm = difflib.SequenceMatcher(None, expect, heard[best:], autojunk=False)
    return best, sum(b.size for b in sm.get_matching_blocks()) / len(expect)


def cut_head(pcm: bytes, rate: int, prev_end: float, start: float) -> bytes:
    """Башын эң тынч жеринен кесет (мурунку сөздүн аягы менен текстин биринчи сөзүнүн ортосунан)."""
    import array

    a = array.array("h", pcm)
    h = max(1, rate // 50)
    lo = max(0, int(max(prev_end, start - 0.4) * rate))
    hi = max(lo + h, int((start + 0.02) * rate))
    i = min(range(lo, hi - h + 1, h), key=lambda j: sum(abs(v) for v in a[j:j + h]), default=lo)
    return a[i:].tobytes()


def speak(tts, listen, text: str, style: str) -> tuple[bytes, int, dict]:
    """Эмоция менен окутуп, Whisper аркылуу текшерет: окулган нускама кесилет; туура эмес болсо кайра.

    Акыркы аракет — нускамасыз таза текст (variant 2): анда окула турган нускама жок.
    """
    from .asr import norm_word

    expect = [w for w, _ in fold_numbers([n for n in map(norm_word, text.split()) if n])]
    why = ""
    for attempt, variant in enumerate((0, 0, 2), 1):
        pcm, rate = tts(text, style, variant)
        words = listen(pcm, rate)
        heard = fold_numbers([w for w, _, _ in words])
        k, cover = text_start(expect, [w for w, _ in heard])
        k = heard[k][1] if heard else 0
        if cover >= 0.82:
            if k:
                pcm = cut_head(pcm, rate, words[k - 1][2], words[k][1])
            return pcm, rate, {"direction_words_cut": k, "coverage": round(cover, 3), "attempts": attempt, "variant": variant}
        why = f"текст {cover:.0%} гана угулду"
        print(f"    ↻ {attempt}-аракет: {why}")
    raise RuntimeError(f"үн 3 аракеттен кийин да текстке дал келбейт ({why}): {text[:60]}")


def _whisper(lang: str):
    """PCM → [(сөз, башы, аягы)]; модель s3 этабыныкындай (asr.py)."""
    import tempfile

    from . import asr

    def listen(pcm: bytes, rate: int):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "part.wav"
            with wave.open(str(p), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(pcm)
            return asr.transcribe(p, language=LANG_CODES.get(lang.strip().lower(), "en"))
    return listen


# Квота бүткөндө кезеги менен өтүлүүчү ачкычтар (колдонуучунун чечими 2026-12-26). Poultry ачкычтары КИРБЕЙТ.
BACKUP_KEYS = ("HISTORY_MAP_GEMINI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "STICKMAN_GEMINI_API_KEY",
               "SH_TTS_API_KEY")


def voice_keys(env) -> list[tuple[str, str]]:
    """[(аты, мааниси)]: негизгиси биринчи; бош жана кайталанган ачкычтар ташталат."""
    out, seen = [], set()
    for name in ("MOTIVATION_TTS_API_KEY", *BACKUP_KEYS):
        v = env.get(name, "").strip()
        if v and v not in seen:
            seen.add(v)
            out.append((name, v))
    return out


def with_next_key(clients: list, fn):
    """fn(client) биринчи тирүү ачкыч менен; күндүк квотасы бүткөн ачкыч тизмеден чыгарылат."""
    from .gemini import QuotaExhausted

    while True:
        try:
            return fn(clients[0][1])
        except QuotaExhausted:
            if len(clients) == 1:
                raise
            print(f"    🔑 {clients[0][0]}: квота бүттү → {clients[1][0]}")
            clients.pop(0)


def main() -> int:
    keys = voice_keys(os.environ)
    if not keys:
        print("::error::TTS ачкычы жок")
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

    # VOICE_MODEL: негизги моделдин күндүк квотасы бүткөндө БҮТ үндү башка бир модель менен жасоо үчүн.
    models = [os.environ.get("VOICE_MODEL", "").strip()]
    models = models if models[0] else list(Config.__dataclass_fields__["tts_models"].default)
    clients = [(n, Gemini(v, text_models=[], tts_models=models, log=print)) for n, v in keys]
    everyone = [c for _, c in clients]
    g = everyone[0]

    def tts(text, **kw):
        return with_next_key(clients, lambda c: c.tts(text, **kw))
    segs = [(style, p) for style, seg in parse_segments(text) for p in split_text(seg)]
    tagged = any(style != NEUTRAL for style, _ in segs)
    text = " ".join(p for _, p in segs)
    print(f"текст: {len(text.split())} сөз → {len(segs)} TTS суроо ({lang}, {voice}, эмоция: {'ооба' if tagged else 'жок'})")
    pcm_all, rate, marks, pos = [], 24000, [], 0.0
    listen = _whisper(lang) if tagged else None
    # Эмоция менен: бир гана модель — квота ортодо бүтсө запас модель үндүн тембрин алмаштырып койбосун.
    one = g.tts_models[:1] if tagged else None
    failed = ""
    for i, (style, p) in enumerate(segs, 1):
        try:
            if tagged:
                pcm, rate, check = speak(lambda t, st, v: tts(t, voice=voice, style=st, variant=v, models=one, lang=lang), listen, p, style)
                pcm = level(pcm)
            else:
                (pcm, rate), check = tts(p, voice=voice, style=style, variant=2, lang=lang), {}
        except Exception as e:  # даяр бөлүктөр жоголбойт: сакталат, калганы кийин улантылат
            failed = f"{i}/{len(segs)}: {type(e).__name__}: {str(e)[:200]}"
            print(f"::error::{failed}")
            break
        if pcm_all:
            pcm_all.append(b"\x00\x00" * int(rate * 0.35))
            pos += 0.35
        pcm_all.append(pcm)
        check["key"] = clients[0][0]
        sec = len(pcm) / 2 / rate
        marks.append({"start": round(pos, 2), "seconds": round(sec, 2), "style": style, "text": p, **check})
        pos += sec
        print(f"  {i}/{len(segs)} ✓ {sec:.1f} сек")
    if not pcm_all:
        return 1
    pcm = b"".join(pcm_all)
    wav = out / "voice.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-c:a", "libmp3lame", "-b:a", "192k", str(out / "voice.mp3")], check=True)
    rep = {"words": len(text.split()), "parts": len(segs), "segments": marks, "seconds": round(len(pcm) / 2 / rate, 2), "rate": rate,
           "voice": voice, "lang": lang, "key_fp": {n: hashlib.sha256(v.encode()).hexdigest()[:8] for n, v in keys},
           "models_used": sorted({u.get("model") for c in everyone for u in c.usage if u.get("model")}),
           "requests": sum(c.requests for c in everyone),
           "complete": not failed, "failed": failed}
    (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps(rep, ensure_ascii=False))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
