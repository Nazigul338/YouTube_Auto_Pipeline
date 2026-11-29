"""Chicken_Farm_Cartoon — 2.5D «кукла» анимация + аудиого жараша ооз кыймылы (акысыз lip-sync) + монтаж.

Кирүү:  characters/rig.json (cutout, ооз/тумшук, көз чекиттери), scripts/<ep>.json, scenes/<ep>_shots.json, voice/<ep>/*.wav
Чыгуу:  final/<ep>.mp4 (1080x1920, 30 fps), subtitles/<ep>.srt, renders/<ep>_log.json

Lip-sync ыкмасы (чынчыл): Veo/акылуу lip-sync жок болгондуктан, ар кадрда үндүн катуулугунан (RMS) ооздун ачылышы
эсептелет: адамда — ылдыйкы жаак ылдый жылып, ооздун ичи (кара-кызыл эллипс) көрүнөт; тоокто — ылдыйкы тумшук ылдый
жылат. Мындан тышкары: көз ирмөө, дем алуу, сүйлөгөндө баш ийкөө, камера кыймылы, күлкүлүү үн эффекттери.
"""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(ROOT))
from poultry_ig_agent import music_gen  # noqa: E402  (окуу үчүн гана)
from poultry_ig_agent.tools import comedy_montage as cm  # noqa: E402  (sfx() гана колдонулат)

W, H, FPS, SR = 1080, 1920, 30, 48000
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TAG = {"farmer": ("АСАН-БАЙКЕ", (255, 255, 255), (30, 110, 60)),
       "boss_hen": ("КОЖОЮН ТООК", (25, 20, 0), (255, 205, 40)),
       "white_hen": ("АК ТООК", (20, 20, 60), (235, 240, 255))}


def run(cmd):
    subprocess.run(cmd, check=True)


# ---------------- кесүү (chroma key) ----------------
def cutout(path, box=None):
    im = Image.open(path).convert("RGB")
    if box:
        im = im.crop(box)
    a = np.asarray(im).astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = (g - np.maximum(r, b)).clip(0, 255)
    alpha = 255 - np.clip((green - 30) * 6, 0, 255)            # жумшак чек
    rgb = a.copy()
    spill = g > np.maximum(r, b)                                # жашыл чагылышты тазалоо
    rgb[..., 1] = np.where(spill, np.maximum(r, b), g)
    out = np.dstack([rgb.clip(0, 255), alpha]).astype(np.uint8)
    img = Image.fromarray(out, "RGBA")
    al = img.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    img.putalpha(al)
    bb = al.point(lambda v: 255 if v > 20 else 0).getbbox()
    return img.crop(bb) if bb else img, (bb or (0, 0, *img.size))


# ---------------- үн → ооздун ачылышы ----------------
def read_wav(path):
    with wave.open(path) as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(n), "<i2").astype(np.float32) / 32768
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    return x, sr


def mouth_curve(x, sr, fps=FPS):
    hop = sr // fps
    n = len(x) // hop + 1
    rms = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    db = 20 * np.log10(rms + 1e-9)
    o = np.clip((db + 42) / 24, 0, 1)                          # -42 dB → жабык, -18 dB → толук ачык
    o = np.convolve(o, [0.25, 0.5, 0.25], "same")             # жылмалоо
    # «тил-тил» эффект: үндүү учурда да бир аз термелүү (табигыйыраак)
    o = o * (0.8 + 0.2 * np.abs(np.sin(np.arange(n) * 1.7)))
    return o


