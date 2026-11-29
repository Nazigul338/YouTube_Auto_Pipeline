"""60 сек ТОЛУК ИНТЕГРАЦИЯ ТЕСТ-ВИДЕО (TEST гана, 2026-11-29; production'го тийбейт, видео реестрине жазылбайт).

Бир видеодо бириктирилет: Cloudflare FLUX.1 schnell сүрөттөрү → Remotion `CineSequence` (камера, өтүүлөр, анимация) →
Gemini TTS диктору (MOTIVATION_TTS_API_KEY) → Whisper убакыттары → субтитр (ASS, FFmpeg күйгүзөт) → оригиналдуу музыка
(дикторго duck) → FFmpeg акыркы монтаж/үн (loudnorm −16 LUFS) → толук QC (1920×1080, 30 fps, так 60.000 сек, 1800 кадр).

Тартиби (квотаны коротпоо үчүн): 1) TTS (1 суроо) → 2) пландоо (убакыт/темп текшерилет; жараксыз болсо Cloudflare'ге
БАРБАЙТ) → 3) Cloudflare сүрөттөр → 4) Remotion → 5) аралаш үн → 6) FFmpeg акыркы → 7) QC → 8) Drive TEST.
Бекер лимиттер: Cloudflare күнүнө 9 000 neuron (партиядан мурун текшерилет), ≤2×кадр; акы төлөнүүчү эч нерсе жок.
Ачкыч маанилери эч жерге чыкпайт (кайтарылгыс из гана).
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
from datetime import datetime, timezone
from pathlib import Path

from . import ai_images as ai
from . import cf_budget as cb
from . import cf_images as ci
from . import media
from . import remotion_render as rr
from .cf_remotion_test import quality
from .cine_test import energy_center, make_music
from .cloudflare_ai import CloudflareAI, CloudflareError, QuotaError
from .stages import s4_subtitles as s4

TOTAL = 60.0
FPS = 30
FRAMES = 1800
TRANSITION = 0.5
LEAD = 0.7                 # сүйлөө башталганга чейин (сек)
VOICE_TARGET = 56.8        # диктордун узактыгы (темп оңдолгондон кийин)
TEMPO_RANGE = (0.88, 1.15)
MIN_SCENE, MAX_SCENE = 3.0, 5.0
TEST_FOLDER = ("YouTube_Auto_TEST", "Projects", "_full_test_60s")

LOOK = ("photorealistic cinematic documentary photograph, natural lighting, 35mm lens, realistic proportions, fine "
        "detail, subtle film grain, natural color grade, no text, no letters, no logo, no watermark")
# тема: «Тропа к рассвету» — түнкү тоого чыгуу; адамдар силуэт/артынан, колдор кадрдан сырт (FLUX манжаларды начар тартат)
SEGMENTS = [
    ("Глубокая ночь в горах. До вершины ещё очень далеко.", "pedestal-up",
     "vast mountain valley at deep blue night, stars above the ridgeline, a tiny warm headlamp light far up a "
     "winding trail, wide establishing shot"),
    ("Ты стоишь у подножия тропы и сомневаешься в себе.", "dolly-in",
     "lone hiker seen from behind at the foot of a mountain trail at night, headlamp beam on the path, light mist, "
     "medium-wide shot, arms at sides"),
    ("Склон кажется слишком крутым и бесконечно длинным.", "truck-right",
     "steep dark mountain slope rising above a trail under moonlight, low angle, dramatic scale, no people"),
    ("Но любой большой путь начинается всего с одного шага.", "rack-focus",
     "close-up of a hiking boot stepping onto a wet rocky mountain trail lit by a headlamp, shallow depth of "
     "field, no hands, no people visible except the boot"),
    ("Шаг, ещё шаг, и тропа под ногами оживает.", "dolly-out",
     "aerial view looking down on a tiny hiker silhouette on a zigzag switchback trail in blue pre-dawn light, "
     "wide shot"),
    ("Дыхание сбивается, ноги тяжелеют, но это нормально.", "parallax-orbit",
     "hiker seen from behind sitting on a rock resting, breath visible in cold air, blue dawn haze, medium shot, "
     "hands out of frame"),
    ("Усталость — не сигнал остановиться, а знак роста.", "truck-left",
     "dense pine forest in drifting fog at pre-dawn, cold blue light, faint shafts of light between the trunks, "
     "no people"),
    ("Туман поднимается и открывает перед тобой новую дорогу.", "dolly-in",
     "thick mist rising from a mountain valley, a narrow trail emerging through the clouds, soft cold light, wide "
     "shot, no people"),
    ("Оглянись: ты уже намного выше, чем был час назад.", "pedestal-up",
     "view from a high ridge down to a valley with small village lights far below at twilight, wide shot, no people"),
    ("Небо на востоке постепенно становится светлее.", "truck-right",
     "horizon glow before sunrise, deep indigo sky turning orange behind a jagged mountain ridgeline, wide shot"),
    ("Холодный ветер сменяется тёплым золотым светом.", "dolly-in",
     "first warm golden light touching rocky mountain peaks, alpenglow, long soft shadows, wide shot, no people"),
    ("Последний подъём самый тихий и самый честный.", "parallax-orbit",
     "hiker silhouette climbing the final rocky ridge against a glowing orange sky, seen from behind, wide shot, "
     "small figure"),
    ("Вершина награждает не за скорость, а за упорство.", "rack-focus",
     "stone cairn on a summit with the sunrise behind it, warm backlight, shallow depth of field, no people"),
    ("Солнце поднимается, и мир вдруг становится огромным.", "dolly-out",
     "sea of clouds below a mountain summit at sunrise, golden sun rising on the horizon, epic wide landscape, "
     "no people"),
    ("Не торопись. Просто сделай следующий шаг, и потом ещё один.", "dolly-in",
     "hiker silhouette seated on a summit seen from behind watching the sunrise over clouds, calm, wide shot, "
     "hands out of frame"),
]
TRANSITIONS = ["dissolve", "dissolve", "zoom", "dissolve", "dissolve", "leak", "dissolve",
               "dissolve", "zoom", "dissolve", "dissolve", "leak", "dissolve", "dissolve"]
SCRIPT = " ".join(s[0] for s in SEGMENTS)


def fp(v) -> str:
    return hashlib.sha256(str(v).encode()).hexdigest()[:8] if v else "жок"


# ------------------------------------------------------------------ таза функциялар (тесттелет)
def plan_cuts(cands: list[float], total: float = TOTAL, lo: float = MIN_SCENE, hi: float = MAX_SCENE) -> list[float]:
    """cands[i] = i-сахнанын жактоочу башталышы (cands[0]=0). → так башталыштар, ар сахна lo..hi, акыркы сахна total'га чейин."""
    n = len(cands)
    out = [0.0]
    for i in range(1, n):
        low = max(out[-1] + lo, total - (n - i) * hi)       # калган сахналар hi'ден ашып кетпеши үчүн
        high = min(out[-1] + hi, total - (n - i) * lo)      # калган сахналарга lo жетиши үчүн
        if low > high:
            low = high = (low + high) / 2
        out.append(min(max(cands[i], low), high))
    return out


