"""Cloudflare FLUX кадрларын Remotion менен «тирилтүү» (СЫНАК, 2026-11-28; production'го тийбейт).

8-этапта (s8) source == "cloudflare" болгон ар бир сүрөт-кадр үчүн:
  1. Depth Anything V2 Small → объект/фон катмарлары (`depth_layers.split_objects`, бет жыртылбайт);
  2. Remotion `DepthShot`: ар кадрга өз камера жолу (кошуна кадрда кайталанбайт), параллакс, атмосфера
     (жамгыр/туман/чаң/нур/жылт этүү/bokeh — промпттогу сөздөргө жараша);
  3. 1920×1080, 30 fps, үнсүз MP4 → FFmpeg аны кадимки видео клип катары алат (өз кыймылын КОШПОЙТ;
     түс бирдейлөө, карточка, кесүү, үн, субтитр, кодировка — мурунку FFmpeg жолу).
Ишке ашпаса — ошол кадр мурункудай FFmpeg Ken Burns менен калат (видео токтобойт).
Режим: `YTA_REMOTION_SHOTS=1` + `remotion_render.active()` (YTA_REMOTION=1 жана TEST папкасы).
Далилдер: долбоордун `ai_assets/` (Drive'га синхрондолот): FLUX сүрөттөрү, Remotion клиптери, *.render.log,
bundle логу, `remotion_shots.json`.
Сүрөттөгү адамдар КЫЙМЫЛДАБАЙТ — камера, тереңдик жана атмосфера гана. Image-to-Video эмес.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
from pathlib import Path

from . import remotion_render as rr

PATHS = ["push-depth", "truck-parallax", "arc-left", "pull-reveal", "crane-up", "drift-handheld", "arc-right",
         "crane-down"]
ATMO_WORDS = {
    "rain": ("rain", "storm", "wet", "drizzle"),
    "fog": ("fog", "mist", "haze", "smoke"),
    "beam": ("spotlight", "stage light", "light beam", "sunbeam", "god rays"),   # «lamp» эмес: локалдык сынакта
                                                                                    # паромдун үстүнө табигый эмес нур чыккан
    "flicker": ("candle", "fire", "lamp", "tungsten", "neon"),
    "bokeh": ("city lights", "bokeh", "night", "lights"),
    "dust": ("dust", "sunlight", "attic", "old", "room"),
}


def requested() -> bool:
    return os.environ.get("YTA_REMOTION_SHOTS", "").strip().lower() in ("1", "true", "yes")


def active(store=None) -> bool:
    return requested() and rr.active(store)


def pick_path(idx: int, seed: str, prev: str | None) -> str:
    start = int(hashlib.sha1(f"{seed}-{idx}".encode()).hexdigest(), 16) % len(PATHS)
    for k in range(len(PATHS)):
        p = PATHS[(start + k) % len(PATHS)]
        if p != prev:
            return p
    return PATHS[start]


def pick_atmo(prompt: str) -> list[str]:
    t = (prompt or "").lower()
    out = [a for a, words in ATMO_WORDS.items() if any(w in t for w in words)]
    if not out:
        out = ["dust"]
    if "haze" not in out and "fog" not in out:
        out.append("haze")                     # жеңил аба — бардык FLUX кадрына бирдей «документалдык» тереңдик
    return out[:3]


def prepare(ctx, shots: list[dict], jobs: list[tuple], rdir: Path, log=print) -> dict[int, tuple[Path, dict]]:
    """→ {кадр индекси: (remotion_mp4, маалымат)} — Cloudflare кадрлары үчүн гана; калгандары өзгөрбөйт."""
    from . import depth_layers as dl

    by_idx = {sh["i"]: sh for sh in shots}
    targets = [j for j in jobs if j[2] == "image" and by_idx.get(int(Path(j[1]).stem.split("_")[1]), {}).get("source") == "cloudflare"]
    if not targets:
        log("   🎞 Remotion кадрлары: Cloudflare кадры жок")
        return {}
    work = Path(rdir) / "remotion_shots"
    pub = work / "public"
    shutil.rmtree(pub, ignore_errors=True)
    pub.mkdir(parents=True)
    t0 = time.time()
    model = dl.DepthModel(dl.ensure_model(log))
    log(f"   🎞 Remotion кадрлары: {len(targets)} Cloudflare кадры; тереңдик модели: {model.kind}")
    plans, prev = [], None
    for j in targets:
        clip, out, _kind, _off, d = j[0], j[1], j[2], j[3], j[4]
        idx = int(Path(out).stem.split("_")[1])
        sh = by_idx[idx]
        name = f"s{idx:03d}"
        info = dl.make_layers(Path(clip), pub, name, model)
        if model.sess is None or not info.get("layered"):
            # чыныгы тереңдик жок (fallback эллипс локалдык сынакта жаа сымал чек калтырган) же объект бөлүнбөйт →
            # катмар ЖОК: түп сүрөт + камера + атмосфера гана
            shutil.copy2(clip, pub / f"{name}_orig.jpg")
            info["files"]["bg"] = f"{name}_orig.jpg"
            info["files"]["near"] = info["files"]["mid"]
            info["layered"] = False
        prompt = sh.get("query") or ""
        path = pick_path(idx, getattr(ctx, "video_id", "v"), prev)
        prev = path
        shot = {"bg": info["files"]["bg"], "mid": info["files"]["mid"], "near": info["files"]["near"],
                "path": path, "atmo": pick_atmo(prompt), "focus": [0.5, 0.5], "seconds": round(d, 4), "seed": name}
        plans.append((idx, out, shot, info))
    bundle_dir = rr.bundle(work / "bundle", log=log, public_dir=pub)
    done: dict[int, tuple[Path, dict]] = {}
    report = []
    for idx, out, shot, info in plans:
        mp4 = work / f"shot_{idx:03d}_remotion.mp4"
        t1 = time.time()
        row = {"shot": idx, "scene": by_idx[idx].get("scene"), "start": by_idx[idx].get("start"),
               "seconds": shot["seconds"], "camera": shot["path"], "atmo": shot["atmo"],
               "layered": info.get("layered"), "separation": info.get("separation"),
               "depth_model": info.get("depth_model"), "source_image": by_idx[idx].get("file")}
        try:
            rr.render("DepthShot", {"shot": shot}, mp4, log=lambda *_: None, timeout=900, entry=bundle_dir)
            from . import media
            got = media.duration(mp4)
            if got is None or got < shot["seconds"] - 0.1:
                raise RuntimeError(f"узундук {got} < {shot['seconds']}")
            row.update(ok=True, file=mp4.name, render_seconds=round(time.time() - t1, 1), duration=round(got, 3))
            done[idx] = (mp4, row)
        except Exception as e:
            row.update(ok=False, error=str(e)[:300])
            log(f"   ⚠️ Remotion кадр {idx}: {str(e)[:160]} → FFmpeg Ken Burns калат")
        report.append(row)
    ok = sum(1 for r in report if r.get("ok"))
    log(f"   🎞 Remotion кадрлары: {ok}/{len(report)} рендерленди ({time.time() - t0:.0f} сек); "
        f"камералар {sorted({r['camera'] for r in report})}")
    save_evidence(ctx, work, report, log)
    return done


def save_evidence(ctx, work: Path, report: list[dict], log=print) -> None:
    """Видеонун папкасына (Drive'га синхрондолот): FLUX сүрөттөрү, Remotion клиптери, логдор, отчет."""
    try:
        dest = ctx.path("ai_assets")
        dest.mkdir(parents=True, exist_ok=True)
        for r in report:
            if r.get("source_image"):
                src = ctx.path("clips", r["source_image"])
                if src.exists():
                    shutil.copy2(src, dest / src.name)
            if r.get("file"):
                for f in (work / r["file"], work / Path(r["file"]).with_suffix(".render.log").name):
                    if f.exists():
                        shutil.copy2(f, dest / f.name)
        for f in work.glob("*.bundle.log"):
            shutil.copy2(f, dest / f.name)
        (dest / "remotion_shots.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as e:
        log(f"   ⚠️ ai_assets сакталган жок ({type(e).__name__})")
