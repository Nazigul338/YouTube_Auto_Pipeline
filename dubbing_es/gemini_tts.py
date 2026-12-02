"""Испанча үн: Gemini 3.8 Flash TTS (акысыз деңгээл), бир эле үн (voice) бардык видеодо.

Акысыз күнүмдүк суроо лимити аз болгондуктан, фразалар ~1500 символдук БЛОКТОРГО бириктирилип бир суроо менен
окулат (35 сек сынак = 1 суроо, 8 мүн видео ≈ 5 суроо). Андан кийин Whisper (испанча, сөз убактысы) блоктун
аудиосун угуп, ар фразанын так чек арасын табат (текст ↔ угулган сөздөр тегиздөө) жана жымжырт жерден кесет.
Окулбай калган фраза болсо — ошолор гана кийинки «оңдоо» блогунда кайра окулат.
Ар фраза кэштелет (`work/tts/NNNN.wav` + `.json`) — кайра иштеткенде квота коротулбайт.
"""
from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path

import numpy as np

from . import media, sync
from .media import DubError
from .qa import norm_words

DIRECTOR = """You are a professional Spanish (neutral Latin-American) dubbing voice actor recording a film/video
dub. Perform the SCRIPT below in Spanish exactly as written: every line, in order, nothing added, nothing skipped,
no notes read aloud. Deliver it like cinematic narration and natural dialogue: real emotion, believable breathing,
natural emphasis and realistic pauses. Leave a clear pause (about half a second) between consecutive lines.
Overall pace: {pace}. Keep one consistent voice and character throughout.

ACTING NOTES (do NOT read these aloud):
{notes}

SCRIPT:
{script}"""


def _pace(chars: int, seconds: float) -> str:
    cps = chars / max(1.0, seconds)
    if cps > 15.5:
        return "brisk and energetic conversational pace (the lines must fit tight timing), never rushed or slurred"
    if cps < 11:
        return "calm, unhurried, with room to breathe"
    return "natural conversational storytelling pace"


class GeminiTTS:
    name = "gemini"

    def __init__(self, voice: str = "Orus", model: str = "gemini-3.8-flash-tts", gem=None, asr=None,
                 block_chars: int = 3000, log=print):
        from .gemini_free import FREE_TTS, GeminiFree
        if model not in FREE_TTS:
            raise DubError(f"TTS модели {model} акысыз ак тизмеде жок")
        self.gem = gem or GeminiFree(log=log)
        self.voice, self.model, self.block_chars, self.log = voice, model, block_chars, log
        self.voice_id = self.voice_name = voice
        self.asr = asr                       # fn(path, model, lang, vad) -> [Word]
        self.requests = 0
        self.chars_used = 0
        self.align_stats: list[dict] = []

    # ---- кэш
    def _key(self, text: str) -> str:
        return hashlib.sha1(json.dumps([self.model, self.voice, text], ensure_ascii=False).encode()).hexdigest()[:16]

    def cached(self, work: Path, u) -> bool:
        meta = work / "tts" / f"{u.id:04d}.json"
        return (work / "tts" / f"{u.id:04d}.wav").exists() and meta.exists() and \
            json.loads(meta.read_text()).get("key") == self._key(u.es)

    def blocks(self, units) -> list[list]:
        out, cur, n = [], [], 0
        for u in units:
            if cur and n + len(u.es) > self.block_chars:
                out.append(cur)
                cur, n = [], 0
            cur.append(u)
            n += len(u.es) + 1
        if cur:
            out.append(cur)
        return out

    def estimate_requests(self, work: Path, units) -> int:
        return len(self.blocks([u for u in units if not self.cached(work, u)]))

    # ---- негизги
    def render(self, units, work: Path, delivery: dict[int, str] | None = None, qa_model: str = "small"):
        """Бардык фразанын үнүн даярдайт (кэш + блоктор). -> ({id: wav}, {id: узактык})"""
        tdir = work / "tts"
        tdir.mkdir(parents=True, exist_ok=True)
        delivery = delivery or {}
        todo = [u for u in units if not self.cached(work, u)]
        for round_ in range(3):
            if not todo:
                break
            missed = []
            blocks = self.blocks(todo)
            for bi, block in enumerate(blocks):
                missed += self._render_block(block, tdir, delivery, qa_model, f"r{round_}b{bi}")
                self.log(f"   🎙 TTS блок {bi + 1}/{len(blocks)}: {len(block)} фраза ✓ (кэшке сакталды)")
            if missed:
                self.log(f"   ↻ {len(missed)} фраза так окулган жок — кайра окутам ({round_ + 1}/2)")
            todo = missed
        if todo:
            raise DubError(f"Gemini TTS {len(todo)} фразаны туура окуган жок: {[u.id for u in todo]}")
        wavs = {u.id: tdir / f"{u.id:04d}.wav" for u in units}
        durs = {u.id: media.duration(wavs[u.id]) for u in units}
        return wavs, durs

    def _render_block(self, block, tdir: Path, delivery, qa_model, tag) -> list:
        span = (block[-1].end - block[0].start) + 1.0
        chars = sum(len(u.es) for u in block)
        notes = "\n".join(f"- line {i + 1}: {delivery.get(u.id) or 'natural, sincere'}" for i, u in enumerate(block))
        prompt = DIRECTOR.format(pace=_pace(chars, span), notes=notes, script="\n".join(u.es for u in block))
        pcm, rate = self.gem.tts(prompt, self.voice, (self.model,))
        self.requests += 1
        self.chars_used += chars
        raw = tdir / f"block_{tag}.wav"
        media.write_wav(raw, np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0, rate)
        words = self.asr(raw, qa_model, "es", False)
        cuts, cov = align(block, words, raw)
        cuts = drop_suspicious(block, cuts)
        self.align_stats.append({"block": tag, "lines": len(block), "coverage": cov})
        missed = []
        for u in block:
            c = cuts.get(u.id)
            if c is None:
                missed.append(u)
                continue
            mp = tdir / f"{u.id:04d}.cut.wav"
            media.ff("-i", str(raw), "-ss", f"{c[0]:.3f}", "-to", f"{c[1]:.3f}", "-ac", "1", "-ar", "44100",
                     "-c:a", "pcm_s16le", str(mp))
            sync.trim_tts(mp, tdir / f"{u.id:04d}.wav", 44100)
            mp.unlink(missing_ok=True)
            (tdir / f"{u.id:04d}.json").write_text(json.dumps(
                {"key": self._key(u.es), "text": u.es, "block": tag}, ensure_ascii=False))
        return missed