# ---------------- каарман кадры (ооз + көз) ----------------
class Puppet:
    def __init__(self, cid, rig):
        self.cid, self.rig = cid, rig
        self.img, bb = cutout(os.path.join(ROOT, rig["image"]), rig.get("crop"))
        ox, oy = (rig.get("crop") or (0, 0))[:2]
        self.off = (ox + bb[0], oy + bb[1])                     # rig координаттарын cutout'ка которуу

    def _pt(self, p):
        return p[0] - self.off[0], p[1] - self.off[1]

    def frame(self, openness, blink, t):
        im = self.img.copy()
        m = self.rig.get("mouth")
        if m and openness > 0.04:
            cx, cy = self._pt((m["x"], m["y"]))
            mw, mh = m["w"], m["h"]
            d = int(round(openness * mh))
            if m.get("type") == "beak":
                # ылдыйкы тумшук: [cx-mw/2, cx+mw/2] x [cy, cy+mh*1.2] аймагы ылдый жылат
                box = (int(cx - mw / 2), int(cy), int(cx + mw / 2), int(cy + mh * 1.3))
                low = im.crop(box)
                dr = ImageDraw.Draw(im)
                dr.ellipse((cx - mw * 0.38, cy - mh * 0.12, cx + mw * 0.30, cy + d + mh * 0.15), fill=m.get("inner", (120, 20, 30, 255)))
                im.alpha_composite(low, (box[0], box[1] + d))
            else:
                jaw = int(mh * 2.2)
                box = (int(cx - mw), int(cy), int(cx + mw), int(cy + jaw))
                low = im.crop(box)
                mask = Image.new("L", low.size, 0)
                ImageDraw.Draw(mask).ellipse((0, -low.size[1], low.size[0], low.size[1]), fill=255)
                mask = mask.filter(ImageFilter.GaussianBlur(6))
                dr = ImageDraw.Draw(im)
                dr.ellipse((cx - mw * 0.45, cy - mh * 0.15, cx + mw * 0.45, cy + d + mh * 0.25), fill=m.get("inner", (70, 18, 22, 255)))
                dr.ellipse((cx - mw * 0.25, cy + d * 0.55, cx + mw * 0.25, cy + d + mh * 0.2), fill=(190, 80, 90, 255))  # тил
                im.paste(low, (box[0], box[1] + int(d * 0.6)), mask)
        if blink and self.rig.get("eyes"):
            dr = ImageDraw.Draw(im)
            for e in self.rig["eyes"]:
                ex, ey = self._pt((e["x"], e["y"]))
                col = tuple(e.get("lid", (240, 240, 240))) + (255,)
                dr.ellipse((ex - e["r"], ey - e["r"] * 1.05, ex + e["r"], ey + e["r"] * 1.05), fill=col)
                dr.line((ex - e["r"] * 0.9, ey + e["r"] * 0.2, ex + e["r"] * 0.9, ey + e["r"] * 0.2), fill=(40, 30, 30, 255), width=4)
        return im


# ---------------- текст ----------------
def wrap(d, text, font, maxw):
    out, cur = [], ""
    for w in text.split():
        nxt = (cur + " " + w).strip()
        if d.textlength(nxt, font=font) <= maxw:
            cur = nxt
        else:
            out.append(cur); cur = w
    out.append(cur)
    return out


def draw_sub(canvas, who, text):
    d = ImageDraw.Draw(canvas)
    f = ImageFont.truetype(FB, 58)
    lines = wrap(d, text, f, W - 160)
    lh, y0 = 74, 1440
    name, fg, bg = TAG[who]
    fs = ImageFont.truetype(FB, 38)
    tw = d.textlength(name, font=fs)
    d.rounded_rectangle((70, y0 - 76, 70 + tw + 44, y0 - 22), 14, fill=bg)
    d.text((92, y0 - 70), name, font=fs, fill=fg)
    d.rounded_rectangle((50, y0 - 12, W - 50, y0 - 12 + len(lines) * lh + 40), 26, fill=(0, 0, 0, 170))
    col = (255, 225, 80) if who != "farmer" else (255, 255, 255)
    for i, ln in enumerate(lines):
        w_ = d.textlength(ln, font=f)
        d.text(((W - w_) / 2, y0 + 8 + i * lh), ln, font=f, fill=col, stroke_width=3, stroke_fill="black")


def draw_final(canvas, text):
    d = ImageDraw.Draw(canvas)
    f = ImageFont.truetype(FB, 64)
    lines = wrap(d, text, f, W - 170)
    lh, y0 = 82, 1400
    d.rounded_rectangle((60, y0 - 30, W - 60, y0 - 30 + len(lines) * lh + 60), 30, fill=(200, 30, 30, 240))
    for i, ln in enumerate(lines):
        w_ = d.textlength(ln, font=f)
        d.text(((W - w_) / 2, y0 + i * lh), ln, font=f, fill="white", stroke_width=2, stroke_fill=(90, 0, 0))


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