def cut_frames(cuts: list[float], total_frames: int = FRAMES) -> list[int]:
    c = [round(t * FPS) for t in cuts] + [total_frames]
    c[0] = 0
    return c


def shot_lengths(c: list[int], tr: int = round(TRANSITION * FPS)) -> list[int]:
    """TransitionSeries: Σ(len) − (n−1)·tr = total. Ар сахна кийинкиси менен tr кадр жабылат (акыркысы жок)."""
    n = len(c) - 1
    return [(c[i + 1] - c[i]) + (tr if i < n - 1 else 0) for i in range(n)]


def ass_text(cues: list[dict], raw_words: list[str], font: str, lead: float) -> str:
    out = [s4.ASS_HEADER.format(font=font, size=64, margin=88)]
    for c in cues:
        text = " ".join(raw_words[i].replace("{", "(").replace("}", ")") for i in c["idx"])
        out.append(f"Dialogue: 0,{s4.ts_ass(c['start'] + lead)},{s4.ts_ass(c['end'] + lead)},Sub,,0,0,0,,"
                   r"{\fad(80,80)}" + text)
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ 1) TTS
def make_voice(out: Path, log) -> dict:
    key = os.environ.get("MOTIVATION_TTS_API_KEY", "").strip()
    if not key:
        raise RuntimeError("MOTIVATION_TTS_API_KEY жок")
    from .config import Config
    from .gemini import Gemini

    models = list(Config.__dataclass_fields__["tts_models"].default)
    g = Gemini(key, text_models=[], tts_models=models, log=log)
    t0 = time.monotonic()
    pcm, rate = g.tts(SCRIPT, voice="Algenib", style="calm, steady documentary narrator", variant=2, lang="Russian")
    raw = out / "voice_raw.wav"
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    dur = media.duration(raw)
    return {"key_secret": "MOTIVATION_TTS_API_KEY", "key_fp": fp(key), "model": g.usage[-1]["model"] if g.usage else None,
            "requests": g.requests, "seconds": round(time.monotonic() - t0, 1), "raw_file": raw.name,
            "raw_seconds": round(dur, 3), "words": len(SCRIPT.split()), "sample_rate": rate}


