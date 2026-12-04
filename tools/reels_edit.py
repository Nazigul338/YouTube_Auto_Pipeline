"""Алмурут сатуу Reels'и (Instagram, 1080×1920, ~20 сек) — колдонуучунун өз видеосу жана сүрөттөрү.

Түзүлүшү: 0–2 сек HOOK (жакын кадр + чоң суроо) → тез алмашкан кадрлар (2–3 сек) + кыска жазуулар →
акыркы карточка (колдонуучунун «Алмурут сатылат» сүрөтү) + телефон номери менен чакырык.
Үн: колдонуучунун өз үнү (баштапкы видеонун үнү ТОЛУК, башынан аягына чейин кесилбейт) + ар кесүүдө синтезделген whoosh (лицензиясы таза).

    build(src_dir, out_dir) -> out_dir/alмurut_reels.mp4
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import sfx_synth  # noqa: E402

W, H, FPS = 1080, 1920, 30
PHONE = "0504292989"
AUDIO_START = 0.0   # колдонуучунун үнү БАШЫНАН АЯГЫНА ЧЕЙИН кесилбейт
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"]

# (түрү, булак, баштоо, узундук, жазуу)
PLAN = [
    ("vid", "video", 24.6, 2.0, None),                               # HOOK — жазуусу өзүнчө
    ("vid", "video", 3.3, 2.7, "Сап-сары, тандалган"),
    ("img", "motion_photo_857", 0, 2.5, "Яшик-яшиги менен"),
    ("vid", "video", 6.0, 3.0, "Сапатын өзүңүз көрүңүз"),
    ("img", "motion_photo_458", 0, 2.5, "Ар бири таза"),
    ("vid", "video", 9.0, 4.0, "Бардыгы ушундай"),
    ("vid", "video", 14.0, 4.0, "Яшик менен алсаңыз болот"),
    ("vid", "video", 18.0, 3.5, "Буйрутма кабыл алынат"),
    ("vid", "video", 21.5, 3.0, "Жакындан караңыз"),
    ("vid", "video", 26.6, 4.4, "Колго алып тандаңыз"),
    ("img", "lv_0_", 0, 2.0, "Азыр чалыңыз!"),
    ("end", "file_", 0, 4.4, None),   # узундугу үндүн аягына чейин автоматтык тууралат
]
HOOK = "МЫНДАЙ\nАЛМУРУТТУ\nКӨРДҮҢҮЗ БЕЛЕ?"
HOOK_DUR = 2.0


def dur_of(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          str(path)], capture_output=True, text=True).stdout.strip()
    return round(float(out or 0), 2)


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def font(size: int) -> ImageFont.FreeTypeFont:
    for f in FONTS:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    raise FileNotFoundError("калың шрифт табылган жок")


def text_png(path: Path, text: str, size: int, fill: str, box: str | None, y: int) -> Path:
    """Тунук фондо 1080×1920 жазуу (калың контур, керек болсо түстүү плашка)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lines = text.split("\n")
    while True:  # экранга батпаса шрифтти кичирейтебиз (четтен ≥60 px)
        f = font(size)
        sizes = [d.textbbox((0, 0), ln, font=f, stroke_width=8) for ln in lines]
        if max(b[2] - b[0] for b in sizes) <= W - 160 or size <= 40:
            break
        size -= 4
    lh = max(b[3] - b[1] for b in sizes) + 14
    tw = max(b[2] - b[0] for b in sizes)
    total = lh * len(lines)
    if box:
        pad = 34
        d.rounded_rectangle([(W - tw) / 2 - pad, y - pad, (W + tw) / 2 + pad, y + total + pad / 2],
                            radius=36, fill=box)
    for i, ln in enumerate(lines):
        b = sizes[i]
        x = (W - (b[2] - b[0])) / 2
        d.text((x, y + i * lh), ln, font=f, fill=fill, stroke_width=8, stroke_fill="black")
    img.save(path)
    return path