# ---------------- негизги ----------------
def main(ep):
    rig = json.load(open(os.path.join(ROOT, "characters", "rig.json"), encoding="utf-8"))
    sc = json.load(open(os.path.join(ROOT, "scripts", f"{ep}.json"), encoding="utf-8"))
    plan = json.load(open(os.path.join(ROOT, "scenes", f"{ep}_shots.json"), encoding="utf-8"))
    work = os.path.join(ROOT, "renders", f"{ep}_work"); os.makedirs(work, exist_ok=True)
    puppets = {cid: Puppet(cid, r) for cid, r in rig["characters"].items()}
    bgs = {k: Image.open(os.path.join(ROOT, v)).convert("RGB") for k, v in rig["backgrounds"].items()}
    # 1) үндөр: убакыт тилкеси
    t, gap, events = plan.get("start", 0.25), plan.get("gap", 0.3), []
    for ln in sc["lines"]:
        src = os.path.join(ROOT, "voice", ep, f"{ln['id']}.wav")
        pitch = json.load(open(os.path.join(ROOT, "characters", "characters.json"), encoding="utf-8"))["characters"][ln["who"]]["voice"]["pitch"]
        out = os.path.join(work, f"{ln['id']}.wav")
        af = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
        if abs(pitch - 1) > 0.01:
            af += f",asetrate=24000*{pitch},aresample={SR},atempo={1 / pitch * 1.04:.4f}"
        else:
            af += f",aresample={SR}"
        run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", af + ",aformat=channel_layouts=stereo", out])
        x, sr = read_wav(out)
        d = len(x) / sr
        events.append({"id": ln["id"], "who": ln["who"], "text": ln["text"], "start": t, "end": t + d, "file": out,
                       "mouth": mouth_curve(x, sr)})
        t += d + gap
    total = t + plan.get("final_seconds", 2.8)
    nfr = int(math.ceil(total * FPS))
    # 2) кадр планы: ар фраза → бир кадр (shot), финал өзүнчө
    shot_of = {s["line"]: s for s in plan["shots"]}
    rng = np.random.default_rng(7)
    blink_at = {cid: set() for cid in puppets}
    for cid in puppets:
        tt = rng.uniform(0.5, 2.0)
        while tt < total:
            for k in range(3):
                blink_at[cid].add(int(tt * FPS) + k)
            tt += rng.uniform(2.4, 4.2)
    vid = os.path.join(work, "video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", vid],
                          stdin=subprocess.PIPE)
    cache_bg = {}
    for fi in range(nfr):
        ts = fi / FPS
        ev = next((e for e in events if e["start"] - 0.15 <= ts < e["end"] + gap), None)
        if ev is None:
            ev = events[0] if ts < events[0]["start"] else None
        shot = shot_of.get(ev["id"]) if ev else plan["final"]
        s0 = (ev["start"] - 0.15) if ev else events[-1]["end"] + gap
        s1 = (ev["end"] + gap) if ev else total
        p = min(1.0, max(0.0, (ts - s0) / max(0.01, s1 - s0)))
        # фон + камера (zoom/pan)
        bgk = shot["bg"]
        if bgk not in cache_bg:
            b = bgs[bgk].resize((int(W * 1.25), int(H * 1.25)), Image.LANCZOS)
            if shot.get("bg_blur"):
                b = b.filter(ImageFilter.GaussianBlur(shot["bg_blur"]))
            cache_bg[bgk + str(shot.get("bg_blur"))] = b
        b = cache_bg.get(bgk + str(shot.get("bg_blur"))) or cache_bg[bgk]
        cam = shot.get("cam", {"z0": 1.0, "z1": 1.06})
        z = cam["z0"] + (cam["z1"] - cam["z0"]) * (0.5 - 0.5 * math.cos(math.pi * p))
        cx = b.width / 2 + cam.get("px", 0) * p * 100
        cw, ch = W * 1.25 / z / 1.25 * 1.0, H / z
        cw = W / z
        box = (int(cx - cw / 2), int(b.height / 2 - ch / 2), int(cx + cw / 2), int(b.height / 2 + ch / 2))
        canvas = b.crop(box).resize((W, H), Image.BILINEAR).convert("RGBA")
        # каармандар
        for a in shot["actors"]:
            pup = puppets[a["id"]]
            talking = ev is not None and ev["who"] == a["id"]
            o = 0.0
            if talking:
                k = int((ts - ev["start"]) * FPS)
                o = float(ev["mouth"][k]) if 0 <= k < len(ev["mouth"]) else 0.0
            im = pup.frame(o, fi in blink_at[a["id"]], ts)
            sc_ = a["scale"] * z * (1 + 0.012 * math.sin(ts * 2.2 + hash(a["id"]) % 7))      # дем алуу
            # кирүү анимациясы (слайд/секирүү)
            ent = a.get("enter")
            dx = dy = 0.0
            if ent and ts - s0 < 0.45 and ev is not None:
                q = (ts - s0) / 0.45
                e_ = 1 - (1 - q) ** 3
                if ent == "left":
                    dx = -(1 - e_) * 700
                elif ent == "bottom":
                    dy = (1 - e_) * 700 - math.sin(q * math.pi) * 60
            bob = (8 * o * math.sin(ts * 18)) if talking else 0
            ang = (2.5 * o * math.sin(ts * 9)) if talking else 1.2 * math.sin(ts * 1.3 + 1)
            if a.get("shake") and ts - s0 < 0.5:
                dx += 10 * math.sin(ts * 70)
            iw, ih = int(im.width * sc_), int(im.height * sc_)
            img = im.resize((iw, ih), Image.LANCZOS).rotate(ang, resample=Image.BICUBIC, expand=True)
            x = int(a["x"] * W - img.width / 2 + dx + (a["x"] - 0.5) * (z - 1) * W)
            y = int(a["y"] * H - img.height + dy + bob)
            canvas.alpha_composite(img, (x, y)) if 0 <= x and 0 <= y and x + img.width <= W and y + img.height <= H \
                else canvas.paste(img, (x, y), img)
        if ev is not None and ts >= ev["start"] - 0.05:
            draw_sub(canvas, ev["who"], ev["text"])
        if ev is None:
            draw_final(canvas, sc["final_text"])
        if shot.get("title") and ts < 2.6:
            d = ImageDraw.Draw(canvas); f = ImageFont.truetype(FB, 54)
            tw = d.textlength(shot["title"], font=f)
            d.rounded_rectangle(((W - tw) / 2 - 26, 150, (W + tw) / 2 + 26, 232), 20, fill=(200, 30, 30, 235))
            d.text(((W - tw) / 2, 160), shot["title"], font=f, fill="white")
        ff.stdin.write(canvas.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    # 3) аудио: үндөр + эффекттер + күлкүлүү музыка
    sfx_ev = []
    for e in events:
        s = shot_of[e["id"]]
        if s.get("sfx"):
            sfx_ev.append((s["sfx"], max(0, e["start"] - 0.2)))
    sfx_ev.append(("ding", events[-1]["end"] + gap + 0.1))
    ins, filt, lab = [], [], []
    for i, e in enumerate(events):
        ins += ["-i", e["file"]]; ms = int(e["start"] * 1000)
        filt.append(f"[{i + 1}:a]adelay={ms}|{ms}[v{i}]"); lab.append(f"[v{i}]")
    n0 = len(events)
    for j, (kind, at) in enumerate(sfx_ev):
        pth = os.path.join(work, f"sfx_{kind}.wav")
        if not os.path.exists(pth):
            cm.sfx(kind, pth)
        ins += ["-i", pth]; ms = int(at * 1000)
        filt.append(f"[{n0 + j + 1}:a]volume=0.45,adelay={ms}|{ms}[f{j}]"); lab.append(f"[f{j}]")
    mp = os.path.join(work, "music.wav")
    minfo = music_gen.generate(mp, total + 0.5, f"chicken-cartoon-{ep}", "comedy")
    ins += ["-i", mp]; mi = n0 + len(sfx_ev) + 1
    filt.append(f"{''.join(lab[:n0])}amix=inputs={n0}:normalize=0,asplit[voice][vk0];[vk0]apad[vkey]")
    filt.append(f"{''.join(lab[n0:])}amix=inputs={len(sfx_ev)}:normalize=0[fx]")
    filt.append(f"[{mi}:a]aresample={SR},volume={plan.get('music_volume', 0.26)}[m];[m][vkey]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[md]")
    filt.append("[voice][fx][md]amix=inputs=3:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    os.makedirs(os.path.join(ROOT, "final"), exist_ok=True)
    out = os.path.join(ROOT, "final", f"{ep}.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", vid, *ins, "-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[a]",
         "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "8M", "-bufsize", "16M",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
    with open(os.path.join(ROOT, "subtitles", f"{ep}.srt"), "w", encoding="utf-8") as f:
        for i, e in enumerate(events, 1):
            f.write(f"{i}\n{srt_time(e['start'])} --> {srt_time(e['end'])}\n{e['text']}\n\n")
    json.dump({"total": total, "events": [{k: v for k, v in e.items() if k not in ("file", "mouth")} for e in events],
               "music": minfo, "sfx": sfx_ev}, open(os.path.join(ROOT, "renders", f"{ep}_log.json"), "w"), ensure_ascii=False, indent=2)
    print(out, round(total, 2))


if __name__ == "__main__":
    main(sys.argv[1])
