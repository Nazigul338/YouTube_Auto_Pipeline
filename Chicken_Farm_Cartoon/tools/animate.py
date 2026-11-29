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
def cutout(path, box=None, rect=None, iters=6):
    """Фонду алып салуу — OpenCV GrabCut. FLUX «жашыл фон» деп сурасак да градиент/прожектор/«жер» тегиздиги
    берет, ошондуктан түс боюнча кесүү (chroma key) иштебейт (2026-11-29 текшерилди). rect = каарман турган аймак
    (rig.json'до көз менен белгиленет); андан сырткысы — так фон."""
    import cv2
    im = Image.open(path).convert("RGB")
    if box:
        im = im.crop(box)
    a = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    h, w = a.shape[:2]
    x0, y0, x1, y1 = rect or (int(w * 0.08), int(h * 0.04), int(w * 0.92), h - 1)
    mask = np.zeros((h, w), np.uint8)
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(a, mask, (x0, y0, x1 - x0, y1 - y0), bgd, fgd, iters, cv2.GC_INIT_WITH_RECT)
    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg)
    if n > 1:
        k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg = np.where(lab == k, 255, 0).astype(np.uint8)
    ff = fg.copy(); mk = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, mk, (0, 0), 255)
    fg = fg | cv2.bitwise_not(ff)                                   # ички тешиктер
    # жашыл фондун калдыгы (токтун таажысы/буттары тегерегинде): жашылы басымдуу пикселдер тунук болот
    rgb = np.asarray(im).astype(np.int16)
    gr = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    fg = np.where(gr > 18, 0, fg).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    alpha = Image.fromarray(fg).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    img = im.convert("RGBA"); img.putalpha(alpha)
    bb = alpha.point(lambda v: 255 if v > 20 else 0).getbbox()
    return img.crop(bb) if bb else img, (bb or (0, 0, w, h))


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
        self.img, bb = cutout(os.path.join(ROOT, rig["image"]), rig.get("crop"), rig.get("rect"))
        ox, oy = (rig.get("crop") or (0, 0))[:2]
        self.off = (ox + bb[0], oy + bb[1])                     # rig координаттарын cutout'ка которуу

    def _pt(self, p):
        return p[0] - self.off[0], p[1] - self.off[1]

    def frame(self, openness, blink, t):
        im = self.img.copy()
        m = self.rig.get("mouth")
        if m and openness > 0.04:
            if m.get("type") == "beak_side":
                # капталдан көрүнгөн тумшук: ылдыйкы тумшук «шарнир» (hinge) айланасында айланат
                hx, hy = self._pt((m["hinge"][0], m["hinge"][1])); tx, ty = self._pt((m["tip"][0], m["tip"][1]))
                hh = m["h"]
                box = (int(min(tx, hx) - 10), int(min(ty, hy) - 4), int(max(tx, hx) + 10), int(max(ty, hy) + hh + 6))
                low = im.crop(box)
                pm = Image.new("L", low.size, 0)
                ox_, oy_ = box[0], box[1]
                ImageDraw.Draw(pm).polygon([(tx - ox_ - 3, ty - oy_ - 1), (hx - ox_, hy - oy_ - 1), (hx - ox_ + 4, hy + hh - oy_),
                                            (tx - ox_ + 6, ty + hh * 0.55 - oy_)], fill=255)
                pm = pm.filter(ImageFilter.GaussianBlur(1.2))
                piece = Image.new("RGBA", low.size, (0, 0, 0, 0)); piece.paste(low, (0, 0), pm)
                ang = openness * m.get("max_deg", 24)
                rot = piece.rotate(ang, resample=Image.BICUBIC, center=(hx - ox_, hy - oy_))
                dr = ImageDraw.Draw(im)
                a_ = math.radians(ang); vx, vy = tx - hx, ty - hy
                rtx, rty = hx + vx * math.cos(a_) + vy * math.sin(a_), hy - vx * math.sin(a_) + vy * math.cos(a_)
                dr.polygon([(hx, hy - 2), (tx, ty - 2), (rtx, rty + 2), (hx, hy + hh * 0.7)], fill=tuple(m.get("inner", (95, 15, 25))) + (255,))
                im.alpha_composite(rot, (ox_, oy_))
            elif m.get("type") == "beak":
                cx, cy = self._pt((m["x"], m["y"])); mw, mh = m["w"], m["h"]; d = int(round(openness * mh))
                box = (int(cx - mw / 2), int(cy), int(cx + mw / 2), int(cy + mh * 1.3))
                low = im.crop(box)
                tm = Image.new("L", low.size, 0)                    # ылдыйкы тумшуктун үч бурчтугу гана жылат
                ImageDraw.Draw(tm).polygon([(0, 0), (low.size[0], 0), (low.size[0] / 2, mh * 1.25)], fill=255)
                tm = tm.filter(ImageFilter.GaussianBlur(1.5))
                piece = Image.new("RGBA", low.size, (0, 0, 0, 0)); piece.paste(low, (0, 0), tm)
                ImageDraw.Draw(im).polygon([(cx - mw * 0.42, cy), (cx + mw * 0.42, cy), (cx, cy + d + mh * 0.9)], fill=(110, 20, 30, 255))
                im.alpha_composite(piece, (box[0], box[1] + d))
            else:
                cx, cy = self._pt((m["x"], m["y"])); mw, mh = m["w"], m["h"]; d = int(round(openness * mh))
                jaw = int(mh * 2.4)
                box = (int(cx - mw * 1.1), int(cy - mh * 0.3), int(cx + mw * 1.1), int(cy + jaw))
                low = im.crop(box)
                mask = Image.new("L", low.size, 0)                  # жумшак четтүү эллипс — тигиш сызыгы көрүнбөйт
                ImageDraw.Draw(mask).ellipse((low.size[0] * 0.08, low.size[1] * 0.12, low.size[0] * 0.92, low.size[1] * 1.6), fill=255)
                mask = mask.filter(ImageFilter.GaussianBlur(10))
                dr = ImageDraw.Draw(im)
                dr.ellipse((cx - mw * 0.42, cy - mh * 0.10, cx + mw * 0.42, cy + d + mh * 0.25), fill=(70, 18, 22, 255))
                dr.ellipse((cx - mw * 0.22, cy + d * 0.5, cx + mw * 0.22, cy + d + mh * 0.2), fill=(185, 80, 90, 255))
                sh = low.copy(); im.paste(sh, (box[0], box[1] + int(d * 0.7)), mask)
        if blink and self.rig.get("eyes"):
            dr = ImageDraw.Draw(im)
            for e in self.rig["eyes"]:
                ex, ey = self._pt((e["x"], e["y"]))
                rx, ry = e.get("rx", e.get("r", 20)), e.get("ry", e.get("r", 20))
                sx, sy = int(ex), int(ey - ry * 1.9)
                col = im.getpixel((max(0, min(im.width - 1, sx)), max(0, min(im.height - 1, sy))))[:3] if "lid" not in e else tuple(e["lid"])
                dr.ellipse((ex - rx * 1.08, ey - ry * 1.25, ex + rx * 1.08, ey + ry * 1.15), fill=col + (255,))
                dr.arc((ex - rx, ey - ry * 0.6, ex + rx, ey + ry * 0.9), 15, 165, fill=(35, 25, 25, 255), width=4)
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


plan_sub_y = [330]   # субтитр жогоруда: каармандар экрандын ылдыйкы жарымында


def draw_sub(canvas, who, text):
    d = ImageDraw.Draw(canvas)
    f = ImageFont.truetype(FB, 58)
    lines = wrap(d, text, f, W - 160)
    lh, y0 = 74, plan_sub_y[0]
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
    lh, y0 = 82, 300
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
            src_ = bgs[bgk]; tw_, th_ = int(W * 1.25), int(H * 1.25)          # пропорцияны сактап «cover»
            k_ = max(tw_ / src_.width, th_ / src_.height)
            b = src_.resize((int(src_.width * k_) + 1, int(src_.height * k_) + 1), Image.LANCZOS)
            cx_ = int(b.width * shot.get("bg_cx", 0.5) - tw_ / 2); cx_ = max(0, min(b.width - tw_, cx_))
            b = b.crop((cx_, (b.height - th_) // 2, cx_ + tw_, (b.height - th_) // 2 + th_))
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
            d.rounded_rectangle(((W - tw) / 2 - 26, 110, (W + tw) / 2 + 26, 192), 20, fill=(200, 30, 30, 235))
            d.text(((W - tw) / 2, 120), shot["title"], font=f, fill="white")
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
