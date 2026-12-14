"""«Remotion» шаблону (post["template"] = "remotion"): сүрөттөрдү жандандыруу, визуалды Remotion (React) жасайт.

Python: сүрөт → тереңдик картасы (Depth Anything V2, *_depth.png) → 3 катмар (bg/mid/near, pipeline.depth_layers.split — окуу үчүн гана
импорт, негизги долбоордун файлдары өзгөрбөйт) → props.json (убакыттар, кеңеш сөздөрү) → `remotion render` (өзүнчө проект:
poultry_ig_agent/remotion, версиялар бекитилген) → үнсүз MP4 → FFmpeg үн+музыка (диктор сүйлөгөндө музыка басаңдайт).
Remotion лицензиясы: жеке адам/≤3 кишилик компания үчүн акысыз (remotion.dev/docs/license).
Браузер: POULTRY_REMOTION_BROWSER (бөгөттөлгөн чөйрө), болбосо Remotion өзү жүктөйт (GitHub Actions).
"""
import glob
import json
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

from . import living, video
from .kinetic import word_times

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(HERE, "remotion")
ACCENTS = ["#ff5a36", "#2463eb", "#16a34a", "#9333ea", "#d97706", "#db2777"]


def find_browser():
    if os.environ.get("POULTRY_REMOTION_BROWSER"):
        return os.environ["POULTRY_REMOTION_BROWSER"]
    return None


FULL_H = 1920   # сүрөт бүтүн экранды толтурат (астында кара тилке жок)


def make_layers(photo, outdir, name):
    """photo → bg.jpg/mid.png/near.png (1080×imgH); кайтарат imgH."""
    from . import depthlib as dl
    rgb, depth = living.load_layers(photo, ph=FULL_H)
    rgb = living.grade(rgb).astype(np.uint8)
    lay = dl.split(rgb, depth, near_q=0.78, mid_q=0.45)
    os.makedirs(outdir, exist_ok=True)
    Image.fromarray(lay["bg"]).save(os.path.join(outdir, f"{name}_bg.jpg"), quality=93)
    Image.fromarray(lay["mid"]).save(os.path.join(outdir, f"{name}_mid.png"))
    Image.fromarray(lay["near"]).save(os.path.join(outdir, f"{name}_near.png"))
    return rgb.shape[0]


def advice_times(P_start, P_end, advice_words, cues):
    cs = [(a, b, t) for a, b, t in cues if b > P_start + 0.05 and a < P_end - 0.05]
    allw = [w for _, _, ws in word_times(cs) for w in ws]
    n = len(advice_words)
    tail = allw[-n:] if len(allw) >= n else allw
    if len(tail) < n:
        a0, b0 = P_start + (P_end - P_start) * 0.4, P_end - 0.2
        tail = [("", a0 + (b0 - a0) * i / n, a0 + (b0 - a0) * (i + 1) / n) for i in range(n)]
    return [[round(w0, 3), round(w1, 3)] for _, w0, w1 in tail]


def build_props(shots, cues, public_dir, fps=30):
    rng = np.random.default_rng(11)
    out, t = [], 0.0
    for i, s in enumerate(shots):
        dur = float(s["duration"])
        imgH = make_layers(s["file"], public_dir, f"s{i:02d}")
        words = living._tokens(s["advice"]) if s.get("advice") else []
        bulb = s.get("bulb")
        out.append({
            "bg": f"s{i:02d}_bg.jpg", "mid": f"s{i:02d}_mid.png", "near": f"s{i:02d}_near.png", "imgH": int(imgH),
            "start": round(t, 3), "dur": round(dur, 3), "title": s.get("onscreen", ""), "num": s.get("num"),
            "advice": words, "wt": advice_times(t, t + dur, words, cues) if words else [],
            "seed": i, "dir": 1 if i % 2 == 0 else -1, "tilt": "down" if i % 2 == 0 else "up",
            "bulb": bulb, "accent": ACCENTS[i % len(ACCENTS)],
            "particles": [[round(float(rng.random()), 3), round(float(rng.random()), 3), round(float(rng.random()), 3),
                           round(1.5 + 3 * float(rng.random()), 2), round(0.6 + 1.4 * float(rng.random()), 2)] for _ in range(34)],
        })
        t += dur
    return {"total": round(t, 3), "fps": fps, "shots": out}


def render(shots, cues, voice, music, out, work):
    os.makedirs(work, exist_ok=True)
    public = os.path.join(work, "public")
    shutil.rmtree(public, ignore_errors=True)
    props = build_props(shots, cues, public)
    pfile = os.path.join(work, "props.json")
    json.dump(props, open(pfile, "w", encoding="utf-8"), ensure_ascii=False)
    silent = os.path.join(work, "remotion_silent.mp4")
    bin_ = os.path.join(PROJECT, "node_modules", ".bin", "remotion")
    if not os.path.exists(bin_):
        raise video.VideoError("Remotion орнотулган эмес: cd poultry_ig_agent/remotion && npm ci")
    cmd = [bin_, "render", "src/index.ts", "LivingReel", os.path.abspath(silent), f"--props={os.path.abspath(pfile)}",
           f"--public-dir={os.path.abspath(public)}", "--log=info", "--concurrency=" + os.environ.get("POULTRY_REMOTION_CONCURRENCY", "4")]
    br = find_browser()
    if br:
        cmd.append(f"--browser-executable={br}")
    r = subprocess.run(cmd, cwd=PROJECT, capture_output=True, text=True, env={**os.environ, "REMOTION_DISABLE_TELEMETRY": "1"})
    open(os.path.join(work, "remotion.log"), "w", encoding="utf-8").write((r.stdout or "") + (r.stderr or ""))
    if r.returncode != 0 or not os.path.exists(silent):
        tail = "\n".join(((r.stderr or "") + (r.stdout or "")).strip().splitlines()[-15:])
        raise video.VideoError(f"Remotion рендер катасы (код {r.returncode}):\n{tail}")
    total = props["total"]
    ac = ["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", voice]
    if music:
        ac += ["-stream_loop", "-1", "-i", music]
        fc = ("[1:a]aresample=44100,asplit=2[v][vs];[2:a]aresample=44100,volume=0.30[m0];"
              "[m0][vs]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=500[m];"
              "[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5[a]")
    else:
        fc = "[1:a]aresample=44100,loudnorm=I=-16:TP=-1.5[a]"
    ac += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "copy", "-c:a", "aac",
           "-b:a", "160k", "-movflags", "+faststart", out]
    subprocess.run(ac, check=True)
    return out
