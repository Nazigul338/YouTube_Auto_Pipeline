"""Genghis сынагынын монтаж жардамчылары (сүрөт/Remotion эмес бөлүгү): убакыт сызыгы, үн, субтитр, xfade, QA.

Баары таза функциялар — Actions'тан тышкары да текшерилет (tests/test_genghis_edit.py эмес, жергиликтүү smoke).
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np

from . import sfx_synth as sx

FPS = 30
SR = sx.SR
DUR = 60.0
FALLBACK_REL = [0.0, 3.6, 7.0, 11.0, 15.0, 19.0, 23.5, 27.0, 31.0, 35.0, 39.0, 44.0, 49.0, 53.5, 57.0]
MIN_SHOT = 2.4


# ------------------------------------------------------------------ терезе жана убакыт сызыгы
def pick_window(words: list[tuple[str, float, float]], approx: float, dur: float = DUR) -> float:
    """60 сек терезе: башы жана аягы СӨЗДҮН ичине тушпайт, паузага (сүйлөм чегине) жакын; аягы `hubs` сөзүнөн кийин
    (сүйлөм жарым-жартылай үзүлбөсүн). Башы `yet genghis…` сүйлөмүнүн айланасында (−2.0…+1.0 сек)."""
    yet = next((s for i, (w, s, _e) in enumerate(words) if w == "yet" and abs(s - approx) < 12 and i + 1 < len(words)
                and words[i + 1][0].startswith("genghis")), None)
    base = (yet - 0.25) if yet is not None else approx
    hubs_end = next((e for w, s, e in words if w == "hubs" and s > base), None)

    def gap(t: float) -> float:
        if any(s + 0.02 < t < e - 0.02 for _w, s, e in words):
            return 0.0
        prev_end = max((e for _w, _s, e in words if e <= t + 0.02), default=t - 1)
        next_start = min((s for _w, s, _e in words if s >= t - 0.02), default=t + 1)
        return max(0.0, min(next_start - prev_end, 2.0))

    cands = []
    for k in range(-40, 21):
        a = base + k * 0.05
        end = a + dur
        if hubs_end is not None and end < hubs_end + 0.02:
            continue
        gs, ge = gap(a), gap(end)
        if gs <= 0 or ge <= 0:
            continue
        cands.append((min(gs, ge, 0.9) - 0.03 * abs(a - base), a))
    return round(max(cands)[1], 3) if cands else round(base, 3)


def find_phrase(rel: list[tuple[str, float, float]], phrase: tuple[str, ...], after: float) -> float | None:
    n = len(phrase)
    for i in range(len(rel) - n + 1):
        if rel[i][1] >= after and all(rel[i + k][0].startswith(phrase[k]) for k in range(n)):
            return rel[i][1]
    return None


def timeline(rel: list[tuple[str, float, float]], anchors: list[tuple[str, ...] | None], lead: float = 0.18) -> tuple[list[float], list[str]]:
    """Ар кадрдын башы (сек, 0..DUR) — баяндамадагы сөзгө байланган; табылбаса — болжолдуу убакыт."""
    out, notes, prev = [0.0], [], 0.0
    for i, ph in enumerate(anchors[1:], 1):
        t = find_phrase(rel, ph, prev + 1.0) if ph else None
        if t is None:
            t = FALLBACK_REL[i]
            notes.append(f"кадр {i + 1}: «{' '.join(ph or ())}» табылган жок → болжолдуу {t}")
        else:
            t = max(0.0, t - lead)
        if t < prev + MIN_SHOT:
            notes.append(f"кадр {i + 1}: {t:.2f} → {prev + MIN_SHOT:.2f} (эң кыска {MIN_SHOT} сек)")
            t = prev + MIN_SHOT
        out.append(round(round(t * FPS) / FPS, 4))
        prev = out[-1]
    out.append(DUR)
    return out, notes


def frames_plan(bounds: list[float], tr_sec: list[float]) -> list[dict]:
    """Ар клиптин башы/узундугу (кадр менен). tr_sec[i] — i-кадрга КИРҮҮ өтүүсү (i=0 үчүн 0)."""
    B = [round(b * FPS) for b in bounds]
    tr = [0] + [max(2, 2 * round(t * FPS / 2)) for t in tr_sec[1:]]
    n = len(B) - 1
    plan = []
    for i in range(n):
        start = B[i] - (tr[i] // 2 if i else 0)
        end = B[i + 1] + (tr[i + 1] // 2 if i < n - 1 else 0)
        plan.append({"i": i, "start_f": start, "len_f": end - start, "tr_in_f": tr[i], "bound_f": B[i], "seconds": (end - start) / FPS,
                     "shot_seconds": (B[i + 1] - B[i]) / FPS})
    return plan


def xfade_graph(plan: list[dict], names: list[str]) -> tuple[str, str]:
    """[n0]..[n(n-1)] → соңку жапсырма; offset = (чек ара − өтүү/2). Узундугу так bounds[-1]."""
    parts, last = [], "[n0]"
    for i in range(1, len(plan)):
        off = (plan[i]["bound_f"] - plan[i]["tr_in_f"] / 2) / FPS
        d = plan[i]["tr_in_f"] / FPS
        out = f"[x{i}]"
        parts.append(f"{last}[n{i}]xfade=transition={names[i]}:duration={d:.4f}:offset={off:.4f}{out}")
        last = out
    return ";".join(parts), last


# ------------------------------------------------------------------ субтитр (ASS)
PROPER = {"genghis": "Genghis", "khan": "Khan", "khans": "Khan's", "mongol": "Mongol", "khwarazmian": "Khwarazmian", "samarkand": "Samarkand",
          "bukhara": "Bukhara", "silk": "Silk", "road": "Road", "asia": "Asia", "central": "Central", "great": "Great", "wall": "Wall"}


def _fmt(t: float) -> str:
    h, rem = divmod(max(0.0, t), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def ass_from_words(rel: list[tuple[str, float, float]], path: Path, font: str = "DejaVu Sans", tmax: float = DUR) -> int:
    merged: list[tuple[str, float, float]] = []
    for w, s_, e_ in rel:
        if merged and merged[-1][0] in ("k", "kh", "khw") and w.startswith(("warazm", "arazm", "warizm")):
            merged[-1] = ("khwarazmian", merged[-1][1], e_)
        elif merged and merged[-1][0] == "h" and w.startswith("warazm") and len(merged) > 1 and merged[-2][0] == "k":
            merged[-2:] = [("khwarazmian", merged[-2][1], e_)]
        elif merged and len(w) == 1 and len(merged[-1][0]) == 1 and w.isalpha() and merged[-1][0].isalpha() and s_ - merged[-1][2] < 0.3:
            merged[-1] = (merged[-1][0] + w, merged[-1][1], e_)          # «a y i c h i» → «ayichi»
        else:
            merged.append((w, s_, e_))
    rel = merged
    chunks, cur = [], []
    for w, s, e in rel:
        if cur and (len(cur) >= 6 or s - cur[-1][2] > 0.55):
            chunks.append(cur)
            cur = []
        cur.append((w, s, e))
    if cur:
        chunks.append(cur)
    lines = []
    for k, ch in enumerate(chunks):
        a = max(0.0, ch[0][1] - 0.06)
        b = ch[-1][2] + 0.28
        if k + 1 < len(chunks):
            b = min(b, chunks[k + 1][0][1] - 0.04)
        words = [PROPER.get(w, w) for w, _s, _e in ch]
        if k == 0 or words[0][0].islower():
            words[0] = words[0][0].upper() + words[0][1:]
        text = " ".join(words)
        lines.append(f"Dialogue: 0,{_fmt(a)},{_fmt(min(b, tmax))},Main,,0,0,0,,{{\\fad(80,120)}}{text}")
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
            "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,"
            "ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
            f"Style: Main,{font},66,&H00FFFFFF,&H000000FF,&H00101010,&H80000000,-1,0,0,0,100,100,0.5,0,1,3.6,1.6,2,110,110,70,1\n\n"
            "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


# ------------------------------------------------------------------ үн: музыка + эффекттер (баары синтез, CC0)
def _norm(st: np.ndarray, peak: float = 0.9) -> np.ndarray:
    m = float(np.max(np.abs(st))) or 1.0
    return st * (peak / m)


def _fade(st: np.ndarray, a: float, b: float) -> np.ndarray:
    n = len(st)
    env = np.ones(n)
    na, nb = min(n // 2, int(a * SR)), min(n // 2, int(b * SR))
    if na:
        env[:na] = np.linspace(0, 1, na) ** 1.5
    if nb:
        env[-nb:] = np.linspace(1, 0, nb) ** 1.5
    return st * env[:, None]


def hoof_thunder(dur: float, seed: int, period: float = 0.52) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.zeros(n)
    k = 0
    while k * period < dur:
        for off, amp in ((0.0, 1.0), (0.13, 0.75), (0.27, 0.9)):
            t0 = k * period + off
            m = t >= t0
            env[m] += amp * np.exp(-(t[m] - t0) / 0.075)
        k += 1
    low = sx.tv_band(sx.colored_noise(n, 1.0, rng), 40, 180) * env
    clop = sx.tv_band(sx.colored_noise(n, 0.3, rng), 900, 3400) * env ** 2 * 0.22
    mono = low + clop
    pan = 0.5 + 0.35 * np.sin(2 * np.pi * t / max(dur, 1.0))
    st = np.stack([mono * (1 - pan * 0.5), mono * (0.5 + pan * 0.5)], axis=1)
    return _norm(st, 0.8)


def fire_crackle(dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    roar = sx.tv_band(sx.colored_noise(n, 1.4, rng), 60, 500) * (0.6 + 0.4 * np.sin(2 * np.pi * np.arange(n) / SR / 2.3))
    clicks = np.zeros(n)
    for _ in range(int(dur * 38)):
        i = int(rng.random() * (n - 800))
        L = int(rng.uniform(40, 500))
        clicks[i:i + L] += rng.normal(0, 1, L) * np.exp(-np.arange(L) / (L / 4)) * rng.uniform(0.3, 1.0)
    mono = roar * 0.5 + sx.tv_band(clicks, 1200, 9000) * 0.9
    return _norm(np.stack([mono, np.roll(mono, 97)], axis=1), 0.7)


def make_bed(path: Path, dur: float, plan: dict, narr_rms: float, seed: int = 7) -> dict:
    """plan: {cav: [(t0,t1)], siege: (t0,t1), booms: [t], whooshes: [(t, dir)], drums: [(t0,t1,period)], swells: [t]}"""
    N = int(dur * SR)
    t = np.arange(N) / SR
    bed = np.zeros((N, 2))

    def add(sig: np.ndarray, t0: float, gain: float) -> None:
        i = max(0, int(t0 * SR))
        j = min(N, i + len(sig))
        if j > i:
            bed[i:j] += sig[: j - i] * gain

    # 1) дрон (D minor) — жай dynamics: кавалерия/чабуулдарда күчөйт
    inten = np.full(N, 0.35)
    fires = plan.get("fires") or [plan["siege"]]
    for a, b in plan["cav"] + fires:
        inten += 0.5 * np.clip(np.minimum((t - a + 0.8) / 1.2, (b - t + 0.8) / 1.2), 0, 1)
    drone = np.zeros(N)
    for k, (f, amp) in enumerate(((73.42, 1.0), (110.0, 0.7), (146.83, 0.5), (174.61, 0.33), (220.0, 0.22))):
        drone += amp * np.sin(2 * np.pi * f * t + k) * (0.78 + 0.22 * np.sin(2 * np.pi * t / (6 + 1.7 * k)))
    drone *= inten
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t)
    strings = (0.12 * np.sin(2 * np.pi * 293.66 * t * vib) + 0.09 * np.sin(2 * np.pi * 349.23 * t * vib) + 0.07 * np.sin(2 * np.pi * 440 * t * vib)) * np.clip(inten - 0.4, 0, 1)
    bed += np.stack([drone + strings, drone * 0.94 + strings * 1.05], axis=1) * 0.22
    # 2) жел
    wind = np.tile(sx.wind(seed), (int(np.ceil(dur / sx.BED)) + 1, 1))[:N]
    bed += _norm(wind, 0.8) * 0.16
    # 3) барабан (taiko) — кавалерия, чабуул
    drum = _norm(sx.boom(1.5, 105, 42, 0.5, seed + 1), 0.9)
    for t0, t1, per in plan["drums"]:
        x = t0
        while x < t1 - 0.2:
            add(drum, x, 0.5)
            x += per
    # 4) туяк тагыры (кавалерия кадрлары), от/жалын (курчоо)
    for k, (a, b) in enumerate(plan["cav"]):
        add(_fade(hoof_thunder(b - a + 0.8, seed + 10 + k), 0.5, 0.7), a - 0.3, 0.55)
    for k, (a, b) in enumerate(fires):
        add(_fade(fire_crackle(b - a + 1.0, seed + 30 + k), 0.6, 0.8), a - 0.4, 0.45)
    # 5) акценттер: braam/boom + whoosh (өтүүлөр)
    for tb in plan["booms"]:
        add(_norm(sx.braam(2.6, 55.0, seed + 40), 0.9), tb, 0.5)
    for i, (tw, d) in enumerate(plan["whooshes"]):
        add(_norm(sx.whoosh(0.9, 0.5, d, seed + 50 + i), 0.9), tw - 0.5, 0.3)
    bed = _fade(bed, 0.6, 1.0)
    rms = float(np.sqrt(np.mean(bed ** 2))) or 1.0
    bed *= narr_rms * (10 ** (-15 / 20)) / rms            # тасма ≈ баяндамадан −15 дБ (дукталгандан мурун)
    sx.write_wav(path, np.clip(bed, -1, 1))
    return {"bed_rms_db": round(20 * np.log10(narr_rms * 10 ** (-15 / 20)), 1), "events": {k: (len(v) if isinstance(v, list) else 1) for k, v in plan.items()}}


# ------------------------------------------------------------------ ffprobe / QA
def probe(path: Path) -> dict:
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), {})
    return {"duration": float(j["format"]["duration"]), "vdur": float(v.get("duration", 0) or 0), "adur": float(a.get("duration", 0) or 0),
            "width": v.get("width"), "height": v.get("height"), "fps": v.get("r_frame_rate"), "dar": v.get("display_aspect_ratio"),
            "vcodec": v.get("codec_name"), "acodec": a.get("codec_name"), "nframes": v.get("nb_frames"), "size_mb": round(int(j["format"]["size"]) / 1e6, 1)}


def loudness(path: Path) -> dict:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r, re.S)
    return json.loads(m.group(0)) if m else {}


def detect(path: Path, flt: str, pat: str) -> list[str]:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vf", flt, "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    return re.findall(pat, r)


def shot_motion(path: Path, bounds: list[float]) -> list[dict]:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "fps=10,scale=96:54,format=gray", "-f", "rawvideo", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.uint8).reshape(-1, 54, 96).astype(float)
    d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
    rows = []
    for i in range(len(bounds) - 1):
        lo, hi = int(bounds[i] * 10) + 3, int(bounds[i + 1] * 10) - 3
        seg = d[lo:max(lo + 1, hi)]
        rows.append({"shot": i + 1, "t0": bounds[i], "t1": bounds[i + 1], "mean_motion": round(float(seg.mean()), 3), "min_motion": round(float(seg.min()), 3)})
    return rows