def fit_voice(out: Path, voice: dict) -> dict:
    """Темпти ±15% ичинде оңдоп, диктор VOICE_TARGET сек болсун (атэмпо: үн бийиктиги сакталат)."""
    raw = Path(out / voice["raw_file"])
    tempo = voice["raw_seconds"] / VOICE_TARGET
    voice["tempo"] = round(tempo, 4)
    if not TEMPO_RANGE[0] <= tempo <= TEMPO_RANGE[1]:
        voice["ok"] = False
        voice["problem"] = (f"диктор {voice['raw_seconds']} сек → керек {VOICE_TARGET} сек үчүн темп ×{tempo:.2f} "
                            f"(чек {TEMPO_RANGE}) — Cloudflare'ге барган жок")
        return voice
    dst = out / "voice.wav"
    media.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af", f"atempo={tempo:.5f}", "-ar", "48000", "-ac", "1",
               "-c:a", "pcm_s16le", str(dst)], "atempo")
    voice.update(ok=True, file=dst.name, seconds=round(media.duration(dst), 3))
    return voice


# ------------------------------------------------------------------ 2) Whisper → кесүүлөр жана субтитр
def timing_plan(out: Path, log) -> dict:
    from . import asr

    words = asr.transcribe(out / "voice.wav", "", "small", "ru")
    toks = s4.tokens_with_text(SCRIPT)
    norm = [t for t, _ in toks]
    raw_words = [r for _, r in toks]
    times, cov = s4.align(norm, words)
    # сегменттин биринчи сөзүнүн индекси
    first, k = [], 0
    for text, _, _ in SEGMENTS:
        first.append(k)
        k += len(s4.tokens_with_text(text))
    cands = [0.0] + [times[first[i]][0] + LEAD for i in range(1, len(SEGMENTS))]
    cuts = plan_cuts(cands)
    cues = s4.build_cues(raw_words, times)
    font = s4.pick_font("Montserrat")
    ass = out / "subtitles.ass"
    ass.write_text(ass_text(cues, raw_words, font, LEAD), encoding="utf-8")
    srt = [f"{i}\n{s4.ts_srt(c['start'] + LEAD)} --> {s4.ts_srt(c['end'] + LEAD)}\n"
           + " ".join(raw_words[j] for j in c["idx"]) + "\n" for i, c in enumerate(cues, 1)]
    (out / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")
    plan = {"coverage": round(cov, 4), "whisper_words": len(words), "font": font, "cues": len(cues),
            "voice_first_word": round(times[0][0] + LEAD, 3), "voice_last_word_end": round(times[-1][1] + LEAD, 3),
            "candidates": [round(x, 2) for x in cands], "cuts": [round(x, 2) for x in cuts],
            "scene_seconds": [round(b - a, 2) for a, b in zip(cuts, cuts[1:] + [TOTAL])],
            "word_times": [{"w": raw_words[i], "s": round(t[0] + LEAD, 3), "e": round(t[1] + LEAD, 3)}
                           for i, t in enumerate(times)]}
    plan["_cues"], plan["_times"], plan["_raw_words"] = cues, times, raw_words
    return plan


# ------------------------------------------------------------------ 3) Cloudflare
def generate_images(out: Path, rep: dict, log, ledger) -> list[dict] | None:
    cf = CloudflareAI.from_env(max_images=2 * len(SEGMENTS), timeout=180.0)
    if cf is None:
        rep["errors"].append("❌ CLOUDFLARE_API_TOKEN же CLOUDFLARE_ACCOUNT_ID жок")
        return None
    tok = cf.verify_token()
    rep["cloudflare"] = {"token_ok": tok.get("ok"), "token_status": tok.get("status"), "model": ai.CF_MODEL}
    budget = cb.Budget(ledger.load())
    est = cb.estimate_neurons(1024, 1024, ai.CF_STEPS)
    hard = cb.DAILY_LIMIT * (1 - cb.SAFETY_RESERVE)
    worst = 2 * len(SEGMENTS)
    cap = int((hard - budget.used()) // est)
    rep["cloudflare"].update(day_used_before=round(budget.used(), 1), capacity_images=cap, worst_case=worst,
                             neurons_per_image_estimate=round(est, 1))
    log(f"☁️ Cloudflare токен {'✅' if tok.get('ok') else '❌'}; бүгүн {budget.used():.0f} neuron колдонулган; "
        f"9 000 чегине чейин ~{cap} сүрөт; керек {len(SEGMENTS)} (эң көп {worst})")
    if cap < len(SEGMENTS):
        rep["errors"].append(f"⛔ Cloudflare күнүмдүк чек: {cap} сүрөткө гана орун (керек {len(SEGMENTS)})")
        return None
    spec = ci.input_spec(ci.model_schema(cf, ai.CF_MODEL))
    api_log = out / "api_log.jsonl"
    frames: list[dict] = []
    for k, (text, camera, prompt) in enumerate(SEGMENTS, 1):
        chosen = None
        for attempt in (1, 2):
            full = f"{prompt}, {LOOK}" + (", simpler composition" if attempt == 2 else "")
            t_utc = datetime.now(timezone.utc)
            t0 = time.monotonic()
            err = None
            img = None
            try:
                img, _ = ci.generate(cf, ai.CF_MODEL, full, steps=ai.CF_STEPS, spec=spec, budget=budget, est=est)
            except cb.BudgetExceeded as e:
                rep["errors"].append(f"⛔ {e}")
                err = "budget"
            except QuotaError as e:
                rep["errors"].append(f"⛔ Cloudflare акысыз лимит: {e}")
                err = "quota"
            except CloudflareError as e:
                err = str(e)[:200]
            resp = getattr(cf, "last_response", {}) or {}
            with api_log.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"shot": k, "attempt": attempt, "utc": t_utc.strftime("%Y-%m-%d %H:%M:%S"),
                                    "model": ai.CF_MODEL, "http": resp.get("http"), "content_type": resp.get("content_type"),
                                    "usage": (resp.get("extra") or {}).get("usage"), "seconds": round(time.monotonic() - t0, 2),
                                    "bytes": len(img) if img else 0, "error": err}, ensure_ascii=False) + "\n")
            if err in ("budget", "quota"):
                break
            if img is None:
                rep["errors"].append(f"❌ сүрөт {k}.{attempt}: {err}")
                continue
            raw = out / f"img{k:02d}_raw_{attempt}.jpg"
            raw.write_bytes(img)
            frame = out / f"img{k:02d}_1080_{attempt}.jpg"
            ai.to_frame(raw, frame)
            q = quality(frame)
            row = {"scene": k, "attempt": attempt, "camera": camera, "text": text, "prompt": full, "raw": raw.name,
                   "frame": frame.name, "quality": q, "accepted": q["ok"]}
            rep["images"].append(row)
            log(f"🖼 Сахна {k:02d}.{attempt}: жарык {q['brightness']}, ачыктык {q['sharpness']} → "
                f"{'✅' if q['ok'] else '⚠️ ' + '; '.join(q['problems'])}")
            chosen = (frame, row)
            if q["ok"]:
                break
        if any(e.startswith("⛔") for e in rep["errors"]):
            break
        if chosen:
            frame, row = chosen
            row["used"] = True
            fx, fy = energy_center(frame)
            frames.append({"frame": frame, "camera": camera, "focus": [min(0.8, max(0.2, fx)), min(0.8, max(0.2, fy))]})
    try:
        ledger.save(budget.to_json())
    except Exception as e:
        rep["errors"].append(f"⚠️ журнал сакталган жок ({type(e).__name__})")
    made = sum(1 for _ in api_log.open(encoding="utf-8")) if api_log.exists() else 0
    http_ok = sum(1 for line in api_log.open(encoding="utf-8") if '"http": 200' in line) if api_log.exists() else 0
    measured = 0.0
    if api_log.exists():
        for line in api_log.open(encoding="utf-8"):
            u = (json.loads(line).get("usage") or {})
            measured += float(u.get("neurons") or 0)
    rep["cloudflare"].update(requests=made, http_200=http_ok, images_used=len(frames),
                             neurons_measured=round(measured, 1), day_used_after=round(budget.used(), 1),
                             usd_actual=0.0)
    if len(frames) < len(SEGMENTS):
        rep["errors"].append(f"❌ сүрөттөр толук эмес: {len(frames)}/{len(SEGMENTS)}")
        return None
    return frames


