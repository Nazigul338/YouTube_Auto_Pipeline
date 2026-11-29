"""Испанча SRT субтитрлер жана транскрипт."""
from __future__ import annotations

import re
import textwrap

LINE = 42
CUE = 84


def ts(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_text(text: str, limit: int = CUE) -> list[str]:
    if len(text) <= limit:
        return [text]
    parts = re.split(r"(?<=[.!?…;:,])\s+", text)
    chunks, cur = [], ""
    for p in parts:
        if len(p) > limit:
            for w in textwrap.wrap(p, limit):
                if cur:
                    chunks.append(cur)
                    cur = ""
                chunks.append(w)
            continue
        if cur and len(cur) + 1 + len(p) > limit:
            chunks.append(cur)
            cur = p
        else:
            cur = f"{cur} {p}".strip()
    if cur:
        chunks.append(cur)
    return chunks


def wrap2(text: str) -> str:
    if len(text) <= LINE:
        return text
    lines = textwrap.wrap(text, width=max(LINE, (len(text) + 1) // 2 + 4))
    return "\n".join(lines[:2]) if len(lines) <= 2 else "\n".join(textwrap.wrap(text, LINE))


def build_srt(items: list[tuple[float, float, str]]) -> str:
    """items: [(start, end, spanish text)] (жайгаштырылган убакыт)"""
    cues = []
    for start, end, text in items:
        chunks = split_text(text.strip())
        total_chars = sum(len(c) for c in chunks) or 1
        t = start
        for c in chunks:
            d = (end - start) * len(c) / total_chars
            cues.append((t, t + d, c))
            t += d
    out = []
    for i, (s, e, c) in enumerate(cues, 1):
        e = max(e, s + 0.5)
        if i < len(cues):
            e = min(e, cues[i][0] - 0.01)
        out.append(f"{i}\n{ts(s)} --> {ts(e)}\n{wrap2(c)}\n")
    return "\n".join(out)


def transcript(units, placements) -> str:
    pl = {p.id: p for p in placements}
    lines = []
    for u in units:
        p = pl[u.id]
        lines.append(f"[{ts(p.start)[:-4]}] {u.es}")
    return "\n".join(lines) + "\n"
