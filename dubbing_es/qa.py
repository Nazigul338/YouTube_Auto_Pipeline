"""Экспорттон мурунку/кийинки милдеттүү текшерүүлөр. FAIL болсо — final_spanish.mp4 берилбейт."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

import numpy as np

from . import media

PASS, WARN, FAIL = "PASS", "WARN", "FAIL"


@dataclass
class Check:
    name: str
    status: str
    detail: str


def norm_words(text: str) -> list[str]:
    import unicodedata
    t = unicodedata.normalize("NFD", text.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9ñ]+", t)


def recall(reference: str, heard: str) -> float:
    ref, got = Counter(norm_words(reference)), Counter(norm_words(heard))
    total = sum(ref.values())
    return 1.0 if not total else sum(min(c, got[w]) for w, c in ref.items()) / total


def speech_coverage(vocals_path, units, sr: int = 16000) -> tuple[float, float]:
    """Үн агымындагы активдүү сүйлөөнүн канча бөлүгү транскрипт фразаларына кирди. -> (coverage, active_sec)"""
    a = media.decode(vocals_path, sr, 1)
    hop = int(0.05 * sr)
    n = len(a) // hop
    if n == 0:
        return 1.0, 0.0
    rms = np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    thr = max(0.012, 0.15 * float(np.percentile(rms, 95)))
    active = rms > thr
    # кыска шыңгырларды эсептебөө (≥0.3 сек катар активдүүлүк гана)
    k = 6
    run = np.convolve(active.astype(int), np.ones(k, dtype=int), "same") >= k
    covered = np.zeros(n, dtype=bool)
    for u in units:
        covered[max(0, int((u.start - 0.4) / 0.05)): int((u.end + 0.4) / 0.05) + 1] = True
    act = run.sum()
    return (1.0 if act == 0 else float((run & covered).sum() / act)), float(act * 0.05)


def check_all(cfg, units, placements, final_info, src_total, back_asr_text, residual_words,
              en_words, coverage) -> list[Check]:
    c: list[Check] = []
    missing = [u.id for u in units if not u.es.strip()]
    c.append(Check("Бардык фразалар которулду", FAIL if missing else PASS,
                   f"{len(units) - len(missing)}/{len(units)}" + (f"; жок: {missing}" if missing else "")))
    en_c, es_c = sum(len(u.en) for u in units), sum(len(u.es) for u in units)
    ratio = es_c / max(1, en_c)
    short = [u.id for u in units if len(u.en) > 25 and len(u.es) < 0.6 * len(u.en)]
    c.append(Check("Котормо кыскартылган жок (ES/EN символ)", FAIL if ratio < 0.85 else (WARN if short else PASS),
                   f"катыш {ratio:.2f}" + (f"; кыска фразалар: {short[:10]}" if short else "")))
    cov, act = coverage
    st = FAIL if cov < cfg.min_speech_coverage else (WARN if cov < cfg.warn_speech_coverage else PASS)
    c.append(Check("Сүйлөө өткөрүлгөн жок (vocals ↔ транскрипт)", st, f"{cov * 100:.1f}% ({act:.1f} сек сүйлөө)"))
    over = [(a.id, b.id) for a, b in zip(placements, placements[1:]) if a.end > b.start - 0.02]
    c.append(Check("Үндөр кабатташпайт", FAIL if over else PASS, "кабатташуу жок" if not over else str(over[:10])))
    md = max((abs(p.drift) for p in placements), default=0.0)
    mean = float(np.mean([abs(p.drift) for p in placements])) if placements else 0.0
    c.append(Check("Синхрон (фраза башталышы)", FAIL if md > cfg.max_drift else (WARN if md > 0.5 else PASS),
                   f"орточо {mean:.2f} сек, макс {md:.2f} сек"))
    mt = max((p.tempo for p in placements), default=1.0)
    fast = [p.id for p in placements if p.tempo > cfg.max_tempo]
    c.append(Check("Табигый ылдамдык (atempo)", FAIL if mt > cfg.hard_tempo + 1e-3 else (WARN if fast else PASS),
                   f"макс ×{mt:.3f}" + (f"; ×{cfg.max_tempo}'дан тез: {fast}" if fast else "")))
    r = recall(" ".join(u.es for u in units), back_asr_text)
    c.append(Check("Испанча үн толук (Whisper кайра угуу)", FAIL if r < cfg.min_back_asr_recall else PASS,
                   f"сөздөрдүн {r * 100:.1f}% угулду"))
    res = residual_words / max(1, en_words)
    c.append(Check("Англисче сүйлөө алынды (фондо калдык)",
                   FAIL if res > cfg.max_residual_en else (WARN if res > cfg.warn_residual_en else PASS),
                   f"{residual_words} сөз / {en_words} ({res * 100:.1f}%)"))
    v, a = final_info["video"], final_info["audio"]
    ok_codec = v and a and v["codec"] == "h264" and a["codec"] == "aac"
    c.append(Check("Формат MP4 H.264 + AAC", PASS if ok_codec else FAIL,
                   f"{v and v['codec']} + {a and a['codec']}"))
    if v and a:
        d1, d2 = abs(v["duration"] - a["duration"]), abs(v["duration"] - src_total)
        c.append(Check("Видео/аудио узактыгы", FAIL if max(d1, d2) > cfg.max_av_diff else PASS,
                       f"видео {v['duration']:.3f}, аудио {a['duration']:.3f}, баштапкы {src_total:.3f} сек"))
    last = placements[-1].end if placements else 0
    c.append(Check("Акыркы фраза видеонун ичинде", FAIL if last > src_total + 0.01 else PASS,
                   f"{last:.2f} / {src_total:.2f} сек"))
    return c