# ------------------------------------------------------------------ 4) аралаш үн
def loudnorm_two_pass(src: Path, dst: Path, dur: float) -> dict:
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(src), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(m[m.rfind("{"):m.rfind("}") + 1])
    media.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af",
               f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
               f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,"
               f"aresample=48000,atrim=0:{dur},apad=whole_dur={dur}", "-ar", "48000", "-c:a", "pcm_s16le", str(dst)],
              "loudnorm")
    return {"input_lufs": j["input_i"], "input_tp": j["input_tp"]}


def mix_audio(out: Path) -> Path:
    music = make_music(out / "music_60s.wav", TOTAL)
    ms = int(LEAD * 1000)
    raw = out / "mix_raw.wav"
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(music), "-i", str(out / "voice.wav"), "-filter_complex",
           f"[1:a]aformat=channel_layouts=stereo,adelay={ms}|{ms},apad=whole_dur={TOTAL},atrim=0:{TOTAL},asplit=2[v1][v2];"
           "[0:a]volume=-13dB[m];[m][v2]sidechaincompress=threshold=0.04:ratio=6:attack=15:release=350[duck];"
           "[v1][duck]amix=inputs=2:normalize=0,aformat=channel_layouts=stereo",
           "-ar", "48000", "-c:a", "pcm_s16le", str(raw)]
    (out / "ffmpeg_mix_command.txt").write_text(" ".join(cmd) + "\n", encoding="utf-8")
    media.run(cmd, "ffmpeg mix")
    mix = out / "mix_60s.wav"
    loudnorm_two_pass(raw, mix, TOTAL)
    raw.unlink(missing_ok=True)
    return mix


