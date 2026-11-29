"""30 сек кинематографиялык тест (СЫНАК, 2026-11-28): FLUX.1 schnell (Cloudflare) → AI/техникалык QC →
Remotion `CineSequence` (ар кадрга өз камера тили, 2.5D тереңдик, окуяга жараша өтүүлөр, бирдиктүү grade) →
FFmpeg (оригиналдуу музыка, эки өтүүчү loudnorm, видео = үн) → толук QC → Drive TEST.

Мурунку `cf_remotion_test` (PhotoDrift) өзгөргөн жок. Production'го тийбейт.
Окуя (жаңы тема): «Перед выходом» — жаш скрипачка биринчи концертинин алдында, 9 кадр × ~3.3 сек.
Анатомия: колдор кадрга кирбеген ракурстар; ар сүрөт техникалык + Gemini көрүү баасы (бет/дене/артефакт;
квота жок болсо — техникалык гана, отчетто ачык жазылат); начар болсо 1 жолу гана кайра.
Чыгым: күнүмдүк журнал — партиядан МУРУН жана ар сүрөттөн мурун (9 000 neuron чеги).
Далилдер: api_log.jsonl (Cloudflare ар суроо), remotion_raw.render.log (Remotion буйругу + толук лог),
qc.json (кадрлар, blackdetect, freezedetect, кадр алмашуу, үн/видео), report.json.
Иштетүү: Actions → «🎬 Кинематографиялык 30 сек тест».
"""
from __future__ import annotations

import json
import os
import re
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
from .cf_remotion_test import quality
from .cloudflare_ai import CloudflareAI, CloudflareError, QuotaError

DURATION = 30.0
TRANSITION = 0.5
TEST_FOLDER = ("YouTube_Auto_TEST", "Projects", "_cine_test")
TITLE, SUBTITLE, END = "Перед выходом", "три минуты до первого концерта", "ВЫХОД"

LOOK = ("cinematic film still, shot on ARRI Alexa, 35mm anamorphic lens, shallow depth of field, professional "
        "film lighting, natural skin texture, realistic proportions, subtle film grain, teal and amber color "
        "grade, photorealistic, no text, no letters, no logo, no watermark")
HER = "a young woman in her late twenties with dark hair in a low bun, wearing a simple black concert dress"
HIM = "a calm stage manager in his fifties with a short grey beard, wearing a black shirt and a headset"
# hands kept out of frame on purpose (FLUX schnell draws fingers badly); every shot a different composition
SHOTS = [
    {"beat": "establishing", "camera": "pedestal-up",
     "prompt": "exterior of a grand old concert hall at blue hour in light rain, warm light in tall windows, wet "
               "cobblestones reflecting the lights, a few umbrellas far away, wide establishing shot"},
    {"beat": "arrival", "camera": "truck-right",
     "prompt": f"{HER} walking away from camera down a narrow backstage corridor lit by warm practical lamps, "
               "seen from behind, medium-wide shot, her arms relaxed at her sides"},
    {"beat": "nerves", "camera": "dolly-in",
     "prompt": f"close-up portrait of {HER}, three-quarter profile in front of a dressing-room mirror with warm "
               "bulbs, anxious eyes, lips pressed together, face fully in frame, shoulders visible, no hands"},
    {"beat": "instrument", "camera": "rack-focus",
     "prompt": "an open violin case on a dark wooden table in a dim dressing room, the violin lying inside, a "
               "single warm lamp, shallow depth of field, no people"},
    {"beat": "breath", "camera": "dolly-out",
     "prompt": f"{HER} sitting very still on a chair in a dim dressing room, side profile, eyes closed, taking a "
               "deep breath, medium shot from the waist up, hands resting out of frame"},
    {"beat": "mentor", "camera": "parallax-orbit",
     "prompt": f"{HIM} standing in the dark wings of a theatre, warm side light, a kind reassuring half smile, "
               "medium close-up, looking slightly off camera, curtain ropes behind him, hands out of frame"},
    {"beat": "stage", "camera": "dolly-in",
     "prompt": "view from the dark wings of a theatre toward an empty stage with a single music stand in a "
               "bright spotlight, the audience a dark mass of silhouettes beyond, haze in the light beam"},
    {"beat": "walk", "camera": "truck-left",
     "prompt": f"{HER} seen from behind as a dark silhouette walking from the wings into a bright spotlight on a "
               "stage, haze, rim light, wide shot"},
    {"beat": "resolve", "camera": "dolly-in",
     "prompt": f"close-up of {HER} standing in a warm spotlight on stage, calm face, a small confident smile, "
               "eyes looking toward the audience, dark background, face fully in frame, no hands"},
]
TRANSITIONS = ["dissolve", "dissolve", "zoom", "dissolve", "dip", "dissolve", "leak", "dissolve"]