def align(block, words, wav: Path, min_cov: float = 0.6) -> tuple[dict[int, tuple[float, float]], float]:
    """Фразалардын тексти ↔ Whisper сөздөрү. -> ({id: (башы, аягы)}, жалпы дал келүү)."""
    exp, owner = [], []
    for u in block:
        for w in norm_words(u.es):
            exp.append(w)
            owner.append(u.id)
    heard = []
    for w in words:
        for t in norm_words(w.w):
            heard.append((t, w.start, w.end))
    sm = difflib.SequenceMatcher(None, exp, [h[0] for h in heard], autojunk=False)
    match: dict[int, list[int]] = {u.id: [] for u in block}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            match[owner[a + k]].append(b + k)
    total = len(exp)
    cov = sum(len(v) for v in match.values()) / max(1, total)
    spans = {}
    for u in block:
        n_exp = sum(1 for o in owner if o == u.id)
        idx = match[u.id]
        if n_exp and len(idx) / n_exp >= min_cov:
            spans[u.id] = (heard[min(idx)][1], heard[max(idx)][2])
    # тартип бузулса (кийинки фраза мурункусунан эрте) — экөө тең ишенимсиз
    ids = [u.id for u in block if u.id in spans]
    for a, b in zip(ids, ids[1:]):
        if spans[b][0] < spans[a][1] - 0.05:
            spans.pop(b, None)
    audio = media.decode(wav, 16000, 1)
    dur = len(audio) / 16000
    cuts = {}
    ordered = [u.id for u in block]
    for i, uid in enumerate(ordered):
        if uid not in spans:
            continue
        s, e = spans[uid]
        prev = next((spans[o] for o in reversed(ordered[:i]) if o in spans), None)
        nxt = next((spans[o] for o in ordered[i + 1:] if o in spans), None)
        start = _quiet_point(audio, prev[1], s) if prev else max(0.0, s - 0.25)
        end = _quiet_point(audio, e, nxt[0]) if nxt else min(dur, e + 0.6)
        cuts[uid] = (max(0.0, start), min(dur, max(end, s + 0.2)))
    return cuts, round(cov, 3)


def drop_suspicious(block, cuts: dict, factor: float = 1.6, slack: float = 0.8) -> dict:
    """Кесилген бөлүк өз текстинен өтө узун болсо (коңшу фразанын үнү кирип кеткен) — ишенимсиз, кайра окулат.
    ENIAC run #46293705554: катар 14 фраза ашыкча узун кесилип, «орунга сыйбайт» деп кыскартылган."""
    lens = {u.id: max(1, len(u.es)) for u in block if u.id in cuts}
    if len(lens) < 3:
        return cuts
    durs = sorted((cuts[i][1] - cuts[i][0]) / lens[i] for i in lens)
    spc = durs[len(durs) // 2]                       # сек/символ — блоктун медианасы
    return {i: c for i, c in cuts.items()
            if i not in lens or (c[1] - c[0]) <= factor * lens[i] * spc + slack}


def _quiet_point(audio: np.ndarray, a: float, b: float, sr: int = 16000) -> float:
    """[a, b] аралыгындагы эң тынч чекит (кесүү үчүн)."""
    if b - a < 0.06:
        return (a + b) / 2
    i0, i1 = int(a * sr), int(b * sr)
    seg = audio[i0:i1]
    hop = int(0.01 * sr)
    if len(seg) < 2 * hop:
        return (a + b) / 2
    n = len(seg) // hop
    e = (seg[: n * hop].reshape(n, hop) ** 2).mean(1)
    return a + (int(np.argmin(e)) * hop + hop / 2) / sr