# ------------------------------------------------------------------ 5) QC
def _frames_gray(mp4: Path):
    import numpy as np

    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", "scale=96:54,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True, timeout=600)
    return np.frombuffer(r.stdout, dtype=np.uint8).reshape(-1, 54, 96).astype(float)


def _grab(mp4: Path, t: float, dst: Path) -> Path:
    media.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4), "-frames:v", "1", str(dst)], "frame")
    return dst


def subtitle_check(out: Path, raw_mp4: Path, final: Path, plan: dict) -> dict:
    """Субтитр чындап күйгөнбү (финал vs субтитрсиз Remotion кадры, ылдыйкы тилке) жана үнгө дал келеби (финалдын
    ЧЫНЫГЫ аудиосу Whisper менен кайра окулат: ар сөздүн убактысы субтитрдики менен салыштырылат)."""
    import numpy as np

    from . import asr

    res: dict = {"cues": len(plan["_cues"])}
    cues = plan["_cues"]

    def band(p):
        a = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", "crop=1920:300:0:780,scale=480:75,format=gray",
                            "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True).stdout
        return np.frombuffer(a, dtype=np.uint8).reshape(75, 480).astype(float)

    on, off = [], []
    picks = cues[:: max(1, len(cues) // 8)][:8]
    for k, c in enumerate(picks):
        t = (c["start"] + c["end"]) / 2 + LEAD
        a, b = _grab(final, t, out / f"sub_on_{k}.jpg"), _grab(raw_mp4, t, out / f"sub_raw_{k}.jpg")
        on.append(round(float(np.abs(band(a) - band(b)).mean()), 2))
    gaps = [(cues[i]["end"] + LEAD + 0.03, cues[i + 1]["start"] + LEAD - 0.03) for i in range(len(cues) - 1)
            if cues[i + 1]["start"] - cues[i]["end"] > 0.25][:4]
    for k, (g0, g1) in enumerate(gaps):
        t = (g0 + g1) / 2
        a, b = _grab(final, t, out / f"sub_off_{k}.jpg"), _grab(raw_mp4, t, out / f"sub_rawoff_{k}.jpg")
        off.append(round(float(np.abs(band(a) - band(b)).mean()), 2))
    t = LEAD * 0.4                                                     # сүйлөөдөн мурун субтитр жок
    a, b = _grab(final, t, out / "sub_pre.jpg"), _grab(raw_mp4, t, out / "sub_prerow.jpg")
    off.append(round(float(np.abs(band(a) - band(b)).mean()), 2))
    res["pixel_diff_with_subtitle"], res["pixel_diff_without_subtitle"] = on, off
    res["visible_ok"] = bool(on) and min(on) > 1.0 and (not off or max(off) < 0.5)
    # финалдын аудиосу → Whisper
    wav = out / "final_audio_check.wav"
    media.run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
               str(wav)], "extract")
    words = asr.transcribe(wav, "", "small", "ru")
    norm = [t for t, _ in s4.tokens_with_text(SCRIPT)]
    times, cov = s4.align(norm, words)
    exp = plan["_times"]
    diffs = [abs((times[i][0]) - (exp[i][0] + LEAD)) for i in range(len(exp))]
    # субтитр cue'нун башталышы vs ошол cue'нун биринчи сөзүнүн ЧЫНЫГЫ (финал аудиодон) убактысы
    cue_off = [round(times[c["idx"][0]][0] - (c["start"] + LEAD), 3) for c in cues]
    res.update(final_audio_coverage=round(cov, 4), word_offset_median=round(float(np.median(diffs)), 3),
               word_offset_p90=round(float(np.percentile(diffs, 90)), 3), word_offset_max=round(float(max(diffs)), 3),
               cue_start_offset_median=round(float(np.median(cue_off)), 3),
               cue_start_offset_max_abs=round(float(max(abs(x) for x in cue_off)), 3))
    res["sync_ok"] = res["word_offset_median"] <= 0.15 and res["cue_start_offset_max_abs"] <= 0.45 and cov >= 0.85
    res["ok"] = res["visible_ok"] and res["sync_ok"]
    return res


