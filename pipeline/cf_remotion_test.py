"""30 сек тест видео: Cloudflare FLUX.1 schnell сүрөттөрү → Remotion (камера кыймылы, zoom, жумшак өтүүлөр)
→ FFmpeg акыркы MP4 (СЫНАК, 2026-11-28; production'го тийбейт).

Тема (жаңы, мурунку шаблондордон башка): «Ночной паром» — түнкү паромдун сапары таң атканга чейин, бетсиз.
Кадамдар:
  1. Cloudflare: токен/модель; күнүмдүк журнал — партиядан МУРУН жана ар сүрөттөн мурун (9 000 neuron чеги).
  2. 4 сүрөт (1:1) → техникалык сапат (жарык, ачыктык, кара тилке) → начары 1 жолу гана кайра (вариант промпт).
  3. 16:9 «акылдуу» кесүү (ai_images.to_frame) → 1920×1080.
  4. Үн: FFmpeg менен оригиналдуу тынч фон (синтез — лицензия маселеси жок), так 30.000 сек.
  5. Remotion `PhotoDrift` → FFmpeg finish (H.264/AAC, видео = үн) → validate (30.000 сек, 900 кадр).
  6. Drive: YouTube_Auto_TEST/Projects/_cf_remotion_test/<убакыт>/ (сүрөттөр, MP4, отчет, контакт-барак).
Иштетүү: Actions → «🎞☁️ Cloudflare + Remotion 30 сек тест».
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

from . import ai_images as ai
from . import cf_budget as cb
from . import cf_images as ci
from . import media
from . import remotion_render as rr
from .cloudflare_ai import CloudflareAI, CloudflareError, QuotaError

DURATION = 30.0
TRANSITION = 0.8
TEST_FOLDER = ("YouTube_Auto_TEST", "Projects", "_cf_remotion_test")
STYLE = ("cinematic documentary photograph, 35mm, natural light, subtle film grain, muted teal and amber grade, "
         "photorealistic, no text, no letters, no logo, no watermark")
SHOTS = [
    {"prompt": "a large passenger ferry leaving a harbor at night, its deck lights reflecting on black water, "
               "light fog, cranes and city lights far in the background, wide shot", "move": "push-in"},
    {"prompt": "the empty open deck of a ferry at night, wet railing and benches glistening, a single warm lamp, "
               "dark sea and fog beyond, wide shot from deck level", "move": "pan-right"},
    {"prompt": "a lone passenger seen from far behind standing at the ferry railing at the blue hour, looking at "
               "a distant coastline with tiny lights, calm sea, mist, wide shot", "move": "pull-out"},
    {"prompt": "sunrise over a calm sea seen from a ferry, the first golden light breaking through low clouds, "
               "a lighthouse on a rocky shore in the distance, wide landscape", "move": "rise"},
]
TITLE, SUBTITLE = "Ночной паром", "дорога, которая заканчивается рассветом"


def quality(path: Path) -> dict:
    """Техникалык сапат (16:9 кадрда): орточо жарык, ачыктык (Лаплас дисперсиясы), кара тилке, ок/бок жарык."""
    import numpy as np

    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "scale=480:270,format=gray",
                        "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, timeout=60)
    g = np.frombuffer(r.stdout, dtype=np.uint8).reshape(270, 480).astype(float)
    lap = (g[1:-1, 1:-1] * -4 + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    # кара «кино» тилке = кадрдын ЧЕТИНЕН башталган таза кара саптар (караңгы мазмун эмес)
    flat = (g.mean(axis=1) < 8) & (g.std(axis=1) < 4)
    top = next((k for k, v in enumerate(flat) if not v), len(flat))
    bot = next((k for k, v in enumerate(flat[::-1]) if not v), len(flat))
    # FLUX тарткан тилкелер ЭКИ четте тең (симметриялуу) болот; бир гана четтеги караңгылык — сахнанын өзү
    # (run #46166068904 / #46169045671: скрипка кутусу турган караңгы үстөл → жалган «кара тилке»)
    rows_dark = top + bot if min(top, bot) >= 8 else 0
    q = {"brightness": round(float(g.mean()), 1), "sharpness": round(float(lap.var()), 1),
         "clipped_pct": round(float(((g < 3) | (g > 252)).mean() * 100), 1), "dark_rows": int(rows_dark)}
    problems = []
    if q["brightness"] < 28:
        problems.append("өтө караңгы")
    if q["brightness"] > 215:
        problems.append("өтө жарык")
    if q["sharpness"] < 15:
        problems.append("бүдөмүк")
    if q["clipped_pct"] > 35:
        problems.append("көп бөлүгү кара/ак")
    if rows_dark > 27:                              # >10% бийиктик — чыныгы тилке (терезенин кара рамкасы эмес)
        problems.append("кара тилке калды")
    q["problems"] = problems
    q["ok"] = not problems
    return q


def make_audio(path: Path, dur: float = DURATION) -> Path:
    """Оригиналдуу тынч фон: түнкү деңиз (чыпкаланган броун ызы-чуу, жай толкундар) + төмөн аккорд, жумшак
    кирүү/чыгуу. Синтездик — лицензия талап кылбайт. Так `dur` сек, 48 kHz стерео."""
    sea = (f"anoisesrc=d={dur}:c=brown:a=0.5:r=48000,lowpass=f=700,highpass=f=60,"
           f"volume='0.55+0.35*sin(2*PI*t/7)':eval=frame")
    pad = (f"aevalsrc='0.05*sin(2*PI*110*t)+0.035*sin(2*PI*164.8*t)+0.03*sin(2*PI*220*t)"
           f"+0.02*sin(2*PI*329.6*t)':d={dur}:s=48000,tremolo=f=0.15:d=0.4")
    media.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", sea, "-f", "lavfi", "-i", pad,
               "-filter_complex", f"[0][1]amix=inputs=2:normalize=0,afade=t=in:d=2.5,afade=t=out:st={dur - 3}:d=3,"
               "aformat=channel_layouts=stereo,loudnorm=I=-20:TP=-2:LRA=7,atrim=0:" + f"{dur}",
               "-ar", "48000", "-c:a", "pcm_s16le", str(path)], "ffmpeg audio")
    return path


def contact_sheet(mp4: Path, out: Path, times=(1.5, 6.5, 8.0, 12.0, 16.2, 20.5, 24.3, 28.5)) -> Path:
    sel = "+".join(f"eq(n\\,{round(t * 30)})" for t in times)
    media.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4), "-vf",
               f"select='{sel}',scale=480:270,tile=4x2", "-frames:v", "1", str(out)], "ffmpeg sheet")
    return out


def run(out: Path, log=print, drive=None, ledger=None, count: int = 4) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    rep: dict = {"ok": False, "theme": TITLE, "images": [], "errors": []}
    cf = CloudflareAI.from_env(max_images=count + 2, timeout=180.0)
    if cf is None:
        rep["errors"].append("CLOUDFLARE_API_TOKEN же CLOUDFLARE_ACCOUNT_ID жок")
        return rep
    tok = cf.verify_token()
    rep["token_ok"] = bool(tok.get("ok"))
    ledger = ledger or cb.LedgerStore(None, local=out / cb.LEDGER_NAME)
    budget = cb.Budget(ledger.load())
    est = cb.estimate_neurons(1024, 1024, ai.CF_STEPS)
    hard = cb.DAILY_LIMIT * (1 - cb.SAFETY_RESERVE)
    cap = int((hard - budget.used()) // est)
    log(f"☁️ Токен: {'✅' if tok.get('ok') else '❌'}; бүгүн журнал боюнча {budget.used():.0f} neuron; "
        f"9 000 чегине чейин ~{cap} сүрөт; керек {count}")
    if cap < count:
        rep["errors"].append(f"⛔ күнүмдүк чек: {cap} сүрөткө гана орун бар — генерация башталган жок")
        return rep
    spec = ci.input_spec(ci.model_schema(cf, ai.CF_MODEL))
    frames: list[Path] = []
    for k, shot in enumerate(SHOTS[:count], 1):
        for attempt in (1, 2):                      # начар болсо — 1 жолу гана вариант промпт менен кайра
            prompt = f"{shot['prompt']}, {STYLE}" + (", alternative composition, brighter exposure" if attempt == 2 else "")
            t0 = time.monotonic()
            try:
                img, _ = ci.generate(cf, ai.CF_MODEL, prompt, steps=ai.CF_STEPS, spec=spec, budget=budget, est=est)
            except cb.BudgetExceeded as e:
                rep["errors"].append(f"⛔ {e}")
                break
            except QuotaError as e:
                rep["errors"].append(f"⛔ Cloudflare акысыз лимит: {e}")
                break
            except CloudflareError as e:
                rep["errors"].append(f"❌ Сүрөт {k} (аракет {attempt}): {e}")
                continue
            raw = out / f"shot{k}_raw_{attempt}.jpg"
            raw.write_bytes(img)
            frame = out / f"shot{k}_1080_{attempt}.jpg"
            ai.to_frame(raw, frame)
            y = ai.crop_y(raw, 1024, 1024)
            q = quality(frame)
            row = {"shot": k, "attempt": attempt, "prompt": prompt, "move": shot["move"], "raw": raw.name,
                   "frame": frame.name, "crop_y": y, "seconds": round(time.monotonic() - t0, 1),
                   "neurons_estimate": est, "quality": q, "model": ai.CF_MODEL,
                   "api": {k: v for k, v in (getattr(cf, "last_response", {}) or {}).items()
                           if k in ("model", "http", "content_type", "result_keys")}}
            rep["images"].append(row)
            log(f"🖼 Сүрөт {k}.{attempt}: {round(time.monotonic() - t0, 1)} сек, кесүү y={y}; жарык {q['brightness']}, "
                f"ачыктык {q['sharpness']}, {'✅' if q['ok'] else '⚠️ ' + ', '.join(q['problems'])}")
            if q["ok"] or attempt == 2:
                frames.append(frame)
                row["used"] = True
                break
        else:
            continue
        if rep["errors"] and rep["errors"][-1].startswith("⛔"):
            break
    try:
        ledger.save(budget.to_json())
    except Exception as e:
        rep["errors"].append(f"⚠️ журнал сакталган жок ({type(e).__name__})")
    made = len(rep["images"])
    rep["cost"] = {"images_generated": made, "neurons_estimate": round(made * est, 1),
                   "usd_if_paid": round(made * est / 1000 * ci.USD_PER_1K_NEURONS, 5), "usd_actual": 0.0,
                   "day_used_estimate": round(budget.used(), 1), "day_hard_limit": hard,
                   "source": "баалоо (жарыяланган баа; Analytics: Read жок — колдонуучунун чечими)"}
    if len(frames) < 3:
        rep["errors"].append(f"❌ колдонууга жарактуу сүрөт {len(frames)} (керек ≥3) — видео жасалган жок")
        return rep

    # ── Remotion ────────────────────────────────────────────────────────
    n = len(frames)
    scene = (DURATION + (n - 1) * TRANSITION) / n
    pub = rr.tools_dir() / "public" / "_yta_drift"
    shutil.rmtree(pub, ignore_errors=True)
    pub.mkdir(parents=True)
    names = []
    for i, f in enumerate(frames):
        shutil.copy2(f, pub / f"s{i}.jpg")
        names.append(f"_yta_drift/s{i}.jpg")
    audio = make_audio(out / "ambient_30s.wav")
    props = {"seed": "night-ferry", "images": names, "moves": [s["move"] for s in SHOTS[:n]],
             "sceneSeconds": round(scene, 4), "transitionSeconds": TRANSITION, "transitions": ["fade"] * (n - 1),
             "title": TITLE, "subtitle": SUBTITLE, "accent": "#e8b04a", "grain": 0.7}
    rep["remotion_props"] = props
    t0 = time.monotonic()
    try:
        raw_mp4 = rr.render("PhotoDrift", props, out / "remotion_raw.mp4", audio=audio, log=log, timeout=1500)
        rep["remotion_seconds"] = round(time.monotonic() - t0, 1)
        final = rr.finish(raw_mp4, out / "night_ferry_30s.mp4", audio=audio)
    except Exception as e:
        rep["errors"].append(f"❌ Remotion/FFmpeg: {str(e)[:400]}")
        return rep
    finally:
        shutil.rmtree(pub, ignore_errors=True)
    v = rr.validate(final, DURATION, tol=0.02)
    frames_n = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                                   "stream=nb_read_frames", "-of", "csv=p=0", str(final)],
                                  capture_output=True, text=True).stdout.strip() or 0)
    v["frames"] = frames_n
    if frames_n != round(DURATION * 30):
        v["problems"].append(f"{frames_n} кадр (керек 900)")
        v["ok"] = False
    rep["mp4"] = {"file": final.name, "bytes": final.stat().st_size, **v}
    sheet = contact_sheet(final, out / "contact_sheet.jpg")
    # акыркы видеодогу ар кадрдын ортосу — сапат
    rep["final_frames"] = []
    for i in range(n):
        t = i * (scene - TRANSITION) + scene / 2
        fr = out / f"final_t{t:.1f}.jpg"
        media.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(final), "-frames:v", "1", str(fr)], "frame")
        rep["final_frames"].append({"t": round(t, 1), **quality(fr)})
    rep["ok"] = v["ok"] and not any(e.startswith(("❌", "⛔")) for e in rep["errors"])
    log(f"🎬 MP4: {v.get('vdur')} сек видео / {v.get('adur')} сек үн, {frames_n} кадр, "
        f"{v.get('width')}×{v.get('height')} {v.get('vcodec')}/{v.get('acodec')} — {'✅' if v['ok'] else '❌ ' + '; '.join(v['problems'])}")

    # ── Drive (TEST) ────────────────────────────────────────────────────
    if drive is not None:
        try:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            fid = drive.ensure_path(*TEST_FOLDER, stamp)
            (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
            files = [final, sheet, out / "report.json"] + [out / r["raw"] for r in rep["images"]] + \
                    [out / r["frame"] for r in rep["images"]]
            for f in files:
                drive.upload_file(f, fid)
            rep["drive_folder"] = "/".join(TEST_FOLDER + (stamp,))
            log(f"✅ Drive: {rep['drive_folder']} ({len(files)} файл)")
        except Exception as e:
            rep["errors"].append(f"⚠️ Drive'га сакталган жок ({type(e).__name__}) — артефактта бар")
    return rep


def main() -> int:
    out = Path(os.environ.get("CF_OUT", "cf_remotion_out"))
    drive = None
    try:
        from .drive import DriveClient
        drive = DriveClient.from_env()
    except Exception as e:
        print(f"⚠️ Drive ачылган жок ({type(e).__name__})")
    ledger = cb.LedgerStore(drive, "YouTube_Auto", out / cb.LEDGER_NAME)
    rep = run(out, drive=drive, ledger=ledger, count=int(os.environ.get("CF_IMAGES", "4") or 4))
    (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "remotion_props"}, ensure_ascii=False, indent=1)[:6000])
    for e in rep["errors"]:
        print(e)
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
