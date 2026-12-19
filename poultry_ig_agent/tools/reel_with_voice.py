"""Колдонуучунун сүрөт коллажынан вертикалдуу (9:16) Reel + Gemini TTS диктору.

Сахналардын узактыгы диктордун ЧЫНЫГЫ узактыгына жараша бөлүнөт (текстин тамга санына пропорционал),
ошондуктан субтитр/баш жазуу үнгө болжол менен дал келет. Диктор: settings.json → voice (Charon warm, ConsistentTTS).

Колдонуу (репо тамырынан):
python -m poultry_ig_agent.tools.reel_with_voice --dir poultry_ig_agent/reels_user/tookkana_jyt --outdir out
"""
import argparse
import json
import os
import subprocess
import textwrap

from poultry_ig_agent import video

W, H, FPS = 1080, 1920, 30
LEAD, TAIL, FADE = 0.5, 0.9, 0.3
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def scene_durations(lines, audio_s, lead=LEAD, tail=TAIL):
    """Ар сахнанын узактыгы: тамга санына пропорционал; жалпысы = lead + audio + tail."""
    if not lines:
        raise ValueError("сахна жок")
    weights = [max(len(x), 1) for x in lines]
    tot = float(sum(weights))
    durs = [audio_s * w / tot for w in weights]
    durs[0] += lead
    durs[-1] += tail
    return durs


def _split_lines(draw, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _wrap_draw(draw, text, font, cx, y, maxw, fill, stroke=None, gap=18):
    lines = _split_lines(draw, text, font, maxw)
    for i, ln in enumerate(lines):
        tw = draw.textlength(ln, font=font)
        draw.text((cx - tw / 2, y + i * (font.size + gap)), ln, font=font, fill=fill,
                  stroke_width=stroke[0] if stroke else 0, stroke_fill=stroke[1] if stroke else None)


def _overlay(title, sub, color):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f1, f2 = ImageFont.truetype(BOLD, 74), ImageFont.truetype(BOLD, 52)
    n = len(_split_lines(d, title, f1, W - 160))
    d.rounded_rectangle((50, 190, W - 50, 190 + n * 92 + 56), 36, fill=tuple(color) + (235,))
    _wrap_draw(d, title, f1, W / 2, 218, W - 160, (255, 255, 255), (3, (0, 0, 0, 120)))
    nl = len(_split_lines(d, sub, f2, W - 150))
    d.rounded_rectangle((50, 1330, W - 50, 1330 + nl * 70 + 52), 30, fill=(0, 0, 0, 170))
    _wrap_draw(d, sub, f2, W / 2, 1354, W - 150, (255, 255, 255))
    return np.array(ov)


def render_silent(cfg, base_dir, durs, out_mp4):
    import cv2
    import numpy as np
    from PIL import Image
    collage = Image.open(os.path.join(base_dir, cfg["collage"])).convert("RGB")
    imgs = {int(k): collage.crop(tuple(b)) for k, b in cfg["crops"].items()}
    scenes = cfg["scenes"]
    total = sum(durs)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out_mp4],
        stdin=subprocess.PIPE)
    tcur = 0.0
    for sc, dur in zip(scenes, durs):
        img = imgs[sc["photo"]]
        s = H / img.height
        bg = img.resize((int(img.width * s), H), Image.LANCZOS)
        left = (bg.width - W) // 2
        bg = np.array(bg.crop((left, 0, left + W, H)).resize((W, H)))
        bg = (cv2.GaussianBlur(bg, (0, 0), 28) * 0.55).astype(np.uint8)
        big = 2.2   # чоң булак: z1 2.0га чейин курч калсын
        fg_big = np.array(img.resize((int(W * big), int(W * big * img.height / img.width)), Image.LANCZOS))
        fh, fw = fg_big.shape[:2]
        out_h = int(W * img.height / img.width)
        fg_y = (H - out_h) // 2 - 3
        ov = _overlay(sc["title"], sc["line"], sc["color"])
        ov_rgb, ov_a = ov[..., :3].astype(np.float32), ov[..., 3:4].astype(np.float32) / 255
        n = max(int(round(dur * FPS)), 2)
        fx, fy = sc["focus"]
        z0, z1 = sc.get("z0", 1.35), sc.get("z1", 1.35 * 1.18)   # демейки = мурунку көрүнүш
        for f in range(n):
            p = f / (n - 1)
            zoom = z0 + (z1 - z0) * p
            vw, vh = fw / zoom, fh / zoom   # zoom 1.0 = сүрөт толугу менен
            x0 = np.clip(fx * fw - vw / 2, 0, fw - vw)
            y0 = np.clip(fy * fh - vh / 2, 0, fh - vh)
            x0 = (fw - vw) / 2 * (1 - p) + x0 * p
            y0 = (fh - vh) / 2 * (1 - p) + y0 * p
            M = np.float32([[W / vw, 0, -x0 * W / vw], [0, out_h / vh, -y0 * out_h / vh]])
            frame = bg.copy()
            frame[fg_y:fg_y + out_h] = cv2.warpAffine(fg_big, M, (W, out_h), flags=cv2.INTER_LINEAR)
            t = f / FPS
            ta = ov_a * min(1.0, t / 0.4)
            frame = frame.astype(np.float32) * (1 - ta) + ov_rgb * ta
            if t < FADE or dur - t < FADE:
                frame *= 0.25 + 0.75 * max(0.0, min(1.0, t / FADE, (dur - t) / FADE))
            frame[1880:1892, :int(W * (tcur + t) / total)] = (255, 210, 40)
            proc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
        tcur += dur
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg видео жазылган жок")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="reel.json жана collage бар папка")
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    with open(os.path.join(a.dir, "reel.json"), encoding="utf-8") as fh:
        cfg = json.load(fh)
    name = cfg["name"]
    text = " ".join(s["line"] for s in cfg["scenes"])

    wav = os.path.join(a.outdir, "voice.wav")
    tts = video.tts_from_settings()
    tts.synth(text, wav)
    mp3 = os.path.join(a.outdir, "voice.mp3")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-ac", "1", "-b:a", "128k", mp3], check=True)
    audio_s = video.duration(wav)
    durs = scene_durations([s["line"] for s in cfg["scenes"]], audio_s)
    total = sum(durs)
    print(f"диктор {audio_s:.1f}с → видео {total:.1f}с; сахналар: {[round(d, 1) for d in durs]}")
    if total > 60:
        print("::warning::Reel 60 секунддан узун")

    silent = os.path.join(a.outdir, "silent.mp4")
    render_silent(cfg, a.dir, durs, silent)
    final = os.path.join(a.outdir, f"{name}.mp4")
    delay = int(LEAD * 1000)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a",
        "-af", f"adelay={delay}:all=1,loudnorm=I=-16:TP=-1.5:LRA=11,apad", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}", final], check=True)
    os.remove(silent)
    os.remove(wav)
    rep = {"name": name, "audio_s": round(audio_s, 2), "video_s": round(total, 2), "scene_s": [round(d, 2) for d in durs],
           "tts_model": getattr(tts, "last_model", None), "voice": getattr(tts, "voice", None),
           "style": getattr(tts, "style", None), "chars": len(text)}
    with open(os.path.join(a.outdir, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False))


if __name__ == "__main__":
    main()
