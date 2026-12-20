"""Genghis Khan ТОЛУК документалдык кинематографиялык монтаж (2026-12-20; 60 сек тест колдонуучу тарабынан бекитилди).

Түп видео Drive'дан ОКУЛАТ (өзгөртүлбөйт). Баяндама — түп аудио (өзгөрүүсүз, бир эле туруктуу күчөтүү). Бүт баяндама Whisper менен
сөз убакыттарына бөлүнөт → 3–5 сек кадрларга; ар кадр баяндамадагы мазмунга карай:
  • тарыхый карта (Remotion, чыныгы жээк сызыктары; Жинь жортуулу, Хорезм, Жибек жолу, империя чеги — чек аралар тахминдик),
  • атчан аскер (Remotion вектор анимация),
  • ачкыч сүйлөмдөр үчүн FLUX сүрөтү + 2.5D параллакс (Cloudflare күнүмдүк бюджет чегинде, калганы стокко өтөт),
  • калган кадрлар — Pixabay'дын чыныгы кыймылдуу стоку (лицензиясы журналга жазылат).
12 кадрдан chunk'тарга бөлүнүп жыйналат (xfade өтүүлөр, grade, субтитр), акырында үн (түп баяндама + синтез тасма, дуккинг) кошулат.
Чынчылдык: FLUX сүрөттөрүндөгү адамдар кыймылдабайт; стокто азыркы аттар/жерлер — «доордун атмосферасы»; чек аралар тахминдик.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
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
from . import remotion_render as rr
from .cf_remotion_test import quality
from .cloudflare_ai import CloudflareAI, CloudflareError, QuotaError
from .depth_cine_test import near_centre

OUT = Path(os.environ.get("GH_OUT", "gh_full"))
REP = Path("test_reports/genghis_full")
DRIVE_FOLDER_ID = os.environ.get("DRIVE_OUT_FOLDER_ID", "1R4Vh21EB-rzBSSKBpvKE5dqASMHSMruL")
FLUX_MAX = int(os.environ.get("FLUX_MAX", "24"))
CHUNK = 12
FPS = ed.FPS

LOOK = ("cinematic historical epic film still, 13th century Mongol Empire, photorealistic, dramatic lighting, anamorphic lens, shallow depth of field, "
        "subtle film grain, rich cinematic color grade, no text, no letters, no logo, no watermark")
MAP_RULES = [("C", ("great wall", " jin ", "zhongdu", "beijing", "chinese", "china", "dragon gates")),
             ("A", ("khwarazm", "otrar", "central asia", "holy war", "envoys")),
             ("B", ("samarkand", "bukhara", "silk road", "trade hubs", "caravan")),
             ("D", ("largest contiguous", "land empire", "eurasia", "geopolitical", "supreme ruler of the world", "yam", "relay stations"))]
CAV_WORDS = ("horsemen", "cavalry", "riders", "rider", "mounted", "horde", "charge", "archers", "warriors", "raiders", "galloped", "thundering", "hooves", "army")
FIRE_WORDS = ("burn", "fire", "siege", "ash", "rubble", "destroyed", "flames", "sack", "crumbled", "reduced")
STOCK_Q = [(("steppe", "plains", "grass", "nomad", "pastoral"), "steppe grassland wind"), (("horse", "horses", "mare"), "horses galloping field"),
           (("fire", "burn", "flames", "ash", "smoke"), "fire flames night"),
           (("desert", "arid", "sand", "dunes"), "desert dunes wind"), (("wall", "fortress", "fortified", "stone", "city", "cities", "citadel"), "ancient stone fortress"),
           (("sky", "heaven", "eternal", "clouds"), "clouds sky timelapse"), (("night", "darkness", "moon"), "night sky stars"), (("eagle", "bird", "falcon"), "eagle flying"),
           (("sword", "blade", "weapon", "siege", "catapults"), "sword medieval"), (("tent", "camp", "yurt", "clan", "tribe"), "yurt tent mongolia"),
           (("rain", "storm", "thunder"), "storm clouds lightning"), (("forest", "taiga"), "forest fog")]
STOCK_FALLBACK = ["mongolia landscape", "wild horses herd", "dramatic clouds", "steppe grassland wind", "dry grass wind", "campfire embers", "desert dunes wind",
                  "storm clouds lightning", "yurt tent mongolia", "ancient stone fortress", "eagle flying", "night sky stars"]
TRANS = ["dissolve", "smoothleft", "wipeleft", "fadeblack", "slideleft", "circleopen", "smoothright", "wiperight", "zoomin", "radial", "fadewhite", "dissolve"]
ALT_PATH = {"push-depth": "arc-left", "pull-reveal": "arc-right", "crane-up": "truck-parallax", "crane-down": "push-depth", "arc-right": "pull-reveal",
            "arc-left": "crane-up", "truck-parallax": "crane-down", "drift-handheld": "pull-reveal"}
PATHS = ["push-depth", "pull-reveal", "crane-up", "crane-down", "arc-right", "arc-left", "truck-parallax", "drift-handheld"]
ATMOS = [["dust", "haze"], ["fog", "flicker"], ["dust", "beam"], ["haze", "fog"], ["flicker", "dust"], ["haze", "dust", "beam"]]


def log(*a) -> None:
    print(*a, flush=True)


def sh(*cmd: str, timeout: int = 3600) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} ката ({r.returncode}): {(r.stderr or '')[-1200:]}")
    return r.stdout


# ------------------------------------------------------------------ 1. булак жана баяндама
def prepare(drive, rep: dict) -> tuple[Path, list, float]:
    src = OUT / "src.mp4"
    if not src.exists():
        drive.download_file(os.environ["SRC_FILE_ID"], src)
    pr = ed.probe(src)
    total = round(pr["duration"] * FPS) / FPS
    rep["source"] = {k: pr[k] for k in ("duration", "width", "height", "fps", "vcodec", "acodec")} | {"mb": round(src.stat().st_size / 1e6, 1)}
    narr = OUT / "narration_original.wav"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(narr))
    wav = OUT / "asr16.wav"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(narr), "-ac", "1", "-ar", "16000", str(wav))
    words = [(w, round(s, 3), round(e, 3)) for w, s, e in asr.transcribe(wav, model="small", language="en")]
    words = fix_tokens(words)
    (OUT / "words.json").write_text(json.dumps(words))
    rep["words"] = len(words)
    log(f"🎙 Баяндама: {len(words)} сөз, {total:.1f} сек")
    return narr, words, total


SHORT_OK = set("a an as at be by do he if in is it me my no of on or so to up us we i oh ok".split())


def fix_tokens(words: list) -> list:
    """Whisper белгисиз атты («ayichi») 2–3 кыска сөзгө бөлсө, кайра бириктирет."""
    out: list = []
    for w, s, e in words:
        short = len(w) <= 3 and w.isalpha() and w not in SHORT_OK and w not in ("the", "and", "his", "her", "was", "for", "but", "not", "who", "had", "its", "one", "are", "all")
        if out and short and out[-1][3] and s - out[-1][2] < 0.15:
            out[-1] = (out[-1][0] + w, out[-1][1], e, True)
        else:
            out.append((w, s, e, short))
    return [(w, s, e) for w, s, e, _ in out]


# ------------------------------------------------------------------ 2. кадрларга бөлүү
def segment(words: list, total: float) -> list[dict]:
    cuts, t0, prev_end = [0.0], 0.0, 0.0
    for w, s, e in words:
        gap, dur = s - prev_end, prev_end - t0
        if (dur >= 2.7 and gap >= 0.2) or (dur >= 3.8 and gap >= 0.06) or dur >= 4.6:
            c = round((prev_end + s) / 2 * FPS) / FPS
            if c - cuts[-1] >= ed.MIN_SHOT:
                cuts.append(c)
                t0 = c
        prev_end = e
    if total - cuts[-1] < ed.MIN_SHOT and len(cuts) > 1:
        cuts.pop()
    cuts.append(total)
    shots = []
    for i in range(len(cuts) - 1):
        a, b = cuts[i], cuts[i + 1]
        txt = " ".join(w for w, s, e in words if a - 0.01 <= s < b)
        shots.append({"i": i, "t0": a, "t1": b, "text": txt})
    return shots


def sentences(words: list) -> list[dict]:
    out, cur, prev = [], [], 0.0
    for w, s, e in words:
        if cur and s - prev >= 0.4:
            out.append(cur)
            cur = []
        cur.append((w, s, e))
        prev = e
    if cur:
        out.append(cur)
    return [{"t0": c[0][1], "t1": c[-1][2], "text": " ".join(w for w, _, _ in c)} for c in out]


def plan_visuals(shots: list[dict], words: list, rep: dict) -> None:
    for sh_ in shots:
        sh_["kind"], sh_["why"] = "stock", ""
    last_map = -99.0
    nmap = 0
    for sh_ in shots:                                              # карталар (≥20 сек аралык, ≤12)
        txt = f" {sh_['text']} "
        for mk, keys in MAP_RULES:
            hit = next((k for k in keys if k in txt), None)
            if hit and sh_["t0"] - last_map >= 20 and nmap < 12:
                sh_.update(kind="map", map=mk, why=f"карта {mk}: «{hit.strip()}»")
                last_map, nmap = sh_["t0"], nmap + 1
                break
    last_cav, ncav = -99.0, 0
    for sh_ in shots:                                              # атчан аскер (≥10 сек аралык, ≤30)
        if sh_["kind"] != "stock":
            continue
        hit = next((k for k in CAV_WORDS if k in sh_["text"].split()), None)
        if hit and sh_["t0"] - last_cav >= 10 and ncav < 30:
            sh_.update(kind="cav", cav=("sunset", "dawn", "night")[ncav % 3], heading="right" if ncav % 2 == 0 else "left", why=f"атчан: «{hit}»")
            last_cav, ncav = sh_["t0"], ncav + 1
    # FLUX: убакыт боюнча теңдей бөлүнгөн FLUX_MAX бин, ар бинде эң бай сүйлөм
    ss = sentences(words)
    score_words = ("born", "temujin", "genghis", "khan", "wife", "brother", "kurultai", "army", "city", "empire", "died", "death", "tribe", "mongol", "dynasty",
                   "anda", "yasa", "enemy", "betray", "legend", "crowned", "captured", "escaped", "siege")
    nb = max(1, FLUX_MAX)
    flux = []
    total = shots[-1]["t1"]
    for b in range(nb):
        lo, hi = total * b / nb, total * (b + 1) / nb
        cand = [s for s in ss if lo <= s["t0"] < hi and len(s["text"].split()) >= 7]
        if not cand:
            continue
        best = max(cand, key=lambda s: sum(w in s["text"].split() for w in score_words) + min(len(s["text"].split()), 30) / 30)
        flux.append(best)
    for n, s in enumerate(flux):
        idxs = [x for x in shots if s["t0"] - 0.3 <= (x["t0"] + x["t1"]) / 2 <= s["t1"] + 0.3 and x["kind"] == "stock"]
        if not idxs:
            continue
        for v, x in enumerate(idxs[:3]):
            x.update(kind="flux", fx=n, v=v, why="FLUX: " + s["text"][:60])
        flux[n]["prompt"] = s["text"]
    rep["plan"] = {k: sum(1 for x in shots if x["kind"] == k) for k in ("map", "cav", "flux", "stock")}
    rep["plan"]["flux_images"] = len({x["fx"] for x in shots if x["kind"] == "flux"})
    log("🧭 Кадр жоспуру:", rep["plan"], f"(жалпы {len(shots)})")
    for i, x in enumerate(shots):                                  # өтүүлөр
        if i == 0:
            x["tr_name"], x["tr_sec"] = "-", 0.0
        else:
            prevk = shots[i - 1]["kind"]
            h = int(hashlib.md5(f"{i}".encode()).hexdigest(), 16)
            name = TRANS[h % len(TRANS)]
            if x["kind"] == "map":
                name = "circleopen"
            elif x["kind"] == "cav" and prevk != "cav":
                name = "slideleft"
            elif x["t0"] - shots[i - 1]["t1"] < 0.01 and x["kind"] == "flux" and x.get("v", 0) > 0:
                name = "fade"
            x["tr_name"] = name
            x["tr_sec"] = 0.25 if x["kind"] == prevk == "stock" else (0.5 if name in ("fadeblack", "radial", "circleopen") else 0.4)


# ------------------------------------------------------------------ 3. FLUX
def gen_flux(shots: list[dict], rep: dict) -> dict[int, Path]:
    need: dict[int, str] = {}
    for x in shots:
        if x["kind"] == "flux":
            need.setdefault(x["fx"], x["text"])
    fdir = OUT / "flux"
    fdir.mkdir(parents=True, exist_ok=True)
    frames = {k: fdir / f"f{k:02d}_{hashlib.md5(need[k].encode()).hexdigest()[:6]}_1080.jpg" for k in need}
    todo = [k for k in need if not frames[k].exists()]
    rep["flux"] = {"images": len(need), "cached": len(need) - len(todo), "generated": 0, "failed": []}
    if not todo:
        return frames
    cf = CloudflareAI.from_env(max_images=len(todo) + 4, timeout=180.0)
    if cf is None:
        rep["flux"]["failed"] = ["CLOUDFLARE ачкычы жок"]
        return {}
    ledger = cb.LedgerStore(None, local=fdir / cb.LEDGER_NAME)
    budget = cb.Budget(ledger.load())
    est = cb.estimate_neurons(1024, 1024, ai.CF_STEPS)
    spec = ci.input_spec(ci.model_schema(cf, ai.CF_MODEL))
    for k in todo:
        prompt = f"historical film still illustrating: {need[k][:220]}, {LOOK}"
        try:
            img, _ = ci.generate(cf, ai.CF_MODEL, prompt, steps=ai.CF_STEPS, spec=spec, budget=budget, est=est)
        except (cb.BudgetExceeded, QuotaError) as e:
            rep["flux"]["failed"].append(f"лимит: {str(e)[:100]}")
            break
        except CloudflareError as e:
            rep["flux"]["failed"].append(f"{k}: {str(e)[:100]}")
            continue
        raw = fdir / f"f{k:02d}_raw.jpg"
        raw.write_bytes(img)
        ai.to_frame(raw, frames[k])
        q = quality(frames[k])
        rep["flux"]["generated"] += 1
        log(f"🖼 FLUX {k}: жарык {q['brightness']}, ачыктык {q['sharpness']} {'✅' if not q['problems'] else '⚠️ ' + '; '.join(q['problems'])}")
        if q["problems"] and q["sharpness"] < 40:
            frames[k].unlink(missing_ok=True)
            rep["flux"]["failed"].append(f"{k}: сапаты начар")
    try:
        ledger.save(budget.to_json())
    except Exception:                                              # noqa: BLE001
        pass
    return {k: v for k, v in frames.items() if v.exists()}


# ------------------------------------------------------------------ 4. сток
class StockPicker:
    def __init__(self) -> None:
        from .stock import from_env
        self.st = from_env()
        self.used: dict[str, int] = {}
        self.cache: dict[str, list] = {}
        self.lic: list[dict] = []

    def query_for(self, text: str, i: int) -> str:
        words = set(text.split())
        for keys, q in STOCK_Q:
            if any(k in words for k in keys):
                return q
        return STOCK_FALLBACK[i % len(STOCK_FALLBACK)]

    def clip(self, query: str, need: float, i: int, dest: Path) -> dict | None:
        for q in (query, STOCK_FALLBACK[i % len(STOCK_FALLBACK)], STOCK_FALLBACK[(i + 5) % len(STOCK_FALLBACK)]):
            if q not in self.cache:
                try:
                    self.cache[q] = self.st.videos(q, min_duration=3.0)
                except Exception as e:                             # noqa: BLE001
                    log(f"⚠️ сток '{q}': {type(e).__name__}")
                    self.cache[q] = []
            c = sorted(self.cache[q], key=lambda a: (self.used.get(a.id, 0), -a.duration))
            for a in c:
                if self.used.get(a.id, 0) >= 2 or a.duration < need + 0.3:
                    continue
                try:
                    r = self.st.session.get(a.url, timeout=120)
                    r.raise_for_status()
                except Exception:                                  # noqa: BLE001
                    continue
                dest.write_bytes(r.content)
                self.used[a.id] = self.used.get(a.id, 0) + 1
                off = (int(hashlib.md5(f"{a.id}{self.used[a.id]}".encode()).hexdigest(), 16) % 1000) / 1000 * max(0.0, a.duration - need - 0.2)
                self.lic.append({"id": a.id, "page": a.page_url, "author": a.author, "license": a.license, "license_url": a.license_url, "query": q, "tags": a.tags[:80]})
                return {"asset": a.id, "offset": round(off, 2), "query": q}
        return None


# ------------------------------------------------------------------ 5. кадр клиптери (chunk боюнча)
def render_shot(x: dict, sec: float, mp4: Path, ctx: dict, rep_rows: list) -> str:
    kind = x["kind"]
    if kind == "map":
        props = geo.build_map_props(x["map"], sec, OUT / "ne", f"m{x['i']}")
        rr.render("WarMap", props, mp4, log=lambda *a: None, timeout=900)
        return "map"
    if kind == "cav":
        rr.render("CavalryShot", {"variant": x["cav"], "seconds": sec, "seed": f"c{x['i']}", "heading": x["heading"]}, mp4, log=lambda *a: None, timeout=900)
        return "cav"
    if kind == "flux" and x["fx"] in ctx["frames"]:
        k, v = x["fx"], x.get("v", 0)
        if k not in ctx["layered"]:
            info = dl.make_layers(ctx["frames"][k], ctx["layers_dir"], f"f{k:02d}", ctx["model"])
            for n in ("bg", "mid", "near"):
                shutil.copy2(ctx["layers_dir"] / info["files"][n], ctx["pub"] / info["files"][n])
            ctx["layered"][k] = info
        info = ctx["layered"][k]
        path = PATHS[(k * 3) % len(PATHS)]
        atmo = ATMOS[k % len(ATMOS)]
        if v % 2:
            path, atmo = ALT_PATH[path], atmo[::-1]
        foc = near_centre(ctx["layers_dir"] / info["files"]["depth"])
        if v % 2:
            foc = [1 - foc[0], foc[1]]
        shot = {"bg": f"_yta_depth/{info['files']['bg']}", "mid": f"_yta_depth/{info['files']['mid']}", "near": f"_yta_depth/{info['files']['near']}",
                "path": path, "atmo": atmo, "focus": foc, "seconds": sec, "seed": f"d{x['i']}"}
        rr.render("DepthShot", {"shot": shot}, mp4, log=lambda *a: None, timeout=900)
        return "flux"
    # сток (же FLUX жок болсо fallback)
    raw = OUT / "stock_tmp.mp4"
    q = ctx["stock"].query_for(x["text"], x["i"])
    for attempt in range(5):
        got = ctx["stock"].clip(q if attempt < 2 else STOCK_FALLBACK[(x["i"] + attempt) % len(STOCK_FALLBACK)], sec, x["i"], raw)
        if not got:
            break
        sx_ = 1 if x["i"] % 2 else -1
        vf = ("scale=2112:1188:force_original_aspect_ratio=increase,"
              f"crop=1920:1080:x='(iw-1920)/2*(1+{sx_}*(t/{max(sec, 1):.3f}*2-1)*0.9)':y='(ih-1080)/2*(1+{-sx_}*(t/{max(sec, 1):.3f}*2-1)*0.5)',fps=30,format=yuv420p")
        sh("ffmpeg", "-y", "-v", "error", "-ss", f"{got['offset']}", "-t", f"{sec:.4f}", "-i", str(raw), "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", str(mp4))
        raw.unlink(missing_ok=True)
        r_ = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", "fps=4,scale=64:36,format=gray", "-f", "rawvideo", "-"], capture_output=True)
        a_ = np.frombuffer(r_.stdout, dtype=np.uint8).reshape(-1, 36, 64).astype(float) if r_.stdout else np.zeros((2, 36, 64))
        if a_.mean() < 40 or (len(a_) > 1 and np.abs(np.diff(a_, axis=0)).mean() < 0.5):
            ctx["stock"].lic.pop()                                  # жараксыз (караңгы/кыймылсыз) — башкасын ал
            continue
        x["stock"] = got
        return "stock"
    rr.render("CavalryShot", {"variant": "dawn", "seconds": sec, "seed": f"fb{x['i']}", "heading": "right"}, mp4, log=lambda *a: None, timeout=900)
    return "cav-fallback"


def build_chunks(shots: list[dict], words: list, ctx: dict, rep: dict) -> list[Path]:
    cdir = OUT / "chunks"
    cdir.mkdir(exist_ok=True)
    chunks = []
    rows: list[dict] = []
    for ci_, a in enumerate(range(0, len(shots), CHUNK)):
        part = shots[a:a + CHUNK]
        out = cdir / f"chunk_{ci_:02d}.mp4"
        t_base = part[0]["t0"]
        bounds = [x["t0"] - t_base for x in part] + [part[-1]["t1"] - t_base]
        plan = ed.frames_plan(bounds, [0.0] + [x["tr_sec"] for x in part[1:]])
        clips = []
        t_start = time.monotonic()
        for x, p in zip(part, plan):
            mp4 = cdir / f"s{x['i']:03d}.mp4"
            sec = round(p["seconds"], 4)
            try:
                used = render_shot(x, sec, mp4, ctx, rows)
            except Exception as e:                                 # noqa: BLE001
                rep["errors"].append(f"кадр {x['i']} ({x['kind']}): {str(e)[:200]}")
                rr.render("CavalryShot", {"variant": "sunset", "seconds": sec, "seed": f"er{x['i']}", "heading": "left"}, mp4, log=lambda *a: None, timeout=900)
                used = "cav-error-fallback"
            rows.append({"shot": x["i"], "t0": x["t0"], "t1": x["t1"], "planned": x["kind"], "used": used, "transition": x["tr_name"], "why": x.get("why", ""),
                         "stock": x.get("stock")})
            clips.append(mp4)
        names = [x["tr_name"] for x in part]
        pre = ";".join(f"[{i}:v]fps=30,scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p[n{i}]" for i in range(len(clips)))
        xf, last = ed.xfade_graph(plan, names) if len(clips) > 1 else ("", "[n0]")
        rel = [(w, round(s - t_base, 3), round(e - t_base, 3)) for w, s, e in words if t_base - 0.01 <= s < part[-1]["t1"]]
        ass = cdir / f"subs_{ci_:02d}.ass"
        ed.ass_from_words(rel, ass, tmax=bounds[-1])
        grade = (f"{last}eq=contrast=1.07:saturation=0.93:gamma=0.98,colorbalance=rs=-0.03:bs=0.04:rm=0.01:bm=-0.01:rh=0.05:bh=-0.04,"
                 f"curves=m='0/0.01 0.5/0.5 1/0.985',vignette=angle=PI/6,noise=alls=5:allf=t,subtitles={ass.name}:fontsdir=/usr/share/fonts[vout]")
        gfile = cdir / f"graph_{ci_:02d}.txt"
        gfile.write_text(pre + (";" + xf if xf else "") + ";" + grade, encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-v", "error", *sum([["-i", str(c.resolve())] for c in clips], []), "-filter_complex_script", gfile.name, "-map", "[vout]",
               "-t", f"{bounds[-1]:.4f}", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "18M", "-bufsize", "36M", "-pix_fmt", "yuv420p", "-r", "30", "-an", out.name]
        r = subprocess.run(cmd, cwd=cdir, capture_output=True, text=True, timeout=3600)
        if r.returncode != 0:
            raise RuntimeError(f"chunk {ci_} ffmpeg: {r.stderr[-1200:]}")
        for c in clips:
            c.unlink(missing_ok=True)
        chunks.append(out)
        log(f"📦 chunk {ci_ + 1}/{(len(shots) + CHUNK - 1) // CHUNK}: кадр {part[0]['i']}–{part[-1]['i']} ({bounds[-1]:.1f} сек) — {time.monotonic() - t_start:.0f} сек")
    rep["shots"] = rows
    return chunks


# ------------------------------------------------------------------ 6. үн + жыйноо
def finish_audio_video(chunks: list[Path], shots: list[dict], narr: Path, total: float, rep: dict) -> Path:
    lst = OUT / "chunks.txt"
    lst.write_text("".join(f"file '{c.resolve()}'\n" for c in chunks))
    video = OUT / "video_all.mp4"
    sh("ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video))
    with wave.open(str(narr), "rb") as w:
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768
    nrms = float(np.sqrt(np.mean(pcm.astype(np.float64) ** 2)))
    del pcm
    cav = [(x["t0"], x["t1"]) for x in shots if x["kind"] == "cav"]
    fires = [(x["t0"], x["t1"]) for x in shots if any(k in x["text"].split() for k in FIRE_WORDS)] or [(0.0, 1.0)]
    maps = [x["t0"] for x in shots if x["kind"] == "map"]
    plan = {"cav": cav, "siege": fires[0], "fires": fires, "booms": maps,
            "whooshes": [(x["t0"], 1 if n % 2 else -1) for n, x in enumerate(shots) if n and x["tr_name"] not in ("fade",)],
            "drums": [(a, b, 0.52 if n % 2 else 0.65) for n, (a, b) in enumerate(cav)]}
    bed = OUT / "bed.wav"
    rep["bed"] = ed.make_bed(bed, total, plan, nrms)
    mix = OUT / "mix.wav"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(narr), "-i", str(bed), "-filter_complex",
       "[0:a]asplit=2[nar][sc];[1:a][sc]sidechaincompress=threshold=0.02:ratio=5:attack=20:release=450:makeup=1[duck];"
       f"[nar][duck]amix=inputs=2:normalize=0:duration=longest,atrim=0:{total:.4f},alimiter=limit=0.97:level=disabled[m]", "-map", "[m]", "-ar", "48000", "-c:a", "pcm_s16le", str(mix))
    ld = ed.loudness(mix)
    gain = max(-6.0, min(14.0, -16.0 - float(ld.get("input_i", -16))))
    rep["master"] = {"before_lufs": ld.get("input_i"), "static_gain_db": round(gain, 2),
                     "note": "бир эле туруктуу күчөтүү (компрессиясыз) + пик чектегич; баяндама формасы өзгөрбөйт"}
    mix2 = OUT / "mix_master.wav"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(mix), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.66:attack=5:release=80:level=disabled", "-ar", "48000", "-c:a", "pcm_s16le", str(mix2))
    final = OUT / "Genghis_FULL_cinematic.mp4"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(mix2), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
       "-t", f"{total:.4f}", "-movflags", "+faststart", str(final))
    return final


# ------------------------------------------------------------------ 7. QA
def qa(final: Path, shots: list[dict], narr: Path, total: float, rep: dict) -> None:
    pr = ed.probe(final)
    ld = ed.loudness(final)
    freeze = ed.detect(final, "freezedetect=n=-55dB:d=1.5", r"freeze_start: ([\d.]+)")
    black = ed.detect(final, "blackdetect=d=0.3:pix_th=0.06", r"black_start:([\d.]+)")
    bounds = [x["t0"] for x in shots] + [total]
    mot = ed.shot_motion(final, bounds)
    still = [m["shot"] for m in mot if m["min_motion"] < 0.04]
    a, b = OUT / "final_a.wav", OUT / "narr16.wav"
    for src, dst in ((final, a), (narr, b)):
        sh("ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-af", "highpass=f=300,lowpass=f=3400", str(dst))

    def rd(p: Path) -> np.ndarray:
        with wave.open(str(p), "rb") as w:
            return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32)
    x, y = rd(a), rd(b)
    n = min(len(x), len(y))
    x, y = x[:n] - x[:n].mean(), y[:n] - y[:n].mean()
    m = 1 << int(np.ceil(np.log2(2 * n)))
    cc = np.fft.irfft(np.fft.rfft(x, m) * np.conj(np.fft.rfft(y, m)), m)
    lag = int(0.25 * 16000)
    corr = float(np.max(np.concatenate([cc[:lag + 1], cc[-lag:]])) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9))
    lens = [x_["t1"] - x_["t0"] for x_ in shots]
    kinds = {k: sum(1 for r in rep["shots"] if r["used"].startswith(k)) for k in ("map", "cav", "flux", "stock")}
    problems = []
    if abs(pr["duration"] - total) > 0.1:
        problems.append(f"узундугу {pr['duration']:.3f} ≠ {total:.3f}")
    if (pr["width"], pr["height"]) != (1920, 1080):
        problems.append(f"өлчөм {pr['width']}×{pr['height']}")
    if freeze:
        problems.append(f"тоңгон жерлер: {freeze[:5]}")
    if still:
        problems.append(f"кыймылсыз кадрлар: {still[:8]}")
    if corr < 0.6:
        problems.append(f"баяндама корреляциясы {corr:.3f}")
    rep["qa"] = {"mp4": pr, "loudness": {k: ld.get(k) for k in ("input_i", "input_tp", "input_lra")}, "freeze_starts": freeze, "black_starts": black,
                 "narration_correlation": round(corr, 4), "shot_count": len(shots), "shot_len_min_max_mean": [round(min(lens), 2), round(max(lens), 2), round(float(np.mean(lens)), 2)],
                 "used_kinds": kinds, "still_shots": still, "problems": problems, "ok": not problems}
    log(f"🔎 QA: {pr['duration']:.2f} сек, {pr['width']}×{pr['height']}, LUFS {ld.get('input_i')}, TP {ld.get('input_tp')}, корреляция {corr:.3f}, кадр {len(shots)}, түрлөрү {kinds}; "
        f"{'✅' if not problems else '⚠️ ' + '; '.join(problems)}")
    (REP / "frames").mkdir(parents=True, exist_ok=True)
    sh("ffmpeg", "-y", "-v", "error", "-i", str(final), "-vf", "fps=1/10,scale=320:-1,tile=10x8", "-frames:v", "1", "-q:v", "5", str(REP / "sheet_10s.jpg"))
    for k, t in enumerate(range(15, int(total), 45)):
        sh("ffmpeg", "-y", "-v", "error", "-ss", f"{t}", "-i", str(final), "-frames:v", "1", "-vf", "scale=800:-1", "-q:v", "5", str(REP / "frames" / f"t{t:03d}.jpg"))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    REP.mkdir(parents=True, exist_ok=True)
    rep: dict = {"ok": False, "errors": [], "honesty": "FLUX адамдары кыймылдабайт (камера/параллакс); стокто азыркы жерлер/аттар — доордун атмосферасы; карта чек аралары тахминдик."}
    pub = None
    try:
        from .drive import DriveClient
        drive = DriveClient.from_env()
        if drive is None:
            raise RuntimeError("Drive ачкычтары жок")
        narr, words, total = prepare(drive, rep)
        shots = segment(words, total)
        plan_visuals(shots, words, rep)
        frames = gen_flux(shots, rep)
        mp = dl.ensure_model(log)
        pub = rr.tools_dir() / "public" / "_yta_depth"
        shutil.rmtree(pub, ignore_errors=True)
        pub.mkdir(parents=True)
        ctx = {"frames": frames, "layered": {}, "layers_dir": OUT / "layers", "model": dl.DepthModel(mp), "pub": pub, "stock": StockPicker()}
        chunks = build_chunks(shots, words, ctx, rep)
        rep["licenses"] = len(ctx["stock"].lic)
        (REP / "licenses.json").write_text(json.dumps(ctx["stock"].lic, ensure_ascii=False, indent=1))
        final = finish_audio_video(chunks, shots, narr, total, rep)
        qa(final, shots, narr, total, rep)
        ids = {}
        for f in (final, REP / "sheet_10s.jpg", REP / "licenses.json"):
            if f.exists():
                ids[f.name] = drive.upload_file(f, DRIVE_FOLDER_ID)
        rep["drive"] = {"folder": DRIVE_FOLDER_ID, "files": ids}
        log("✅ Drive'га жүктөлдү:", list(ids))
        rep["ok"] = rep["qa"]["ok"]
    except Exception as e:                                         # noqa: BLE001
        rep["errors"].append(f"{type(e).__name__}: {str(e)[:1500]}")
        log("❌", rep["errors"][-1])
    finally:
        if pub is not None:
            shutil.rmtree(pub, ignore_errors=True)
    (REP / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    log(json.dumps({k: v for k, v in rep.items() if k not in ("qa", "shots")}, ensure_ascii=False, default=str)[:2500])
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
