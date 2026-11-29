"""Испанча фразаларды баштапкы убакытка жайгаштыруу (кабатташуусуз) жана үн жолун куруу."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import media
from .asr import Unit

TRIM = ("silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.02,"
        "areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.05,areverse")


@dataclass
class Placement:
    id: int
    start: float
    end: float
    tempo: float
    raw_dur: float
    drift: float        # start - англисче башталышы (оң = кечигүү)
    overflow: bool      # max_tempo'дон тез болушу керек эле


def trim_tts(mp3: Path, wav: Path, sr: int) -> float:
    """ElevenLabs файлынын башы/аягындагы тыныштыкты кесип, wav кылат. -> узактык (сек)."""
    if not wav.exists() or wav.stat().st_mtime < mp3.stat().st_mtime:
        media.ff("-i", str(mp3), "-af", TRIM, "-ac", "1", "-ar", str(sr), "-c:a", "pcm_s16le", str(wav))
    return media.duration(wav)


def place(units: list[Unit], durs: dict[int, float], total: float, cfg) -> list[Placement]:
    out: list[Placement] = []
    prev_end = 0.0
    for i, u in enumerate(units):
        d = durs[u.id]
        start = max(u.start - cfg.lead, prev_end + cfg.gap, 0.0)
        limit = (units[i + 1].start + cfg.borrow) if i + 1 < len(units) else total - 0.05
        avail = max(0.05, limit - start)
        need = d / avail
        overflow = need > cfg.max_tempo
        tempo = min(max(1.0, need), cfg.hard_tempo)
        end = start + d / tempo
        if i + 1 == len(units) and end > total - 0.02:      # акыркы фраза видеодон чыкпасын
            tempo = max(tempo, d / max(0.05, total - 0.02 - start))
            end = start + d / tempo
            overflow = overflow or tempo > cfg.max_tempo
        out.append(Placement(u.id, round(start, 3), round(end, 3), round(tempo, 4), round(d, 3),
                             round(start - u.start, 3), overflow))
        prev_end = end
    return out


def atempo_chain(t: float) -> str:
    parts = []
    while t > 2.0:
        parts.append("atempo=2.0")
        t /= 2.0
    parts.append(f"atempo={t:.5f}")
    return ",".join(parts)


def render_voice(placements: list[Placement], wavs: dict[int, Path], total: float, sr: int,
                 out: Path) -> Path:
    n = int(round(total * sr))
    track = np.zeros(n, dtype=np.float32)
    owner = np.zeros(n, dtype=np.int32)
    fade = int(0.008 * sr)
    for p in placements:
        af = atempo_chain(p.tempo) if abs(p.tempo - 1.0) > 1e-3 else None
        a = media.decode(wavs[p.id], sr, 1, af=af)
        if len(a) > 2 * fade:
            ramp = np.linspace(0, 1, fade, dtype=np.float32)
            a[:fade] *= ramp
            a[-fade:] *= ramp[::-1]
        s = int(round(p.start * sr))
        e = min(n, s + len(a))
        if np.any(owner[s:e]):
            raise media.DubError(f"фразалар кабатташып калды (фраза {p.id})")
        track[s:e] += a[:e - s]
        owner[s:e] = p.id
    return media.write_wav(out, track, sr)
