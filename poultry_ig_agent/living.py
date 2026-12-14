"""«Living» шаблону — статикалык сүрөттөрдү ЖАНДАНДЫРУУ (post["template"] = "living").

Veo/видео-AI жок (акысыз ачкычта жеткиликсиз), ошондуктан сүрөттүн ЧЫНЫГЫ тереңдик картасына (Depth Anything V2) негизделген
2.5D кыймыл + «жандуулук» эффекттери:
  • параллакс: камера акырын жылат (орбита), жакын нерселер көбүрөөк жылат — сүрөт 3D сезилет;
  • дем алуу: алдыңкы (жакын) нерсе (тоок) акырын көтөрүлүп-түшөт;
  • жарык: тереңдик боюнча жылуу «күн нуру» тилкеси сыдырылат; эң жарык жер (лампочка) жылтылдайт;
  • чаң/саман бөлүкчөлөрү (ар бири өз тереңдигинде, ар башка ылдамдыкта);
  • тик (cover) композиция: сүрөт толук туурасы менен, камера жогору-ылдый «тилт» кылат; төмөндө караңгы бөлүк: аталыш + кеңеш;
  • типографика: сары аталыш пилюлясы (оң-сол алмашып кирет), номер — кызыл тегерек (секирип чыгат), кеңеш — ак карта
    (төмөндөн чыгат), кеңештин сөздөрү дикторго жараша ак → сары маркер.
Тереңдик картасы жок болсо — fallback (борбордогу объект + ылдый жакыныраак), сапаты төмөнүрөөк.
Үн/музыка/кадр узундуктары — video.build'дики (абзац сайын TTS, кэш, ducking); бул модуль визуалды гана жасайт.
"""
import math
import os
import re
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
PH = 1260                                  # сүрөт аймагынын бийиктиги (y 0..PH); андан ылдый — караңгы бөлүк (кеңеш картасы y≈1300–1530: Instagram caption аймагынан жогору)
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
INK = (20, 16, 12)
BG = (22, 17, 13)
YEL = (255, 214, 0)
RED = (214, 32, 39)


def _font(size):
    return ImageFont.truetype(FB, size)


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_back(x):
    """Кичине ашып кетип кайтат (секирип чыгуу)."""
    x = min(max(x, 0.0), 1.0)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def wrap_lines(text, font, draw, max_w):
    out, cur = [], ""
    for w in text.split():
        nxt = (cur + " " + w).strip()
        if cur and draw.textlength(nxt, font=font) > max_w:
            out.append(cur); cur = w
        else:
            cur = nxt
    if cur:
        out.append(cur)
    return out


# ---------------- сүрөт + тереңдик ----------------
def load_layers(path, ph=None):
    """→ (rgb float32 HxWx3 PH+ pano, depth float32 0..1): сүрөт туурасы W, бийиктиги ≥ PH+overscan."""
    ph = ph or PH
    im = Image.open(path).convert("RGB")
    dp = path[:-4] + "_depth.png"
    s = W / im.width
    nh = max(int(round(im.height * s)), ph + 140)               # тилт үчүн запас
    if nh / im.height * im.width > W:                            # өтө кең сүрөт — бийиктикке ылайыкташтыр
        s = nh / im.height
    big = im.resize((int(round(im.width * s)), nh), Image.LANCZOS)
    if big.width > W:                                            # борбордон кес
        x0 = (big.width - W) // 2
        big = big.crop((x0, 0, x0 + W, nh))
    elif big.width < W:
        big = big.resize((W, nh), Image.LANCZOS)
    rgb = np.asarray(big).astype(np.float32)
    if os.path.exists(dp):
        d = Image.open(dp).convert("L").resize(big.size if big.width == W else (W, nh), Image.BICUBIC)
        depth = np.asarray(d).astype(np.float32) / 255.0
    else:
        ys, xs = np.mgrid[0:nh, 0:W].astype(np.float32)
        depth = np.clip(0.55 * ys / nh + 0.6 * np.exp(-(((xs - W / 2) / (0.3 * W)) ** 2 + ((ys - nh * 0.55) / (0.35 * nh)) ** 2)), 0, 1)
    import cv2
    depth = cv2.GaussianBlur(depth, (0, 0), 6)                  # жумшак — параллаксте «сынык» чек болбосун
    return rgb, depth