def final_qc(final: Path, raw_mp4: Path, cuts: list[float], cut_f: list[int], plan: dict, out: Path) -> dict:
    import numpy as np

    qc: dict = {}
    v = rr.validate(final, TOTAL, tol=0.02)
    v["frames"] = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                      "stream=nb_read_frames", "-of", "csv=p=0", str(final)],
                                     capture_output=True, text=True).stdout.strip() or 0)
    if v["frames"] != FRAMES:
        v["problems"].append(f"{v['frames']} кадр (керек {FRAMES})")
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=display_aspect_ratio,sample_aspect_ratio,profile,pix_fmt", "-of", "json",
                                   str(final)], capture_output=True, text=True).stdout)["streams"][0]
    v.update(dar=p.get("display_aspect_ratio"), sar=p.get("sample_aspect_ratio"), profile=p.get("profile"))
    if v["dar"] != "16:9":
        v["problems"].append(f"DAR {v['dar']}")
    if abs((v.get("adur") or 0) - TOTAL) > 0.02:
        v["problems"].append(f"үн {v.get('adur')} сек (керек {TOTAL})")
    qc["mp4"] = v
    an = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(final), "-vf",
                         "blackdetect=d=0.25:pix_th=0.08,freezedetect=n=0.0008:d=1.2,select='gt(scene,0.22)',"
                         "metadata=print:file=-", "-af", "ebur128=peak=true,silencedetect=noise=-45dB:d=0.7",
                         "-f", "null", "-"], capture_output=True, text=True)
    txt = an.stderr + an.stdout
    qc["black"] = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", txt)
    qc["freeze"] = re.findall(r"freeze_start: ([\d.]+)", txt)
    qc["scene_changes"] = [round(float(x), 2) for x in re.findall(r"pts_time:([\d.]+)", an.stdout)]
    qc["silence"] = re.findall(r"silence_start: ([\d.]+)", txt)
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", txt)
    peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", txt)
    qc["loudness"] = {"integrated_lufs": float(lufs[-1]) if lufs else None, "true_peak_dbfs": float(peak[-1]) if peak else None}
    a = _frames_gray(final)
    lum = a.mean(axis=(1, 2))
    diff = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
    still, longest = 0, 0
    for d in diff:
        still = still + 1 if d < 0.15 else 0
        longest = max(longest, still)
    qc["per_frame"] = {"frames": int(len(lum)), "black_frames": [int(i) for i in np.where(lum < 6)[0]],
                       "longest_static_run": int(longest), "mean_motion": round(float(diff.mean()), 3),
                       "darkest": [[int(i), round(float(lum[i]), 1)] for i in np.argsort(lum)[:3]]}
    # ар сахнанын ортосу
    rows = []
    bounds = [c / FPS for c in cut_f]
    for i in range(len(bounds) - 1):
        mid = (bounds[i] + bounds[i + 1]) / 2
        fr = _grab(final, mid, out / f"final_scene{i + 1:02d}.jpg")
        rows.append({"scene": i + 1, "t": round(mid, 2), "seconds": round(bounds[i + 1] - bounds[i], 2), **quality(fr)})
    qc["scenes"] = rows
    # ар сахнадан мурунку/кийинки сүрөттөр бири-биринен айырмаланабы (dHash)
    def dh(p):
        g = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", "scale=9:8,format=gray", "-frames:v", "1",
                                          "-f", "rawvideo", "-"], capture_output=True).stdout, dtype=np.uint8).reshape(8, 9)
        return (g[:, 1:] > g[:, :-1]).flatten()
    hs = [dh(out / f"final_scene{i + 1:02d}.jpg") for i in range(len(rows))]
    qc["neighbour_hash_distance_min"] = int(min(int((hs[i] != hs[i + 1]).sum()) for i in range(len(hs) - 1)))
    qc["subtitles"] = subtitle_check(out, raw_mp4, final, plan)
    problems = list(v["problems"])
    problems += [f"кара экран {x}–{y} сек" for x, y in qc["black"]]
    problems += [f"катып калган кадр {x} сек" for x in qc["freeze"]]
    if qc["per_frame"]["black_frames"]:
        problems.append(f"кара кадрлар: {qc['per_frame']['black_frames'][:10]}")
    if qc["per_frame"]["longest_static_run"] >= 20:
        problems.append(f"кыймылсыз {qc['per_frame']['longest_static_run']} кадр катар")
    if qc["silence"]:
        problems.append(f"үнсүз бөлүк (<-45 dB, ≥0.7 сек): {qc['silence'][:5]}")
    problems += [f"сахна {r['scene']}: {', '.join(r['problems'])}" for r in rows if not r["ok"]]
    problems += [f"сахна {r['scene']}: {r['seconds']} сек (керек {MIN_SCENE}–{MAX_SCENE})" for r in rows
                 if not MIN_SCENE - 0.05 <= r["seconds"] <= MAX_SCENE + 0.05]
    lu = qc["loudness"]["integrated_lufs"]
    if lu is None or abs(lu - (-16)) > 1.5:
        problems.append(f"үн деңгээли {lu} LUFS (максат −16)")
    if qc["neighbour_hash_distance_min"] < 8:
        problems.append("кошуна сахналар өтө окшош")
    if not qc["subtitles"]["ok"]:
        problems.append("субтитр текшерүүсү өткөн жок")
    qc["problems"] = problems
    qc["ok"] = not problems
    return qc


