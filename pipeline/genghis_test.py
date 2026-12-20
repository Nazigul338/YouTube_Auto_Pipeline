"""Genghis Khan 60 сек КИНЕМАТОГРАФИЯЛЫК ТЕСТ МОНТАЖ (СЫНАК, 2026-12-20). Түп видео ӨЗГӨРТҮЛБӨЙТ, калган бөлүгү рендерленбейт.

Агым: Drive'дан түп видео (окуу гана) → Whisper (баяндама, сөз убакыттары) → 60 сек үзгүлтүксүз бөлүк (сөздү кеспейт) →
убакыт сызыгы (ар кадр баяндамадагы сөзгө байланган) → 15 кадр: FLUX сүрөттөрү (2.5D тереңдик параллакс + атмосфера),
процедуралык АНИМАЦИЯЛАНГАН атчан аскер (Remotion SVG), чыныгы жээк сызыктуу тарыхый карталар (Remotion) →
FFmpeg xfade өтүүлөр + grade + субтитр → үн: түп баяндама (өзгөрүүсүз) + синтез музыка/эффекттер (дуккинг) → 1920×1080 MP4 + QA.
Чынчылдык: FLUX сүрөттөрүндөгү адамдар кыймылдабайт (камера, тереңдик катмарлары, атмосфера гана); чыныгы кыймылдуу
сахналар — атчан аскер жана карталар (вектор анимация). Чек аралар тахминдик.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np

from . import ai_images as ai
from . import asr
from . import cf_budget as cb
from . import cf_images as ci
from . import depth_layers as dl
from . import genghis_edit as ed
from . import genghis_geo as geo
from . import media
from . import remotion_render as rr
from .cf_remotion_test import quality
from .cloudflare_ai import CloudflareAI, CloudflareError, QuotaError
from .depth_cine_test import near_centre

OUT = Path(os.environ.get("GH_OUT", "gh_out"))
FIND_AROUND = float(os.environ.get("GH_APPROX_START", "579.2"))
DRIVE_FOLDER_ID = os.environ.get("DRIVE_OUT_FOLDER_ID", "1R4Vh21EB-rzBSSKBpvKE5dqASMHSMruL")
MAX_SECONDS_PER_SHOT = 5.2

LOOK = ("cinematic historical epic film still, 13th century, photorealistic, dramatic lighting, anamorphic lens, shallow depth of field, "
        "subtle film grain, rich cinematic color grade, no text, no letters, no logo, no watermark")
FLUX = {
    "khan": ("extreme close-up of an elderly Mongol conqueror with a long thin grey beard and a weathered tanned face, wearing a fur-trimmed felt hat and "
             "a dark silk deel, stern intense eyes, face fully in frame, embers and smoke drifting in a dark background, warm fire rim light", "push-depth", ["flicker", "dust"]),
    "wall": ("aerial view of the Great Wall of China winding over rugged misty mountains at dawn, stone watchtowers, golden light, wide establishing shot, no people",
             "crane-up", ["haze", "fog"]),
    "envoys": ("envoys in 13th century Central Asian robes and turbans bowing before a seated Khwarazmian shah in an ornate palace hall with blue ceramic tile "
               "mosaics and horseshoe arches, torch light, medium wide shot seen from behind the envoys", "arc-right", ["dust", "beam"]),
    "caravan": ("a 13th century trade caravan of camels and merchants halted on a dusty plain at dusk, surrounded by armed horsemen in lamellar armor, "
                "dust and torches, wide shot, tense mood, no faces visible", "truck-parallax", ["dust", "haze"]),
    "archer": ("a Mongol horse archer in lamellar armor and a conical iron helmet drawing a composite bow on horseback, steppe wind, flying dust, golden backlight, "
               "face partly in shadow under the helmet, close-up", "drift-handheld", ["dust", "haze"]),
    "steppe": ("aerial view of a vast arid Central Asian steppe with a very long column of thousands of tiny Mongol horsemen riding across it, a dust trail behind them, "
               "distant snow mountains, harsh sunlight, epic wide shot", "crane-down", ["dust", "haze"]),
    "pass": ("a long line of Mongol horsemen with flaming torches riding single file down a narrow rocky mountain trail at night, full moon, mist between the cliffs, "
             "riders clearly visible in the lower half of the frame, sharp focus, cinematic wide shot", "pull-reveal", ["fog", "flicker"]),
    "samarkand": ("a besieged medieval Central Asian walled city, 13th century Samarkand, mud-brick ramparts with turquoise domes behind, siege catapults, smoke and fire, "
                  "a Mongol army camp in the foreground, dramatic sky", "arc-left", ["fog", "flicker", "dust"]),
    "bukhara": ("a medieval Central Asian citadel city burning at dusk, a tall fired-brick minaret rising over the walls, columns of smoke, glowing embers, Mongol cavalry "
                "silhouettes at the gates, epic wide shot", "push-depth", ["flicker", "dust", "fog"]),
    "silk": ("a long camel caravan crossing golden sand dunes at sunset on the ancient Silk Road, camels and merchants in the distance, long shadows, haze, wide cinematic shot",
             "pull-reveal", ["haze", "dust", "beam"]),
}
# (id, түрү, баяндамадагы сөз, өтүү (кирүү), өтүү сек)
SHOTS = [
    ("khan", "flux", None, "-", 0.0),
    ("wall", "flux", ("great",), "dissolve", 0.5),
    ("envoys", "flux", ("envoys",), "smoothleft", 0.45),
    ("caravan", "flux", ("seized",), "wipeleft", 0.4),
    ("mapA", "map", ("declared",), "circleopen", 0.5),
    ("archer", "flux", ("mustered",), "fadewhite", 0.35),
    ("cav1", "cav", ("each",), "slideleft", 0.3),
    ("steppe", "flux", ("turned",), "dissolve", 0.5),
    ("cav2", "cav", ("blur",), "zoomin", 0.5),
    ("pass", "flux", ("mountain",), "fadeblack", 0.5),
    ("samarkand", "flux", ("samarkand",), "wiperight", 0.4),
    ("bukhara", "flux", ("bukhara",), "smoothright", 0.45),
    ("mapB", "map", ("swift",), "radial", 0.6),
    ("silk", "flux", ("proving",), "dissolve", 0.5),
    ("cav3", "cav", ("topple",), "fadeblack", 0.5),
]
CAV = {"cav1": ("sunset", "right"), "cav2": ("dawn", "left"), "cav3": ("sunset", "left")}


ALT_PATH = {"push-depth": "arc-left", "pull-reveal": "arc-right", "crane-up": "truck-parallax", "crane-down": "push-depth", "arc-right": "pull-reveal",
            "arc-left": "crane-up", "truck-parallax": "crane-down", "drift-handheld": "pull-reveal"}


def expand_segments(bounds: list[float]) -> list[dict]:
    """5.8 сек'тен узун FLUX/атчан кадр — ЭКИ БУРЧТУ (башка камера, айнытылган фокус) бөлүнөт; карталар бөлүнбөйт."""
    segs = []
    for i, (sid, kind, _ph, trn, trs) in enumerate(SHOTS):
        a, b = bounds[i], bounds[i + 1]
        k = 1 if kind == "map" else max(1, int(np.ceil((b - a) / 4.6)))
        if (b - a) / k < ed.MIN_SHOT:
            k = max(1, int((b - a) // ed.MIN_SHOT))
        for j in range(k):
            t0 = round(round((a + (b - a) * j / k) * ed.FPS) / ed.FPS, 4)
            segs.append({"id": sid, "kind": kind, "v": j, "t0": t0, "tr_name": trn if j == 0 else "fade", "tr_sec": trs if j == 0 else 0.25})
    for n, sg in enumerate(segs):
        sg["t1"] = segs[n + 1]["t0"] if n + 1 < len(segs) else ed.DUR
    return segs


def log(*a) -> None:
    print(*a, flush=True)


def sh(*cmd: str, timeout: int = 1800) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} ката ({r.returncode}): {(r.stderr or '')[-1200:]}")
    return r.stdout


# ------------------------------------------------------------------ 1. булак + баяндама
def prepare_source(drive, rep: dict) -> tuple[Path, float, list, Path]:
    src = OUT / "src.mp4"
    if not src.exists():
        drive.download_file(os.environ["SRC_FILE_ID"], src)
    rep["source"] = {"mb": round(src.stat().st_size / 1e6, 1), **{k: v for k, v in ed.probe(src).items() if k in ("duration", "width", "height", "fps", "vcodec", "acodec")}}
    lo = max(0.0, FIND_AROUND - 20)
    wav = OUT / "asr_part.wav"
    sh("ffmpeg", "-y", "-v", "error", "-ss", f"{lo}", "-t", "100", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", str(wav))
    words = [(w, s + lo, e + lo) for w, s, e in asr.transcribe(wav, model="small", language="en")]
    start = ed.pick_window(words, FIND_AROUND)
    narr = OUT / "narration_original.wav"
    sh("ffmpeg", "-y", "-v", "error", "-ss", f"{start}", "-t", f"{ed.DUR}", "-i", str(src), "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(narr))
    rel = [(w, round(s - start, 3), round(e - start, 3)) for w, s, e in words if s >= start - 0.01 and e <= start + ed.DUR + 0.2]
    rep["window"] = {"source_start": start, "source_end": round(start + ed.DUR, 3), "text": " ".join(w for w, _, _ in rel)}
    log(f"✂️ Түп видеодон {start:.2f}–{start + ed.DUR:.2f} сек (үзгүлтүксүз 60 сек): {rep['window']['text'][:160]}…")
    return src, start, rel, narr


# ------------------------------------------------------------------ 2. FLUX сүрөттөр
def gen_flux(rep: dict) -> dict[str, Path]:
    fdir = OUT / "flux"
    fdir.mkdir(parents=True, exist_ok=True)
    ver = {"pass": "v2"}                      # промпт алмашкан кадр — эски кэш колдонулбайт
    frames = {k: fdir / (f"{k}_{ver[k]}_1080.jpg" if k in ver else f"{k}_1080.jpg") for k in FLUX}
    todo = [k for k in FLUX if not frames[k].exists()]
    rep["flux"] = {"cached": [k for k in FLUX if k not in todo], "generated": [], "problems": {}}
    if not todo:
        log("🖼 FLUX кадрлары кэштен алынды (Cloudflare'ге суроо жок)")
        return frames
    cf = CloudflareAI.from_env(max_images=2 * len(todo), timeout=180.0)
    if cf is None:
        raise RuntimeError("CLOUDFLARE_API_TOKEN же CLOUDFLARE_ACCOUNT_ID жок")
    ledger = cb.LedgerStore(None, local=fdir / cb.LEDGER_NAME)
    budget = cb.Budget(ledger.load())
    est = cb.estimate_neurons(1024, 1024, ai.CF_STEPS)
    hard = cb.DAILY_LIMIT * (1 - cb.SAFETY_RESERVE)
    cap = int((hard - budget.used()) // est)
    rep["flux"]["budget_capacity_images"] = cap
    log(f"☁️ FLUX: {len(todo)} сүрөт керек, бюджетте ~{cap} сүрөткө орун")
    if cap < len(todo):
        raise RuntimeError(f"Cloudflare күнүмдүк чек: {cap} сүрөткө гана орун, керек {len(todo)}")
    spec = ci.input_spec(ci.model_schema(cf, ai.CF_MODEL))
    for k in todo:
        for attempt in (1, 2):
            prompt = f"{FLUX[k][0]}, {LOOK}" + (", simpler composition, subject clearly separated from background" if attempt == 2 else "")
            try:
                img, _ = ci.generate(cf, ai.CF_MODEL, prompt, steps=ai.CF_STEPS, spec=spec, budget=budget, est=est)
            except (cb.BudgetExceeded, QuotaError) as e:
                raise RuntimeError(f"Cloudflare лимити: {e}")
            except CloudflareError as e:
                log(f"❌ {k} аракет {attempt}: {str(e)[:160]}")
                continue
            raw = fdir / f"{k}_raw_{attempt}.jpg"
            raw.write_bytes(img)
            ai.to_frame(raw, frames[k])
            q = quality(frames[k])
            log(f"🖼 {k}.{attempt}: жарык {q['brightness']}, ачыктык {q['sharpness']} {'✅' if not q['problems'] else '⚠️ ' + '; '.join(q['problems'])}")
            if q["sharpness"] < 60 and not q["problems"]:
                q["problems"] = [f"ачыктык өтө төмөн ({q['sharpness']}) — кайра"]
            if not q["problems"]:
                break
            rep["flux"]["problems"][k] = q["problems"]
        rep["flux"]["generated"].append(k)
    try:
        ledger.save(budget.to_json())
    except Exception as e:                         # noqa: BLE001
        log(f"⚠️ журнал сакталган жок ({type(e).__name__})")
    rep["flux"]["neurons_estimate"] = round(len(rep["flux"]["generated"]) * est, 1)
    return frames


# ------------------------------------------------------------------ 3. кадр клиптери
def render_clips(plan: list[dict], segs: list[dict], frames: dict[str, Path], rep: dict) -> list[Path]:
    clips_dir = OUT / "clips"
    clips_dir.mkdir(exist_ok=True)
    model_path = dl.ensure_model(log)
    model = dl.DepthModel(model_path)
    rep["depth_model"] = model.kind
    pub = rr.tools_dir() / "public" / "_yta_depth"
    shutil.rmtree(pub, ignore_errors=True)
    pub.mkdir(parents=True)
    layers_dir = OUT / "layers"
    maps_cache = OUT / "ne"
    out, rows, layered = [], [], {}
    try:
        for p in plan:
            sid, kind, v = segs[p["i"]]["id"], segs[p["i"]]["kind"], segs[p["i"]]["v"]
            mp4 = clips_dir / f"{p['i'] + 1:02d}_{sid}.mp4"
            sec = round(p["seconds"], 4)
            t0 = time.monotonic()
            if kind == "flux":
                prompt, path, atmo = FLUX[sid]
                if v % 2:
                    path = ALT_PATH[path]
                    atmo = atmo[::-1]
                if sid not in layered:
                    layered[sid] = dl.make_layers(frames[sid], layers_dir, sid, model)
                    for k in ("bg", "mid", "near"):
                        shutil.copy2(layers_dir / layered[sid]["files"][k], pub / layered[sid]["files"][k])
                info = layered[sid]
                shot = {"bg": f"_yta_depth/{info['files']['bg']}", "mid": f"_yta_depth/{info['files']['mid']}", "near": f"_yta_depth/{info['files']['near']}",
                        "path": path, "atmo": atmo, "focus": ([1 - f if n == 0 else f for n, f in enumerate(near_centre(layers_dir / info["files"]["depth"]))] if v % 2
                                  else near_centre(layers_dir / info["files"]["depth"])), "seconds": sec, "seed": f"gh-{sid}-{v}"}
                rr.render("DepthShot", {"shot": shot}, mp4, log=log, timeout=900)
                rows.append({"shot": p["i"] + 1, "id": sid, "variant": v, "kind": "2.5D parallax", "camera": path, "atmosphere": atmo, "layers": info.get("layered"), "coverage": info.get("coverage")})
            elif kind == "cav":
                variant, heading = CAV[sid]
                if v % 2:
                    heading = "left" if heading == "right" else "right"
                rr.render("CavalryShot", {"variant": variant, "seconds": sec, "seed": f"gh-{sid}-{v}", "heading": heading}, mp4, log=log, timeout=900)
                rows.append({"shot": p["i"] + 1, "id": sid, "kind": "animated cavalry (vector)", "variant": variant, "heading": heading})
            else:
                props = geo.build_map_props("A" if sid == "mapA" else "B", sec, maps_cache, f"gh-{sid}")
                rr.render("WarMap", props, mp4, log=log, timeout=900)
                rows.append({"shot": p["i"] + 1, "id": sid, "kind": "animated historical map"})
            rows[-1]["seconds"] = sec
            rows[-1]["render_s"] = round(time.monotonic() - t0, 1)
            log(f"🎞 кадр {p['i'] + 1}/{len(plan)} {sid} ({kind}) {sec:.2f} сек — {rows[-1]['render_s']} сек")
            out.append(mp4)
    finally:
        shutil.rmtree(pub, ignore_errors=True)
        rep["shots"] = rows
    return out


# ------------------------------------------------------------------ 4. жыйноо
def assemble(clips: list[Path], plan: list[dict], segs: list[dict], rel: list, narr: Path, rep: dict) -> Path:
    names = [g['tr_name'] for g in segs]
    pre = ";".join(f"[{i}:v]fps=30,scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p[n{i}]" for i in range(len(clips)))
    xf, last = ed.xfade_graph(plan, names)
    ass = OUT / "subs.ass"
    nsub = ed.ass_from_words(rel, ass)
    grade = (f"{last}eq=contrast=1.07:saturation=0.93:gamma=0.98,colorbalance=rs=-0.03:bs=0.04:rm=0.01:bm=-0.01:rh=0.05:bh=-0.04,"
             "curves=m='0/0.01 0.5/0.5 1/0.985',vignette=angle=PI/6,noise=alls=5:allf=t,"
             f"subtitles={ass.name}:fontsdir=/usr/share/fonts[vout]")
    fg = OUT / "graph.txt"
    fg.write_text(pre + ";" + xf + ";" + grade, encoding="utf-8")
    video = OUT / "video_only.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", *sum([["-i", str(c.resolve())] for c in clips], []), "-filter_complex_script", str(fg.name), "-map", "[vout]",
           "-t", f"{ed.DUR}", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "18M", "-bufsize", "36M", "-pix_fmt", "yuv420p", "-r", "30", "-an", str(video.name)]
    r = subprocess.run(cmd, cwd=OUT, capture_output=True, text=True, timeout=3600)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg жыйноо катасы: {r.stderr[-1500:]}")
    rep["subtitles"] = nsub
    # үн: түп баяндама + синтез тасма (дуккинг)
    with wave.open(str(narr), "rb") as w:
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float) / 32768
    nrms = float(np.sqrt(np.mean(pcm ** 2)))
    t0 = {}
    t1 = {}
    for g in segs:
        t0.setdefault(g["id"], g["t0"])
        t1[g["id"]] = g["t1"]
    bedplan = {"cav": [(t0[k], t1[k]) for k in ("cav1", "cav2", "cav3")], "siege": (t0["samarkand"], t1["bukhara"]),
               "booms": [t0["mapA"], t0["bukhara"]],
               "whooshes": [(g["t0"], 1 if n % 2 else -1) for n, g in enumerate(segs) if n and g["tr_name"] != "fade"],
               "drums": [(t0["archer"], t1["archer"], 0.78), (t0["cav2"], t1["pass"], 0.65), (t0["samarkand"], t1["bukhara"], 1.04), (t0["cav3"], ed.DUR, 0.52)]}
    bed = OUT / "bed.wav"
    rep["bed"] = ed.make_bed(bed, ed.DUR, bedplan, nrms)
    mix = OUT / "mix.wav"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(narr), "-i", str(bed), "-filter_complex",
       "[0:a]asplit=2[nar][sc];[1:a][sc]sidechaincompress=threshold=0.02:ratio=5:attack=20:release=450:makeup=1[duck];"
       f"[nar][duck]amix=inputs=2:normalize=0:duration=longest,atrim=0:{ed.DUR},alimiter=limit=0.97[m]", "-map", "[m]", "-ar", "48000", "-c:a", "pcm_s16le", str(mix))
    ld = ed.loudness(mix)
    gain = max(-6.0, min(14.0, -16.0 - float(ld.get("input_i", -16))))
    rep["master"] = {"before_lufs": ld.get("input_i"), "static_gain_db": round(gain, 2),
                     "note": "бир эле туруктуу күчөтүү (компрессиясыз) — баяндаманын формасы өзгөрбөйт; пик ≤ −1 дБ чектегич"}
    mix2 = OUT / "mix_master.wav"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(mix), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89:attack=5:release=60", "-ar", "48000", "-c:a", "pcm_s16le", str(mix2))
    mix = mix2
    final = OUT / "Genghis_60s_TEST_cinematic.mp4"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
       "-t", f"{ed.DUR}", "-movflags", "+faststart", str(final))
    return final