def grade(rgb):
    """Тунук, жандуу түс: контрастты бир аз көтөрөт, каныктыкты +18%, жарыкты +5% (мурунку нускада виньетка+жумшартуу сүрөттү боз кылган);
    виньетка жок. Кирүү/чыгуу float32 0..255."""
    import cv2
    x = np.clip(rgb / 255.0, 0, 1).astype(np.float32)
    x = np.clip((x - 0.5) * 1.07 + 0.5 + 0.03, 0, 1)
    hsv = cv2.cvtColor((x * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.18, 0, 255)
    x = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    soft = cv2.GaussianBlur(x, (0, 0), 1.0)                          # 4.5× чоңойтуунун калдыгын гана жумшартат (түс өчпөйт)
    x = 0.8 * x + 0.2 * soft
    return np.clip(x, 0, 255).astype(np.float32)


def render_photo(rgb, depth, t, dur, seed, bulb=None, ptcl=None):
    """t: 0..dur. Кайтарат PH×W×3 float32 кадр (параллакс + дем алуу + жарык)."""
    import cv2
    h, w = rgb.shape[:2]
    p = t / max(dur, 0.01)
    # камера: орбита (оң-сол), дольи (zoom in), тилт (жогорудан ылдый)
    phase = seed * 1.7
    ox = 22 * math.sin(2 * math.pi * (p * 0.5) + phase)                  # ± параллакс амплитудасы (px)
    zoom = 1.0 + 0.07 * p
    over = h - PH
    ty = over * (0.55 - 0.4 * p) if seed % 2 == 0 else over * (0.15 + 0.4 * p)
    # дем алуу (алдыңкы нерселер): dy = B·sin·depth^2
    breathe = 7.0 * math.sin(2 * math.pi * t / 3.2 + phase)
    gy, gx = np.mgrid[0:PH, 0:W].astype(np.float32)
    cy, cx = PH / 2, W / 2
    # зоомдон кийинки булак координаттары
    sx = (gx - cx) / zoom + cx
    sy = (gy - cy) / zoom + cy + ty
    d = cv2.remap(depth, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    shift = ox * (d - 0.45)                                                # жакын — көбүрөөк
    sx = sx - shift
    sy = sy - breathe * (d ** 2)
    out = cv2.remap(rgb, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # жарык тилкеси (жылуу «нур») — диагональ боюнча акырын сыдырылат, тереңдик боюнча жарыгыраак
    band = np.exp(-((gx + 0.55 * gy - (p * 1.9 - 0.45) * W * 1.2) / (0.22 * W)) ** 2)
    out = out + (band * (28 + 40 * d))[..., None] * np.array([1.0, 0.85, 0.55], np.float32)
    # лампочка/жарык булагы: жылтылдаган glow
    if bulb is not None:
        bx, by, br = bulb
        px, py = (bx - cx) * zoom + cx - 0.0, (by - ty - cy) * zoom + cy
        pulse = 0.55 + 0.45 * math.sin(2 * math.pi * t / 1.4) * (0.8 + 0.2 * math.sin(t * 13.0))
        g = np.exp(-(((gx - px) ** 2 + (gy - py) ** 2) / (2 * (br * 2.2) ** 2)))
        out = out + (g * 120 * pulse)[..., None] * np.array([1.0, 0.8, 0.4], np.float32)
    # бөлүкчөлөр
    if ptcl is not None:
        for (u, v, z, r, sp) in ptcl:
            x = (u * W + t * sp * 18 * (0.4 + z) + ox * (z - 0.45) * 1.6) % W
            y = (v * PH - t * sp * 26 * (0.4 + z)) % PH
            rr = int(r * (0.7 + z))
            if rr >= 1:
                a = 0.35 + 0.4 * z
                cv2.circle(out, (int(x), int(y)), rr, (255, 245, 225), -1, cv2.LINE_AA) if False else None
        # шарик чийүү (жылдам): бир катмарда
        layer = np.zeros((PH, W), np.float32)
        for (u, v, z, r, sp) in ptcl:
            x = (u * W + t * sp * 18 * (0.4 + z) + ox * (z - 0.45) * 1.6) % W
            y = (v * PH - t * sp * 26 * (0.4 + z)) % PH
            cv2.circle(layer, (int(x), int(y)), max(1, int(r * (0.7 + z))), 0.55 + 0.4 * z, -1, cv2.LINE_AA)
        layer = cv2.GaussianBlur(layer, (0, 0), 1.6)
        out = out + (layer * 120)[..., None]
    return np.clip(out, 0, 255)


# ---------------- типографика ----------------
def _pill(text, fill, fg, size, max_w):
    f = _font(size)
    d0 = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    lines = wrap_lines(text, f, d0, max_w)
    lh = int(size * 1.22)
    wd = int(max(d0.textlength(l, font=f) for l in lines)) + 64
    ht = lh * len(lines) + 36
    im = Image.new("RGBA", (wd + 10, ht + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 12, wd + 9, ht + 11), 40, fill=(0, 0, 0, 120))              # көлөкө
    d.rounded_rectangle((0, 0, wd, ht), 40, fill=fill)
    for i, l in enumerate(lines):
        tw = d.textlength(l, font=f)
        d.text(((wd - tw) / 2, 18 + i * lh), l, font=f, fill=fg)
    return im


def _badge(num, size=118):
    im = Image.new("RGBA", (size + 10, size + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((8, 10, size + 8, size + 10), fill=(0, 0, 0, 120))
    d.ellipse((0, 0, size, size), fill=RED, outline=(255, 255, 255), width=7)
    f = _font(int(size * 0.62))
    s = str(num)
    tw = d.textlength(s, font=f)
    d.text(((size - tw) / 2, size * 0.13), s, font=f, fill=(255, 255, 255))
    return im


def _advice_card(words, active, width=960, size=54):
    f = _font(size)
    d0 = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    # сөздөрдү сапка бөлүү
    space = d0.textlength(" ", font=f)
    lines, cur, cw = [], [], 0.0
    for i, w in enumerate(words):
        ww = d0.textlength(w, font=f)
        if cur and cw + space + ww > width - 150:
            lines.append(cur); cur, cw = [], 0.0
        x = cw + (space if cur else 0)
        cur.append((i, w, x, ww)); cw = x + ww
    if cur:
        lines.append(cur)
    lh = int(size * 1.3)
    ht = lh * len(lines) + 44
    im = Image.new("RGBA", (width + 12, ht + 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 14, width + 10, ht + 12), 36, fill=(0, 0, 0, 110))
    d.rounded_rectangle((0, 0, width, ht), 36, fill=(255, 255, 255))
    d.ellipse((26, 22, 26 + 66, 22 + 66), fill=(46, 160, 67))                                # ✓
    d.line((42, 56, 56, 70), fill=(255, 255, 255), width=9); d.line((54, 70, 78, 40), fill=(255, 255, 255), width=9)
    for li, ln in enumerate(lines):
        total = ln[-1][2] + ln[-1][3]
        x0 = 110 + (width - 140 - total) / 2
        y = 22 + li * lh
        for i, w, x, ww in ln:
            if i == active:
                d.rounded_rectangle((x0 + x - 10, y + 4, x0 + x + ww + 10, y + lh - 8), 14, fill=YEL)
            d.text((x0 + x, y + (lh - size) / 2 - 4), w, font=f, fill=INK)
    return im


def _tokens(text):
    out = []
    for t in text.split():
        if out and not re.search(r"\w", t):
            out[-1] += " " + t
        else:
            out.append(t)
    return out


# ---------------- негизги ----------------
def render(shots, cues, voice, music, out, work, ffmpeg_audio=None):
    """shots: [{file, duration, onscreen (аталыш), advice (кеңеш, милдеттүү эмес), num (1..9, милдеттүү эмес), seg, bulb: [x,y,r] (милдеттүү эмес)}].
    cues — субтитр бөлүктөрү [(a,b,text)] (кеңеш текстин үн менен шайкеш көрсөтүү үчүн колдонулат)."""
    import cv2
    os.makedirs(work, exist_ok=True)
    total = sum(float(s["duration"]) for s in shots)
    nfr = int(round(total * FPS))
    starts, t = [], 0.0
    for s in shots:
        starts.append(t); t += float(s["duration"])
    rng = np.random.default_rng(11)
    prep = []
    for i, s in enumerate(shots):
        rgb, depth = load_layers(s["file"])
        rgb = grade(rgb)
        ptcl = [(float(rng.random()), float(rng.random()), float(rng.random()), float(1.5 + 3 * rng.random()), float(0.6 + 1.4 * rng.random()))
                for _ in range(34)]
        title = _pill(s.get("onscreen", ""), YEL, INK, 62, 760) if s.get("onscreen") else None
        badge = _badge(s["num"]) if s.get("num") else None
        words = _tokens(s["advice"]) if s.get("advice") else None
        prep.append({"a": starts[i], "b": starts[i] + float(s["duration"]), "rgb": rgb, "depth": depth, "ptcl": ptcl, "title": title,
                     "badge": badge, "words": words, "dur": float(s["duration"]), "seed": i, "bulb": s.get("bulb"), "dir": 1 if i % 2 == 0 else -1})
    # кеңеш сөздөрүнүн убакыты: кеңеш = абзацтын акыркы сүйлөмү (диктор айткан сөздөр) → ушул кадрдын cue'ларынын акыркы N сөзү
    from .kinetic import word_times
    for P in prep:
        if P["words"]:
            cs = [(a, b, t) for a, b, t in cues if b > P["a"] + 0.05 and a < P["b"] - 0.05]
            allw = [w for _, _, ws in word_times(cs) for w in ws]
            n = len(P["words"])
            tail = allw[-n:] if len(allw) >= n else allw
            if len(tail) < n:                                   # cue жок/аз — кадрдын акыркы жарымына бирдей бөлүү
                a0, b0 = P["a"] + (P["b"] - P["a"]) * 0.4, P["b"] - 0.2
                tail = [("", a0 + (b0 - a0) * i / n, a0 + (b0 - a0) * (i + 1) / n) for i in range(n)]
            P["wt"] = [(w0, w1) for _, w0, w1 in tail]
    silent = os.path.join(work, "living_silent.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", silent],
                          stdin=subprocess.PIPE)
    base = np.zeros((H, W, 3), np.uint8); base[:] = BG
    card_cache = {}
    si = 0
    for fi in range(nfr):
        ts = fi / FPS
        while si < len(prep) - 1 and ts >= prep[si]["b"]:
            si += 1
        P = prep[si]
        lt = ts - P["a"]
        photo = render_photo(P["rgb"], P["depth"], lt, P["dur"], P["seed"], P["bulb"], P["ptcl"])
        # кирүү: кыска crossfade + «push» (фото бир аз чоң → нормалдуу)
        if lt < 0.25 and si > 0:
            k = lt / 0.25
            photo = photo * ease_out(k) + 0 * (1 - ease_out(k))
        canvas = base.copy()
        canvas[:PH] = photo.astype(np.uint8)
        # сүрөттүн ылдый чети: жумшак караңгылоо (караңгы бөлүккө өтүү)
        gr = np.linspace(0, 1, 260, dtype=np.float32)[:, None, None]
        seg = canvas[PH - 260:PH].astype(np.float32)
        canvas[PH - 260:PH] = (seg * (1 - gr) + np.array(BG, np.float32) * gr).astype(np.uint8)
        img = Image.fromarray(canvas)
        # аталыш пилюлясы (оң-сол алмашып кирет)
        if P["title"] is not None:
            e = ease_out(lt / 0.45)
            x = int((W - P["title"].width) / 2 + P["dir"] * (1 - e) * W * 0.9)
            img.paste(P["title"], (x, 150), P["title"])
        if P["badge"] is not None:
            e = ease_back((lt - 0.12) / 0.4) if lt > 0.12 else 0.0
            if e > 0:
                bw = max(2, int(P["badge"].width * e))
                bd = P["badge"].resize((bw, bw), Image.BILINEAR)
                img.paste(bd, (40 - (bw - P["badge"].width) // 2 + 6, 100 - (bw - P["badge"].width) // 2), bd)
        if P["words"]:
            active = -1
            for wi, (w0, w1) in enumerate(P["wt"]):
                if ts >= w0:
                    active = wi
            key = (si, active)
            if key not in card_cache:
                card_cache[key] = _advice_card(P["words"], active)
            card = card_cache[key]
            e = ease_out((lt - 0.2) / 0.5)
            y = int(PH + 50 + (1 - e) * 420)
            img.paste(card, ((W - card.width) // 2, y), card)
        ff.stdin.write(np.asarray(img).tobytes())
    ff.stdin.close(); ff.wait()
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", voice]
    if music:
        cmd += ["-stream_loop", "-1", "-i", music]
        fc = ("[1:a]aresample=44100,asplit=2[v][vs];[2:a]aresample=44100,volume=0.30[m0];"
              "[m0][vs]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=500[m];"
              "[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5[a]")
    else:
        fc = "[1:a]aresample=44100,loudnorm=I=-16:TP=-1.5[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "copy", "-c:a", "aac",
            "-b:a", "160k", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    return out