JUDGE = """You are a strict film still-image quality inspector. The image will appear for ~3 seconds in a
cinematic short film. Intended content: "{beat}: {prompt}".
Return JSON only: {{"score": 1-5 (5 = usable as a real film frame), "matches": true/false (shows the intended content),
"face_ok": true/false/null (null if no face; false if a face is deformed, asymmetric, waxy or uncanny),
"anatomy_ok": true/false (false if any extra/missing/fused fingers, wrong limbs, broken proportions),
"text_artifacts": true/false (garbled letters/signs visible), "subject_center": [x, y] (0..1 of the main subject),
"issues": ["short notes"]}}"""


def judge(gem, jpg: bytes, shot: dict) -> dict:
    if gem is None:
        return {"available": False}
    try:
        r = gem.judge_image(jpg, JUDGE.format(beat=shot["beat"], prompt=shot["prompt"][:300]), purpose="cine_qc")
        r = r if isinstance(r, dict) else {}
        r["available"] = True
        return r
    except Exception as e:
        return {"available": False, "error": f"{type(e).__name__}: {str(e)[:160]}"}


def acceptable(q: dict, j: dict) -> bool:
    if not q["ok"]:
        return False
    if not j.get("available"):
        return True                         # AI баа жок — техникалык гана (отчетто белгиленет)
    return (int(j.get("score") or 0) >= 3 and j.get("matches") is not False and j.get("face_ok") is not False
            and j.get("anatomy_ok") is not False and not j.get("text_artifacts"))


def energy_center(frame: Path) -> list[float]:
    """Gemini жок болсо — деталдардын «салмак борбору» (zoom ошол жерге)."""
    import numpy as np

    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(frame), "-vf", "scale=192:108,format=gray", "-frames:v", "1",
                        "-f", "rawvideo", "-"], capture_output=True, timeout=60)
    g = np.frombuffer(r.stdout, dtype=np.uint8).reshape(108, 192).astype(float)
    e = np.abs(np.diff(g, axis=0))[:, :-1] + np.abs(np.diff(g, axis=1))[:-1, :]
    if e.sum() < 1:
        return [0.5, 0.5]
    ys, xs = np.mgrid[0:e.shape[0], 0:e.shape[1]]
    x, y = float((xs * e).sum() / e.sum() / e.shape[1]), float((ys * e).sum() / e.sum() / e.shape[0])
    return [round(0.5 + (x - 0.5) * 0.6, 3), round(0.5 + (y - 0.5) * 0.6, 3)]   # борборго жакындатылган