# ------------------------------------------------------------------ 5. QA + далилдер
def qa(final: Path, bounds: list[float], narr: Path, rep: dict) -> None:
    pr = ed.probe(final)
    ld = ed.loudness(final)
    freeze = ed.detect(final, "freezedetect=n=-55dB:d=1.0", r"freeze_start: ([\d.]+)")
    black = ed.detect(final, "blackdetect=d=0.2:pix_th=0.06", r"black_start:([\d.]+)")
    mot = ed.shot_motion(final, bounds)
    still = [m["shot"] for m in mot if m["min_motion"] < 0.04]
    long_shots = [round(bounds[i + 1] - bounds[i], 2) for i in range(len(bounds) - 1) if bounds[i + 1] - bounds[i] > MAX_SECONDS_PER_SHOT]
    # баяндама өзгөрбөйт: түп wav менен финал үн — ЭҢ ТАР диапазон (300–3400 Гц) корреляциясы
    a = OUT / "final_a.wav"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(final), "-vn", "-ac", "1", "-ar", "16000", "-af", "highpass=f=300,lowpass=f=3400", str(a))
    b = OUT / "narr16.wav"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(narr), "-ac", "1", "-ar", "16000", "-af", "highpass=f=300,lowpass=f=3400", str(b))

    def rd(p: Path) -> np.ndarray:
        with wave.open(str(p), "rb") as w:
            return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float)
    x, y = rd(a), rd(b)
    n = min(len(x), len(y))
    x, y = x[:n] - x[:n].mean(), y[:n] - y[:n].mean()
    m = 1 << int(np.ceil(np.log2(2 * n)))
    cc = np.fft.irfft(np.fft.rfft(x, m) * np.conj(np.fft.rfft(y, m)), m)
    lag_max = int(0.25 * 16000)
    win = np.concatenate([cc[:lag_max + 1], cc[-lag_max:]])
    corr = float(np.max(win) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9))
    problems = []
    if abs(pr["duration"] - ed.DUR) > 0.06:
        problems.append(f"узундугу {pr['duration']:.3f} ≠ 60")
    if (pr["width"], pr["height"]) != (1920, 1080):
        problems.append(f"өлчөм {pr['width']}×{pr['height']}")
    if freeze:
        problems.append(f"тоңгон жерлер: {freeze[:4]}")
    if still:
        problems.append(f"кыймылсыз кадрлар: {still}")
    if long_shots:
        problems.append(f"5.8 сек'тен узун кадрлар: {long_shots}")
    if corr < 0.6:
        problems.append(f"баяндама корреляциясы төмөн {corr:.3f}")
    rep["qa"] = {"mp4": pr, "loudness": {k: ld.get(k) for k in ("input_i", "input_tp", "input_lra")}, "freeze_starts": freeze, "black_starts": black,
                 "shot_motion": mot, "narration_correlation": round(corr, 4), "bounds": bounds, "problems": problems, "ok": not problems}
    log(f"🔎 QA: {pr['duration']:.3f} сек, {pr['width']}×{pr['height']}, LUFS {ld.get('input_i')}, TP {ld.get('input_tp')}, баяндама корреляциясы {corr:.3f}; "
        f"{'✅' if not problems else '⚠️ ' + '; '.join(problems)}")
    rd_dir = Path("test_reports/genghis")
    (rd_dir / "frames").mkdir(parents=True, exist_ok=True)
    sh("ffmpeg", "-y", "-v", "error", "-i", str(final), "-vf", "fps=1,scale=384:-1,tile=10x6", "-frames:v", "1", "-q:v", "4", str(rd_dir / "sheet_1fps.jpg"))
    for i in range(len(bounds) - 1):
        t = (bounds[i] + bounds[i + 1]) / 2
        sh("ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(final), "-frames:v", "1", "-vf", "scale=960:-1", "-q:v", "4", str(rd_dir / "frames" / f"s{i + 1:02d}.jpg"))


def upload(drive, final: Path, rep: dict) -> None:
    sheet = Path("test_reports/genghis/sheet_1fps.jpg")
    ids = {}
    for f in (final, sheet):
        if f.exists():
            ids[f.name] = drive.upload_file(f, DRIVE_FOLDER_ID)
    rep["drive"] = {"folder": DRIVE_FOLDER_ID, "files": ids}
    log(f"✅ Drive'га жүктөлдү: {list(ids)}")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    Path("test_reports/genghis").mkdir(parents=True, exist_ok=True)
    rep: dict = {"ok": False, "errors": [], "honesty": "FLUX кадрларындагы адамдар кыймылдабайт (камера/тереңдик/атмосфера гана); атчан аскер жана карталар — вектор анимация; чек аралар тахминдик."}
    rpath = Path("test_reports/genghis/report.json")
    try:
        from .drive import DriveClient
        drive = DriveClient.from_env()
        if drive is None:
            raise RuntimeError("Drive ачкычтары жок")
        src, start, rel, narr = prepare_source(drive, rep)
        anchors = [s[2] for s in SHOTS]
        bounds, notes = ed.timeline(rel, anchors)
        rep["timeline"] = {"bounds": bounds, "notes": notes, "shot_seconds": [round(bounds[i + 1] - bounds[i], 2) for i in range(len(SHOTS))]}
        log("🧭 Убакыт сызыгы:", rep["timeline"]["shot_seconds"], notes)
        segs = expand_segments(bounds)
        sb = [g["t0"] for g in segs] + [ed.DUR]
        rep["timeline"]["segments"] = [{"id": g["id"], "v": g["v"], "t0": g["t0"], "t1": g["t1"], "transition_in": g["tr_name"]} for g in segs]
        plan = ed.frames_plan(sb, [g["tr_sec"] for g in segs])
        frames = gen_flux(rep)
        clips = render_clips(plan, segs, frames, rep)
        final = assemble(clips, plan, segs, rel, narr, rep)
        qa(final, sb, narr, rep)
        upload(drive, final, rep)
        rep["ok"] = rep["qa"]["ok"]
    except Exception as e:                                  # noqa: BLE001
        rep["errors"].append(f"{type(e).__name__}: {str(e)[:1500]}")
        log("❌", rep["errors"][-1])
    rpath.write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    log(json.dumps({k: v for k, v in rep.items() if k not in ("qa",)}, ensure_ascii=False, default=str)[:3000])
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
