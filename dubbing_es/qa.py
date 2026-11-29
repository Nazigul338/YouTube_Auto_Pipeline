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
    exp_n, got_n = len(norm_words(" ".join(u.es for u in units))), len(norm_words(back_asr_text))
    extra = got_n / max(1, exp_n)
    c.append(Check("Кайталанган/ашыкча үн жок (угулган/күтүлгөн сөз)", FAIL if extra > 1.12 else PASS,
                   f"{got_n}/{exp_n} = {extra:.2f}"))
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


def audio_metrics(mix_path, voice_path, bg_path, placements, back_words, sr: int = 48000) -> dict:
    """Үн сапаты жана синхрондун угуу аркылуу текшерүүсү."""
    m = media.decode(mix_path, sr, 2)
    peak = float(np.abs(m).max()) if m.size else 0.0
    clip = float((np.abs(m) >= 0.999).mean()) if m.size else 0.0
    # фон: үн сүйлөп жаткан учурлардагы гана (дикторду канчалык баспайт)
    bg = media.decode(bg_path, sr, 1)
    vo = media.decode(voice_path, sr, 1)
    mask = np.zeros(max(len(bg), len(vo)), dtype=bool)
    for p in placements:
        mask[int(p.start * sr): int(p.end * sr)] = True

    def rms_db(x, msk):
        x = x[: len(msk)]
        msk = msk[: len(x)]
        v = x[msk] if msk.any() else x
        return round(20 * np.log10(np.sqrt(np.mean(v.astype(np.float64) ** 2)) + 1e-9), 1)
    v_db, b_db = rms_db(vo, mask), rms_db(bg, mask)
    # синхрон «кулак менен»: ар фраза өз убакыт терезесинде угулдубу
    heard = 0
    for p in placements:
        if any(p.start - 0.3 <= (w.start + w.end) / 2 <= p.end + 0.3 for w in back_words):
            heard += 1
    return {"peak_db": round(20 * np.log10(peak + 1e-9), 2), "clip_ratio": clip, "voice_lufs": v_db,
            "bg_lufs": b_db, "voice_over_bg": round(v_db - b_db, 1),
            "placement_heard": heard / max(1, len(placements))}


def check_audio(cfg, a: dict, lufs: float) -> list[Check]:
    c = []
    c.append(Check("Клиппинг жок", FAIL if a["clip_ratio"] > 1e-4 else PASS,
                   f"чоку {a['peak_db']} dBFS, клиппинг {a['clip_ratio'] * 100:.3f}%"))
    d = abs(lufs - cfg.target_lufs)
    c.append(Check("Громкость (−14 LUFS YouTube)", FAIL if d > 2 * cfg.lufs_tolerance else (WARN if d > cfg.lufs_tolerance else PASS),
                   f"{lufs} LUFS"))
    c.append(Check("Диктор фондон ачык угулат", FAIL if a["voice_over_bg"] < cfg.min_voice_over_bg - 3 else
                   (WARN if a["voice_over_bg"] < cfg.min_voice_over_bg else PASS), f"{a['voice_over_bg']} LU"))
    c.append(Check("Ар фраза өз убактысында угулат (кайра угуу)",
                   FAIL if a["placement_heard"] < cfg.min_placement_heard else PASS,
                   f"{a['placement_heard'] * 100:.0f}%"))
    al = a.get("align") or []
    if al:
        worst = min(b["coverage"] for b in al)
        c.append(Check("TTS тексти толук окулду (блок ↔ текст)",
                       FAIL if worst < cfg.min_align_coverage else PASS,
                       ", ".join(f"{b['block']} {b['coverage'] * 100:.0f}%" for b in al)))
    return c