def make_music(path: Path, dur: float = DURATION) -> Path:
    """Оригиналдуу музыка (синтез, лицензиясыз): A-minor → C → F → E фортепиано-арпеджио (обертондор + өчүү),
    төмөн струна-пад, концерт залынын «тынчтыгы» (чыпкаланган ызы-чуу), акырында crescendo; реверб (aecho)."""
    chords = [[220.0, 261.63, 329.63, 440.0], [261.63, 329.63, 392.0, 523.25],
              [174.61, 220.0, 261.63, 349.23], [164.81, 207.65, 246.94, 329.63]]
    notes, t, k = [], 0.6, 0
    while t < dur - 1.5:
        ch = chords[int(t // 7.5) % 4]
        notes.append((round(t, 3), ch[k % 4] * (2 if k % 8 >= 4 else 1)))
        t += 0.62 if t < 20 else 0.46            # акырына жакын ыргак тыгызыраак (crescendo)
        k += 1
    terms = [f"(gte(t,{s})*exp(-2.6*(t-{s}))*(sin(2*PI*{f}*(t-{s}))+0.35*sin(4*PI*{f}*(t-{s}))))" for s, f in notes]
    piano = "0.16*(" + "+".join(terms) + ")"
    pad = ("0.05*(sin(2*PI*110*t)+0.7*sin(2*PI*164.81*t)+0.5*sin(2*PI*220*t))"
           f"*(0.6+0.4*t/{dur})")
    tmp = path.with_suffix(".expr.txt")
    tmp.write_text(f"{piano}+{pad}", encoding="utf-8")
    raw = path.with_suffix(".raw.wav")
    media.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"aevalsrc=exprs='{piano}+{pad}':d={dur}:s=48000",
               "-f", "lavfi", "-i", f"anoisesrc=d={dur}:c=pink:a=0.02:r=48000",
               "-filter_complex", "[1]lowpass=f=900,highpass=f=80[n];[0][n]amix=inputs=2:normalize=0,"
               "aecho=0.8:0.6:60|140:0.35|0.2,afade=t=in:d=1.2,"
               f"afade=t=out:st={dur - 2.5}:d=2.5,aformat=channel_layouts=stereo",
               "-ar", "48000", "-c:a", "pcm_s16le", str(raw)], "ffmpeg music")
    # эки өтүүчү loudnorm (linear) → −16 LUFS, TP −1.5; узундугу так dur
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af",
                        "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rfind("{"):m.rfind("}") + 1])
    media.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af",
               f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
               f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:"
               f"linear=true,aresample=48000,atrim=0:{dur},apad=whole_dur={dur}",
               "-ar", "48000", "-c:a", "pcm_s16le", str(path)], "ffmpeg loudnorm")
    raw.unlink(missing_ok=True)
    tmp.unlink(missing_ok=True)
    return path


def shot_frames(n: int, total: int = round(DURATION * 30), tr: int = round(TRANSITION * 30)) -> list[int]:
    """Ар кадрдын узундугу БҮТҮН кадр менен, суммасы так `total` болсун (локалдык QC: 3.7778 сек → 113 кадрга
    тегеректелип, 9×113 − 8×15 = 897 — акыркы 3 кадр кара калган). Калдык алгачкы кадрларга бөлүнөт."""
    need = total + (n - 1) * tr
    base, rem = divmod(need, n)
    return [base + (1 if i < rem else 0) for i in range(n)]


def final_qc(mp4: Path, shots: list[dict], out: Path) -> dict:
    qc: dict = {}
    v = rr.validate(mp4, DURATION, tol=0.02)
    v["frames"] = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                      "stream=nb_read_frames", "-of", "csv=p=0", str(mp4)],
                                     capture_output=True, text=True).stdout.strip() or 0)
    if v["frames"] != 900:
        v["problems"].append(f"{v['frames']} кадр (керек 900)")
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=display_aspect_ratio,sample_aspect_ratio,r_frame_rate,profile", "-of", "json",
                                   str(mp4)], capture_output=True, text=True).stdout)["streams"][0]
    v.update(dar=p.get("display_aspect_ratio"), sar=p.get("sample_aspect_ratio"), profile=p.get("profile"))
    if v["dar"] != "16:9":
        v["problems"].append(f"DAR {v['dar']}")
    qc["mp4"] = v
    an = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp4), "-vf",
                         "blackdetect=d=0.25:pix_th=0.08,freezedetect=n=0.0008:d=1.2,"
                         "select='gt(scene,0.22)',metadata=print:file=-", "-af", "ebur128=peak=true", "-f", "null", "-"],
                        capture_output=True, text=True)
    txt = an.stderr + an.stdout
    qc["black"] = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", txt)
    qc["freeze"] = re.findall(r"freeze_start: ([\d.]+)", txt)
    qc["scene_changes"] = [round(float(x), 2) for x in re.findall(r"pts_time:([\d.]+)", an.stdout)]
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", txt)
    peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", txt)
    qc["loudness"] = {"integrated_lufs": float(lufs[-1]) if lufs else None, "true_peak_dbfs": float(peak[-1]) if peak else None}
    # ар бир кадр өзүнчө (900): жарык жана кыймыл — кыска кара кадр (blackdetect кармабайт) жана катып калуу
    import numpy as np

    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", "scale=96:54,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True, timeout=300)
    a = np.frombuffer(r.stdout, dtype=np.uint8).reshape(-1, 54, 96).astype(float)
    lum = a.mean(axis=(1, 2))
    diff = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
    still_run, longest = 0, 0
    for d in diff:
        still_run = still_run + 1 if d < 0.15 else 0
        longest = max(longest, still_run)
    qc["per_frame"] = {"frames": int(len(lum)), "darkest": [[int(i), round(float(lum[i]), 1)] for i in np.argsort(lum)[:5]],
                       "black_frames": [int(i) for i in np.where(lum < 6)[0]], "longest_static_run": int(longest),
                       "mean_motion": round(float(diff.mean()), 3)}
    # ар кадрдын ортосу (акыркы видеодо)
    rows, t0 = [], 0.0
    for i, s in enumerate(shots):
        # rack-focus кадры бүдөмүк башталат — фокус келгенден кийин (75%) текшерилет
        mid = t0 + s["seconds"] * (0.75 if s.get("camera") == "rack-focus" else 0.5)
        fr = out / f"final_shot{i + 1}.jpg"
        media.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{mid:.2f}", "-i", str(mp4), "-frames:v", "1", str(fr)], "frame")
        rows.append({"shot": i + 1, "t": round(mid, 2), **quality(fr)})
        t0 += s["seconds"] - TRANSITION
    qc["shots"] = rows
    problems = list(v["problems"])
    problems += [f"кара экран {a}–{b} сек" for a, b in qc["black"]]
    problems += [f"катып калган кадр {x} сек" for x in qc["freeze"]]
    if qc["per_frame"]["black_frames"]:
        problems.append(f"кара кадрлар: {qc['per_frame']['black_frames'][:10]}")
    if qc["per_frame"]["longest_static_run"] >= 20:
        problems.append(f"кыймылсыз {qc['per_frame']['longest_static_run']} кадр катар")
    problems += [f"кадр {r['shot']}: {', '.join(r['problems'])}" for r in rows if not r["ok"]]
    if abs((v.get("vdur") or 0) - (v.get("adur") or 0)) > 0.02:
        problems.append("үн/видео узундугу айырмаланат")
    qc["problems"] = problems
    qc["ok"] = not problems
    return qc