def find(src: Path, prefix: str, video: bool = False) -> Path:
    for p in sorted(src.iterdir()):
        if video and p.suffix.lower() in (".mp4", ".mov"):
            return p
        if not video and p.name.startswith(prefix) and p.suffix.lower() in (".jpg", ".jpeg", ".png"):
            return p
    raise FileNotFoundError(prefix)


def seg_video(src: Path, ss: float, dur: float, out: Path, zoom: float) -> None:
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
          f"scale=w='trunc({W}*(1+{zoom}*t/{dur})/2)*2':h=-2:eval=frame,crop={W}:{H},"
          f"fps={FPS},setsar=1,format=yuv420p")
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(ss), "-t", str(dur), "-i", str(src), "-vf", vf,
         "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out)])


def seg_image(src: Path, dur: float, out: Path, zoom: float) -> None:
    n = int(dur * FPS + 0.999)
    # Сүрөттү 9:16'га толтуруп кесүү, андан кийин жай жакындатуу (Ken Burns)
    vf = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
          f"zoompan=z='1+{zoom}*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},"
          "setsar=1,format=yuv420p")
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(src), "-vf", vf, "-frames:v", str(n),
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out)])


def build(src: Path, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / "_tmp"
    tmp.mkdir(exist_ok=True)
    video = find(src, "", video=True)

    # Видеонун узундугу = баштапкы үндүн толук узундугу (сөз кесилбейт)
    audio_dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                      "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip())
    plan = list(PLAN)
    rest = sum(x[3] for x in plan[:-1])
    plan[-1] = plan[-1][:3] + (max(3.0, audio_dur - AUDIO_START - rest),) + plan[-1][4:]

    parts, overlays, cuts, t = [], [], [], 0.0
    for i, (kind, key, ss, dur, cap) in enumerate(plan):
        p = tmp / f"p{i:02d}.mp4"
        if kind == "vid":
            seg_video(video, ss, dur, p, 0.10 if i == 0 else 0.05)
        else:
            seg_image(find(src, key), dur, p, 0.12 if kind == "img" else 0.06)
        parts.append(p)
        if cap:
            overlays.append((text_png(tmp / f"c{i:02d}.png", cap, 74, "white", "#E63B2Ecc", 330), t, t + dur))
        if i:
            cuts.append(t)
        t += dur
    total = t

    overlays.insert(0, (text_png(tmp / "hook.png", HOOK, 104, "#FFE14D", "#000000aa", 260), 0, HOOK_DUR))
    end_start = total - plan[-1][3]
    overlays.append((text_png(tmp / "cta.png", f"ЧАЛЫҢЫЗ:\n{PHONE}", 96, "white", "#1E8E3Ee6", 1430),
                     end_start + 0.4, total))

    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    joined = tmp / "joined.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])

    # whoosh ар кесүүдө (өзүбүз синтездейбиз — лицензия маселеси жок)
    wh = tmp / "whoosh.wav"
    sfx_synth.write_wav(wh, sfx_synth.whoosh(0.45, 0.3, 1, 7) * 0.5)

    # 1) Баштапкы үн өзүнчө WAV'га — толук, кесилбей (4K видео менен бир графта иштетилгенде
    #    үн 22 сек'те үзүлгөн: run #47344985265). Мындан ары үн жана видео өзүнчө жасалат.
    orig_wav = tmp / "orig.wav"
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(AUDIO_START), "-i", str(video), "-map", "0:a:0", "-vn",
         "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(orig_wav)])
    print("баштапкы үн:", dur_of(orig_wav), "сек", flush=True)

    # 2) Үн: баштапкы үн + акырын whoosh → mix.wav (узундугу баштапкы үнгө барабар)
    ain = ["-i", str(orig_wav)]
    for _ in cuts:
        ain += ["-i", str(wh)]
    amix = ["[0:a]volume=1.15[a0]"]
    labels = ["[a0]"]
    for j, c in enumerate(cuts):
        ms = int(max(c - 0.3, 0) * 1000)
        amix.append(f"[{1+j}:a]adelay={ms}|{ms},volume=0.3[w{j}]")
        labels.append(f"[w{j}]")
    amix.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,"
                f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    mix_wav = tmp / "mix.wav"
    run(["ffmpeg", "-y", "-v", "error", *ain, "-filter_complex", ";".join(amix), "-map", "[aout]",
         "-c:a", "pcm_s16le", str(mix_wav)])
    print("аралаштырылган үн:", dur_of(mix_wav), "сек", flush=True)

    # 3) Видео (үнсүз): кадрлар + жазуулар
    vin = ["-i", str(joined)]
    for png, _, _ in overlays:
        vin += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total:.2f}", "-i", str(png)]
    fc, last = [], "[0:v]"
    for k, (_, a0, b0) in enumerate(overlays):
        fc.append(f"[{1+k}:v]format=rgba,fade=t=in:st={a0}:d=0.15:alpha=1[o{k}]")
        nxt = f"[v{k}]"
        fc.append(f"{last}[o{k}]overlay=0:0:enable='between(t,{a0:.2f},{b0:.2f})'{nxt}")
        last = nxt
    fc.append(f"{last}fade=t=in:st=0:d=0.15:color=white[vout]")  # hook'тун башында ак жарк
    vid = tmp / "video_only.mp4"
    run(["ffmpeg", "-y", "-v", "error", *vin, "-filter_complex", ";".join(fc), "-map", "[vout]", "-an",
         "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-profile:v", "high",
         "-pix_fmt", "yuv420p", str(vid)])
    print("кадрлар бириктирилди:", dur_of(joined), "сек; видео:", dur_of(vid), "сек", flush=True)
    if dur_of(vid) < total - 0.3:
        raise SystemExit(f"Видео кыска чыкты: {dur_of(vid)} < {total:.2f}")

    # 4) Бириктирүү: видео көчүрүлөт, үн толук
    final = out_dir / "almurut_reels_TOLUK_UN.mp4"   # жаңы ат: Drive эски нускасын көрсөтпөсүн
    run(["ffmpeg", "-y", "-v", "error", "-i", str(vid), "-i", str(mix_wav), "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(final)])
    # Үндү текшерүү: даяр видеонун үнү баштапкы үн менен толук дал келиши керек
    def pcm(path: Path, ss: float = 0.0) -> np.ndarray:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", str(path), "-vn", "-ac", "1",
                              "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, "<i2").astype(float)
    a, b = pcm(video, AUDIO_START), pcm(final)
    n = min(len(a), len(b))
    corr = [float(np.corrcoef(a[i:i + 8000], b[i:i + 8000])[0, 1]) for i in range(0, n - 8000, 8000)]
    audio_check = {"orig_sec": round(len(a) / 8000, 2), "final_sec": round(len(b) / 8000, 2),
                   "min_corr_per_sec": round(min(corr), 3), "corr_per_sec": [round(c, 2) for c in corr]}
    print("ҮН ТЕКШЕРҮҮ:", audio_check, flush=True)
    if audio_check["final_sec"] < audio_check["orig_sec"] - 0.1 or min(corr) < 0.8:
        raise SystemExit(f"Үн кесилген же бузулган: {audio_check}")
    run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-vn", "-c:a", "aac", "-b:a", "64k",
         str(out_dir / "almurut_reels_UN_TEKSHERUU.m4a")])
    # Instagram'га жүктөөдөн мурун кароо үчүн кадрлар
    run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-vf", "fps=1,scale=216:-2,tile=7x3",
         "-frames:v", "1", str(out_dir / "almurut_reels_sheet.jpg")])
    (out_dir / "almurut_reels_info.json").write_text(json.dumps(
        {"duration": round(total, 2), "hook": HOOK, "plan": plan, "audio": "original, uncut", "audio_check": audio_check, "phone": PHONE}, ensure_ascii=False, indent=1))
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    return final


if __name__ == "__main__":
    print(build(Path(sys.argv[1]), Path(sys.argv[2])))