# ------------------------------------------------------------------ жалпы агым
def run(out: Path, log=print, drive=None, ledger=None) -> dict:
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    rep: dict = {"ok": False, "theme": "Тропа к рассвету (60 сек интеграция тести)", "errors": [], "images": [],
                 "script": SCRIPT, "segments": len(SEGMENTS), "started_utc": datetime.now(timezone.utc).isoformat()[:19]}
    # 1) TTS
    try:
        voice = make_voice(out, log)
        voice = fit_voice(out, voice)
    except Exception as e:
        rep["errors"].append(f"❌ TTS: {type(e).__name__}: {str(e)[:300]}")
        return rep
    rep["voice"] = voice
    log(f"🎙 TTS: модель {voice.get('model')}, ачкыч {voice['key_secret']} (из {voice['key_fp']}), {voice['words']} сөз → "
        f"{voice['raw_seconds']} сек, темп ×{voice['tempo']}")
    if not voice.get("ok"):
        rep["errors"].append("⛔ " + voice["problem"])
        return rep
    # 2) убакыт пландоо
    try:
        plan = timing_plan(out, log)
    except Exception as e:
        rep["errors"].append(f"❌ Whisper/пландоо: {type(e).__name__}: {str(e)[:300]}")
        return rep
    rep["plan"] = {k: v for k, v in plan.items() if not k.startswith("_") and k != "word_times"}
    log(f"🗺 Whisper дал келүү {plan['coverage']:.0%}; сахна узактыгы {plan['scene_seconds']}")
    if plan["coverage"] < 0.9:
        rep["errors"].append(f"⛔ TTS текстти толук окуган жок ({plan['coverage']:.0%}) — Cloudflare'ге барган жок")
        return rep
    # 3) Cloudflare
    ledger = ledger or cb.LedgerStore(None, local=out / cb.LEDGER_NAME)
    frames = generate_images(out, rep, log, ledger)
    if frames is None:
        return rep
    # 4) Remotion
    cuts = plan["cuts"]
    cut_f = cut_frames(cuts)
    lens = shot_lengths(cut_f)
    assert sum(lens) - (len(lens) - 1) * round(TRANSITION * FPS) == FRAMES
    pub = rr.tools_dir() / "public" / "_yta_full"
    shutil.rmtree(pub, ignore_errors=True)
    pub.mkdir(parents=True)
    shots = []
    for i, u in enumerate(frames):
        shutil.copy2(u["frame"], pub / f"s{i}.jpg")
        shots.append({"src": f"_yta_full/s{i}.jpg", "camera": u["camera"], "focus": u["focus"], "seconds": lens[i] / FPS})
    props = {"seed": "full-integration-60s", "shots": shots, "transitions": TRANSITIONS[:len(shots) - 1],
             "transitionSeconds": TRANSITION, "title": "", "subtitle": "", "endCard": "", "accent": "#d9a441"}
    rep["remotion"] = {"composition": "CineSequence", "scenes": len(shots), "cameras": [s["camera"] for s in shots],
                       "transitions": props["transitions"], "frames_expected": FRAMES}
    raw_mp4 = out / "remotion_raw.mp4"
    t0 = time.monotonic()
    try:
        rr.render("CineSequence", props, raw_mp4, audio=None, log=log, timeout=3000)
        rep["remotion"]["render_seconds"] = round(time.monotonic() - t0, 1)
    except Exception as e:
        rep["errors"].append(f"❌ Remotion: {str(e)[:500]}")
        return rep
    finally:
        shutil.rmtree(pub, ignore_errors=True)
    rv = rr.validate(raw_mp4, TOTAL, tol=0.05, strict=False)
    rep["remotion"]["raw_probe"] = {k: rv.get(k) for k in ("width", "height", "fps", "vdur", "vcodec", "problems")}
    # 5) аралаш үн
    try:
        mix = mix_audio(out)
    except Exception as e:
        rep["errors"].append(f"❌ Үн аралаштыруу: {str(e)[:400]}")
        return rep
    # 6) FFmpeg акыркы (субтитр + үн)
    final = out / "full_test_60s.mp4"
    font = plan["font"]
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(raw_mp4), "-i", str(mix), "-map", "0:v:0", "-map", "1:a:0",
           "-vf", "ass=subtitles.ass,scale=1920:1080:flags=lanczos:out_range=tv,setsar=1,format=yuv420p",
           "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "18", "-r", str(FPS),
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", final.name]
    (out / "ffmpeg_final_command.txt").write_text("cd <out> && " + " ".join(cmd) + "\n", encoding="utf-8")
    r = subprocess.run(cmd, cwd=out, capture_output=True, text=True, timeout=1800)
    (out / "ffmpeg_final.log").write_text((r.stdout or "") + (r.stderr or ""), encoding="utf-8")
    if r.returncode != 0 or not final.exists():
        rep["errors"].append("❌ FFmpeg акыркы: " + (r.stderr or "")[-400:])
        return rep
    rep["ffmpeg_final"] = {"command_file": "ffmpeg_final_command.txt", "font": font, "size_mb": round(final.stat().st_size / 1e6, 1)}
    # 7) QC
    qc = final_qc(final, raw_mp4, cuts, cut_f, plan, out)
    rep["qc"] = qc
    media.run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-vf",
               "select='" + "+".join(f"eq(n\\,{(cut_f[i] + cut_f[i + 1]) // 2})" for i in range(len(cut_f) - 1)) +
               "',scale=480:270,tile=4x4", "-frames:v", "1", str(out / "contact_sheet.jpg")], "sheet")
    v = qc["mp4"]
    log(f"🎬 MP4: {v.get('vdur')} сек видео / {v.get('adur')} сек үн, {v.get('frames')} кадр, {v.get('width')}×{v.get('height')} "
        f"DAR {v.get('dar')} {v.get('fps')} fps {v.get('vcodec')}/{v.get('acodec')}; LUFS {qc['loudness']['integrated_lufs']}; "
        f"кара {len(qc['black'])}, катып {len(qc['freeze'])}, үнсүз {len(qc['silence'])}; субтитр "
        f"{'✅' if qc['subtitles']['ok'] else '❌'} → {'✅' if qc['ok'] else '❌ ' + '; '.join(qc['problems'])}")
    rep["ok"] = qc["ok"] and not any(e.startswith(("❌", "⛔")) for e in rep["errors"])
    (out / "qc.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1), encoding="utf-8")
    if drive is not None:
        try:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            fid = drive.ensure_path(*TEST_FOLDER, stamp)
            (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
            files = [final, out / "contact_sheet.jpg", out / "report.json", out / "qc.json", out / "api_log.jsonl",
                     out / "remotion_raw.render.log", out / "ffmpeg_final_command.txt", out / "ffmpeg_final.log",
                     out / "ffmpeg_mix_command.txt", out / "subtitles.ass", out / "subtitles.srt", out / "voice.wav"]
            files += [out / r["raw"] for r in rep["images"]] + [out / r["frame"] for r in rep["images"]]
            for f in files:
                if f.exists():
                    drive.upload_file(f, fid)
            rep["drive_folder"] = "/".join(TEST_FOLDER + (stamp,))
            log(f"✅ Drive: {rep['drive_folder']} ({len(files)} файл)")
        except Exception as e:
            rep["errors"].append(f"⚠️ Drive'га сакталган жок ({type(e).__name__}) — artifact'та бар")
    return rep


def main() -> int:
    out = Path(os.environ.get("FULL_OUT", "full_out"))
    drive = None
    try:
        from .drive import DriveClient
        drive = DriveClient.from_env()
    except Exception as e:
        print(f"⚠️ Drive ачылган жок ({type(e).__name__})")
    ledger = cb.LedgerStore(drive, "YouTube_Auto", out / cb.LEDGER_NAME)
    rep = run(out, drive=drive, ledger=ledger)
    (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    brief = {k: v for k, v in rep.items() if k not in ("images", "script")}
    brief.get("qc", {}).pop("scenes", None)
    print(json.dumps(brief, ensure_ascii=False, indent=1)[:9000])
    for e in rep["errors"]:
        print(e)
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