def run(out: Path, log=print, drive=None, ledger=None, gem=None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    rep: dict = {"ok": False, "theme": TITLE, "shots": [], "errors": [], "judge": "gemini" if gem else "жок"}
    api_log = out / "api_log.jsonl"
    cf = CloudflareAI.from_env(max_images=2 * len(SHOTS), timeout=180.0)
    if cf is None:
        rep["errors"].append("CLOUDFLARE_API_TOKEN же CLOUDFLARE_ACCOUNT_ID жок")
        return rep
    tok = cf.verify_token()
    rep["token"] = {"ok": tok.get("ok"), "status": tok.get("status")}
    ledger = ledger or cb.LedgerStore(None, local=out / cb.LEDGER_NAME)
    budget = cb.Budget(ledger.load())
    est = cb.estimate_neurons(1024, 1024, ai.CF_STEPS)
    hard = cb.DAILY_LIMIT * (1 - cb.SAFETY_RESERVE)
    worst = 2 * len(SHOTS)                                # эң көп: ар кадрга 1 кайра аракет
    cap = int((hard - budget.used()) // est)
    rep["budget_before"] = {"day_used_estimate": round(budget.used(), 1), "capacity_images": cap, "worst_case_images": worst}
    log(f"☁️ Токен: {'✅ ' + str(tok.get('status')) if tok.get('ok') else '❌'}; журнал боюнча бүгүн {budget.used():.0f} neuron; "
        f"9 000 чегине чейин ~{cap} сүрөт; бул тестке эң көп {worst}")
    if cap < worst:
        rep["errors"].append(f"⛔ күнүмдүк чек: {cap} сүрөткө гана орун (керек ≤{worst}) — башталган жок")
        return rep
    spec = ci.input_spec(ci.model_schema(cf, ai.CF_MODEL))
    used_frames: list[dict] = []
    for k, shot in enumerate(SHOTS, 1):
        chosen = None
        for attempt in (1, 2):
            prompt = f"{shot['prompt']}, {LOOK}" + (", simpler composition, subject clearly separated from background"
                                                    if attempt == 2 else "")
            t_utc = datetime.now(timezone.utc)
            t0 = time.monotonic()
            try:
                img, _ = ci.generate(cf, ai.CF_MODEL, prompt, steps=ai.CF_STEPS, spec=spec, budget=budget, est=est)
                err = None
            except cb.BudgetExceeded as e:
                rep["errors"].append(f"⛔ {e}")
                img, err = None, "budget"
            except QuotaError as e:
                rep["errors"].append(f"⛔ Cloudflare акысыз лимит: {e}")
                img, err = None, "quota"
            except CloudflareError as e:
                img, err = None, str(e)[:200]
            resp = getattr(cf, "last_response", {}) or {}
            with api_log.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"shot": k, "attempt": attempt, "utc": t_utc.strftime("%Y-%m-%d %H:%M:%S"),
                                    "model": ai.CF_MODEL, "http": resp.get("http"), "content_type": resp.get("content_type"),
                                    "result_keys": resp.get("result_keys"), "usage": (resp.get("extra") or {}).get("usage"),
                                    "seconds": round(time.monotonic() - t0, 2), "bytes": len(img) if img else 0,
                                    "neurons_estimate": est if err not in ("budget",) else 0, "error": err},
                                   ensure_ascii=False) + "\n")
            if err in ("budget", "quota"):
                break
            if img is None:
                rep["errors"].append(f"❌ кадр {k} аракет {attempt}: {err}")
                continue
            raw = out / f"shot{k}_raw_{attempt}.jpg"
            raw.write_bytes(img)
            frame = out / f"shot{k}_1080_{attempt}.jpg"
            ai.to_frame(raw, frame)
            q = quality(frame)
            j = judge(gem, frame.read_bytes(), shot)
            ok = acceptable(q, j)
            row = {"shot": k, "beat": shot["beat"], "attempt": attempt, "camera": shot["camera"], "prompt": prompt,
                   "raw": raw.name, "frame": frame.name, "crop_y": ai.crop_y(raw, 1024, 1024), "quality": q,
                   "ai_review": j, "accepted": ok}
            rep["shots"].append(row)
            log(f"🖼 Кадр {k}.{attempt} ({shot['beat']}): жарык {q['brightness']}, ачыктык {q['sharpness']}; "
                f"AI: {j.get('score', '-') if j.get('available') else 'жок'}"
                f"{' бет ' + str(j.get('face_ok')) if j.get('available') else ''}"
                f"{' анатомия ' + str(j.get('anatomy_ok')) if j.get('available') else ''} → {'✅' if ok else '⚠️ ' + '; '.join(q['problems'] + (j.get('issues') or [])[:2])}")
            chosen = (frame, j, row)
            if ok:
                break
        if any(e.startswith("⛔") for e in rep["errors"]):
            break
        if chosen:
            frame, j, row = chosen
            row["used"] = True
            sc = j.get("subject_center") if j.get("available") else None
            focus = [float(sc[0]), float(sc[1])] if isinstance(sc, list) and len(sc) == 2 else energy_center(frame)
            used_frames.append({"frame": frame, "camera": shot["camera"], "focus": [min(0.8, max(0.2, focus[0])),
                                                                                     min(0.8, max(0.2, focus[1]))]})
    try:
        ledger.save(budget.to_json())
    except Exception as e:
        rep["errors"].append(f"⚠️ журнал сакталган жок ({type(e).__name__})")
    made = sum(1 for _ in api_log.open(encoding="utf-8")) if api_log.exists() else 0
    gen_ok = len(rep["shots"])
    rep["cost"] = {"requests": made, "images_generated": gen_ok, "neurons_estimate": round(gen_ok * est, 1),
                   "usd_if_paid": round(gen_ok * est / 1000 * ci.USD_PER_1K_NEURONS, 5), "usd_actual": 0.0,
                   "day_used_estimate_after": round(budget.used(), 1), "day_hard_limit": hard,
                   "source": "баалоо (жарыяланган баа, 57.6 neuron/сүрөт; Cloudflare жообунда neuron саны жок)"}
    if len(used_frames) < len(SHOTS):
        rep["errors"].append(f"❌ кадрлар толук эмес: {len(used_frames)}/{len(SHOTS)} — видео жасалган жок")
        return rep

    n = len(used_frames)
    frames_per = shot_frames(n)
    secs = frames_per[0] / 30
    pub = rr.tools_dir() / "public" / "_yta_cine"
    shutil.rmtree(pub, ignore_errors=True)
    pub.mkdir(parents=True)
    shots = []
    for i, u in enumerate(used_frames):
        shutil.copy2(u["frame"], pub / f"s{i}.jpg")
        shots.append({"src": f"_yta_cine/s{i}.jpg", "camera": u["camera"], "focus": u["focus"],
                      "seconds": frames_per[i] / 30})
    music = make_music(out / "music_30s.wav")
    props = {"seed": "before-the-stage", "shots": shots, "transitions": TRANSITIONS[:n - 1],
             "transitionSeconds": TRANSITION, "title": TITLE, "subtitle": SUBTITLE, "endCard": END, "accent": "#d9a441"}
    rep["remotion_props"] = props
    t0 = time.monotonic()
    try:
        raw_mp4 = rr.render("CineSequence", props, out / "remotion_raw.mp4", audio=music, log=log, timeout=1800)
        rep["remotion_seconds"] = round(time.monotonic() - t0, 1)
        final = rr.finish(raw_mp4, out / "before_the_stage_30s.mp4", audio=music)
    except Exception as e:
        rep["errors"].append(f"❌ Remotion/FFmpeg: {str(e)[:500]}")
        return rep
    finally:
        shutil.rmtree(pub, ignore_errors=True)
    rep["remotion_raw"] = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags=encoder,comment", "-of", "json",
         str(out / "remotion_raw.mp4")], capture_output=True, text=True).stdout).get("format")
    qc = final_qc(final, shots, out)
    rep["qc"] = qc
    media.run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-vf",
               "select='" + "+".join(f"eq(n\\,{sum(frames_per[:i]) - i * round(TRANSITION * 30) + frames_per[i] // 2})" for i in range(n))
               + "',scale=640:360,tile=3x3", "-frames:v", "1", str(out / "contact_sheet.jpg")], "sheet")
    v = qc["mp4"]
    log(f"🎬 MP4: {v.get('vdur')} сек видео / {v.get('adur')} сек үн, {v.get('frames')} кадр, {v.get('width')}×{v.get('height')} "
        f"DAR {v.get('dar')} {v.get('fps')} fps {v.get('vcodec')}/{v.get('acodec')}; LUFS {qc['loudness']['integrated_lufs']}; "
        f"кара экран {len(qc['black'])}, катып калуу {len(qc['freeze'])}, кадр алмашуу {len(qc['scene_changes'])} → "
        f"{'✅' if qc['ok'] else '❌ ' + '; '.join(qc['problems'])}")
    rep["ok"] = qc["ok"] and not any(e.startswith(("❌", "⛔")) for e in rep["errors"])
    (out / "qc.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1), encoding="utf-8")
    if drive is not None:
        try:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            fid = drive.ensure_path(*TEST_FOLDER, stamp)
            (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
            files = [final, out / "contact_sheet.jpg", out / "report.json", out / "qc.json", api_log,
                     out / "remotion_raw.render.log"] + [out / r["raw"] for r in rep["shots"]] + \
                    [out / r["frame"] for r in rep["shots"]]
            for f in files:
                if f.exists():
                    drive.upload_file(f, fid)
            rep["drive_folder"] = "/".join(TEST_FOLDER + (stamp,))
            log(f"✅ Drive: {rep['drive_folder']} ({len(files)} файл)")
        except Exception as e:
            rep["errors"].append(f"⚠️ Drive'га сакталган жок ({type(e).__name__}) — artifact'та бар")
    return rep


def main() -> int:
    out = Path(os.environ.get("CF_OUT", "cine_out"))
    drive = gem = None
    try:
        from .drive import DriveClient
        drive = DriveClient.from_env()
    except Exception as e:
        print(f"⚠️ Drive ачылган жок ({type(e).__name__})")
    key = os.environ.get("GOOGLE_API_KEY", "").strip()
    if key:
        from .config import Config
        from .gemini import Gemini
        gem = Gemini(key, text_models=list(Config.__dataclass_fields__["text_models"].default),
                     tts_models=[], log=print)
    ledger = cb.LedgerStore(drive, "YouTube_Auto", out / cb.LEDGER_NAME)
    rep = run(out, drive=drive, ledger=ledger, gem=gem)
    (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("remotion_props", "shots")}, ensure_ascii=False, indent=1)[:5000])
    for e in rep["errors"]:
        print(e)
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
