"""Remotion анимация сапатын жакшыртуу тести (СЫНАК, 2026-11-28): көп катмардуу тереңдик параллакс + атмосфера.

Сүрөттөр — мурунку кинематографиялык тесттин (run #46166068904) 9 FLUX кадры (Drive'дан; Cloudflare'ге
суроо ЖОК, neuron сарпталбайт). Ар кадр: Depth Anything V2 Small → 3 катмар (фон/орто/жакын, тешиктер inpaint)
→ Remotion `DepthCine`: ар сахнага өз камера жолу (bezier, easing, handheld), катмарлар ар башка жылат
(параллакс), катмарлардын ортосунда атмосфера (жамгыр, туман, чаң, нур, жылт этүү, bokeh).
Чынчылдык: сүрөттөгү адамдар КЫЙМЫЛДАБАЙТ — камера жана аба гана. Бул Image-to-Video эмес.
FFmpeg: музыка (cine_test.make_music, −16 LUFS), видео = үн. QC: cine_test.final_qc + ар сахнанын кыймыл өлчөмү.
Drive: YouTube_Auto_TEST/Projects/_depth_cine_test/<убакыт>/.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import depth_layers as dl
from . import media
from . import remotion_render as rr
from .cine_test import TRANSITIONS, final_qc, make_music, shot_frames

SRC_FOLDER = ("YouTube_Auto_TEST", "Projects", "_cine_test", "20261128_164147")
OUT_FOLDER = ("YouTube_Auto_TEST", "Projects", "_depth_cine_test")
TITLE, SUBTITLE, END = "Перед выходом", "три минуты до первого концерта", "ВЫХОД"
# ар сахнага өз камера жолу жана атмосфера (кайталанбайт; сюжетке жараша)
PLAN = [
    {"beat": "establishing", "path": "crane-down", "atmo": ["rain", "fog"]},
    {"beat": "arrival", "path": "push-depth", "atmo": ["dust", "flicker"]},
    {"beat": "nerves", "path": "drift-handheld", "atmo": ["bokeh", "flicker"]},
    {"beat": "instrument", "path": "truck-parallax", "atmo": ["dust"]},
    {"beat": "breath", "path": "pull-reveal", "atmo": ["haze"]},
    {"beat": "mentor", "path": "arc-right", "atmo": ["bokeh", "dust"]},
    {"beat": "stage", "path": "crane-up", "atmo": ["beam", "haze", "dust"]},
    {"beat": "walk", "path": "arc-left", "atmo": ["beam", "haze"]},
    {"beat": "resolve", "path": "push-depth", "atmo": ["beam", "dust"]},
]


def near_centre(depth_jpg: Path) -> list[float]:
    """Жакын катмардын «салмак борбору» (zoom ошол жерге), борборго жакындатылган."""
    import cv2
    import numpy as np

    d = cv2.imread(str(depth_jpg), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    m = d >= np.quantile(d, 0.8)
    ys, xs = np.nonzero(m)
    if len(xs) < 50:
        return [0.5, 0.5]
    x, y = xs.mean() / d.shape[1], ys.mean() / d.shape[0]
    return [round(min(0.75, max(0.25, 0.5 + (x - 0.5) * 0.7)), 3), round(min(0.75, max(0.25, 0.5 + (y - 0.5) * 0.7)), 3)]


def fetch_sources(drive, dest: Path, log=print) -> list[Path]:
    fid = drive.find_path(*SRC_FOLDER)
    if not fid:
        raise RuntimeError(f"булак папка табылган жок: {'/'.join(SRC_FOLDER)}")
    out = []
    for k in range(1, 10):
        item = drive.find_file(f"shot{k}_1080_1.jpg", fid)
        if not item:
            raise RuntimeError(f"shot{k}_1080_1.jpg жок")
        out.append(drive.download_file(item["id"], dest / f"shot{k}.jpg"))
    log(f"⬇ Drive'дан {len(out)} кадр алынды ({'/'.join(SRC_FOLDER)}) — Cloudflare'ге суроо жок")
    return out


def shot_motion(mp4: Path, frames_per: list[int], tr: int) -> list[dict]:
    """Ар сахнанын кыймыл өлчөмү (кадрлар ортосундагы орточо айырма) — статикалык сахна болбосун."""
    import numpy as np

    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", "scale=96:54,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True, timeout=300)
    a = np.frombuffer(r.stdout, dtype=np.uint8).reshape(-1, 54, 96).astype(float)
    d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
    rows, start = [], 0
    for i, f in enumerate(frames_per):
        lo, hi = start + (tr if i else 0), start + f - tr
        seg = d[lo:max(lo + 1, hi)]
        rows.append({"shot": i + 1, "mean_motion": round(float(seg.mean()), 3), "min_motion": round(float(seg.min()), 3)})
        start += f - tr
    return rows


def run(out: Path, sources: list[Path], log=print, drive=None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    rep: dict = {"ok": False, "errors": [], "cloudflare_requests": 0, "neurons": 0,
                 "honesty": "Сүрөттөр статикалык: адамдар кыймылдабайт; камера, тереңдик катмарлары жана атмосфера гана кыймылдайт. Image-to-Video эмес."}
    model_path = dl.ensure_model(log)
    model = dl.DepthModel(model_path)
    rep["depth_model"] = {"kind": model.kind, "url": dl.MODEL_URL if model_path else None,
                          "sha256": dl.sha256(model_path) if model_path else None}
    log(f"🧭 Тереңдик модели: {model.kind}")
    layers_dir = out / "layers"
    pub = rr.tools_dir() / "public" / "_yta_depth"
    shutil.rmtree(pub, ignore_errors=True)
    pub.mkdir(parents=True)
    n = len(sources)
    frames_per = shot_frames(n)
    shots, rows = [], []
    for i, (src, plan) in enumerate(zip(sources, PLAN)):
        t0 = time.monotonic()
        info = dl.make_layers(src, layers_dir, f"s{i + 1}", model)
        for k in ("bg", "mid", "near"):
            shutil.copy2(layers_dir / info["files"][k], pub / info["files"][k])
        focus = near_centre(layers_dir / info["files"]["depth"])
        shots.append({"bg": f"_yta_depth/{info['files']['bg']}", "mid": f"_yta_depth/{info['files']['mid']}",
                      "near": f"_yta_depth/{info['files']['near']}", "path": plan["path"], "atmo": plan["atmo"],
                      "focus": focus, "seconds": frames_per[i] / 30, "seed": f"depth-{i}"})
        rows.append({"shot": i + 1, "beat": plan["beat"], "path": plan["path"], "atmo": plan["atmo"], "focus": focus,
                     "coverage": info["coverage"], "separation": info.get("separation"), "layered": info.get("layered"), "seconds": round(time.monotonic() - t0, 2)})
        log(f"🧱 Кадр {i + 1} ({plan['beat']}): объект-катмар {info['coverage']['near']:.0%} (ажырым {info.get('separation')}, {'катмарлуу' if info.get('layered') else 'бир катмар — камера гана'}); "
            f"камера {plan['path']}; атмосфера {'+'.join(plan['atmo'])}; {rows[-1]['seconds']} сек")
    rep["shots"] = rows
    music = make_music(out / "music_30s.wav")
    props = {"seed": "depth-cine", "shots": shots, "transitions": TRANSITIONS[:n - 1], "transitionSeconds": 0.5,
             "title": TITLE, "subtitle": SUBTITLE, "endCard": END, "accent": "#d9a441"}
    t0 = time.monotonic()
    try:
        raw = rr.render("DepthCine", props, out / "remotion_raw.mp4", audio=music, log=log, timeout=2400)
        rep["remotion_seconds"] = round(time.monotonic() - t0, 1)
        final = rr.finish(raw, out / "depth_cine_30s.mp4", audio=music)
    except Exception as e:
        rep["errors"].append(f"❌ Remotion/FFmpeg: {str(e)[:500]}")
        return rep
    finally:
        shutil.rmtree(pub, ignore_errors=True)
    qc = final_qc(final, [{"seconds": s["seconds"]} for s in shots], out)
    qc["shot_motion"] = shot_motion(final, frames_per, 15)
    still = [r["shot"] for r in qc["shot_motion"] if r["min_motion"] < 0.05]
    if still:
        qc["problems"].append(f"кыймылы дээрлик жок сахналар: {still}")
        qc["ok"] = False
    rep["qc"] = qc
    rep["remotion_raw"] = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags=encoder,comment", "-of", "json",
         str(out / "remotion_raw.mp4")], capture_output=True, text=True).stdout).get("format")
    # далил: ар сахнанын башы/аягы (параллакс көрүнсүн) + тереңдик карталары
    sel, start = [], 0
    for i, f in enumerate(frames_per):
        sel += [start + (15 if i else 2), start + f - 17]
        start += f - 15
    media.run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-vf",
               "select='" + "+".join(f"eq(n\\,{x})" for x in sel) + "',scale=480:270,tile=6x3", "-frames:v", "1",
               str(out / "start_end_sheet.jpg")], "sheet")
    depth_maps = [str(layers_dir / f"s{i + 1}_depth.jpg") for i in range(n)]
    media.run(["ffmpeg", "-y", "-v", "error", *sum([["-i", p] for p in depth_maps], []), "-filter_complex",
               "".join(f"[{i}]scale=480:270[d{i}];" for i in range(n)) + "".join(f"[d{i}]" for i in range(n))
               + f"xstack=inputs={n}:layout=" + "|".join(f"{(i % 3) * 480}_{(i // 3) * 270}" for i in range(n)),
               "-frames:v", "1", str(out / "depth_maps.jpg")], "depth sheet")
    v = qc["mp4"]
    log(f"🎬 MP4: {v.get('vdur')} / {v.get('adur')} сек, {v.get('frames')} кадр, {v.get('width')}×{v.get('height')} DAR {v.get('dar')}, "
        f"LUFS {qc['loudness']['integrated_lufs']}; кара кадр {len(qc['per_frame']['black_frames'])}; "
        f"сахналардын кыймылы {[r['mean_motion'] for r in qc['shot_motion']]} → {'✅' if qc['ok'] else '❌ ' + '; '.join(qc['problems'])}")
    rep["ok"] = qc["ok"] and not rep["errors"]
    (out / "qc.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1), encoding="utf-8")
    if drive is not None:
        try:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            fid = drive.ensure_path(*OUT_FOLDER, stamp)
            (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
            # телефондо көрүү үчүн <10 МБ нуска (Drive коннекторунун жүктөө чеги); негизги MP4 өзгөрбөйт
            preview = out / "depth_cine_30s_preview.mp4"
            media.run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-c:v", "libx264", "-b:v", "2200k",
                       "-maxrate", "2400k", "-bufsize", "4800k", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
                       str(preview)], "preview")
            files = [final, preview, out / "start_end_sheet.jpg", out / "depth_maps.jpg", out / "report.json", out / "qc.json",
                     out / "remotion_raw.render.log"] + sorted(layers_dir.glob("*"))
            for f in files:
                if f.exists():
                    drive.upload_file(f, fid)
            rep["drive_folder"] = "/".join(OUT_FOLDER + (stamp,))
            log(f"✅ Drive: {rep['drive_folder']} ({len(files)} файл)")
        except Exception as e:
            rep["errors"].append(f"⚠️ Drive'га сакталган жок ({type(e).__name__}) — artifact'та бар")
    return rep


def main() -> int:
    out = Path(os.environ.get("CF_OUT", "depth_out"))
    drive = None
    try:
        from .drive import DriveClient
        drive = DriveClient.from_env()
    except Exception as e:
        print(f"⚠️ Drive ачылган жок ({type(e).__name__})")
    local = os.environ.get("DEPTH_SRC_DIR", "").strip()
    src_dir = out / "src"
    src_dir.mkdir(parents=True, exist_ok=True)
    sources = sorted(Path(local).glob("*.jpg"))[:9] if local else fetch_sources(drive, src_dir)
    rep = run(out, sources, drive=drive)
    (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("qc",)}, ensure_ascii=False, indent=1)[:5000])
    for e in rep["errors"]:
        print(e)
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
