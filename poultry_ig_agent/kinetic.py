"""«Kinetic» монтаж шаблону — жарык редакциялык стиль (post["template"] = "kinetic").

Мурунку шаблондон (бүдөмүк фондогу карта + түстүү жазуу + ак субтитр) принципиалдуу айырмасы:
  • жарык крем фон; ар «себеп» (seg) өз акцент түсү менен, фондо чоң номер;
  • сүрөт — тегеректелген бурчтуу, кара алкактуу, көлөкөлүү РАМКА; ар кадрда капталдан сыдырылып кирет (easing + бир аз бурулуу);
  • сүрөт менен текст бир топ болуп вертикалда ортого коюлат (кадр сайын орду өзгөрөт);
  • ТЕКСТ — чоң, сөз-сөз «караоке»: айтылып жаткан сөз түстүү кутуга алынат (ак тамга), астыңкы ак субтитр жок;
  • стикер (onscreen) рамканын бурчунда бир аз кыйшайып турат; жогоруда жалпы прогресс сызыгы.
Үн/музыка/кадр узундуктары — video.build'дики (абзац сайын TTS, кэш, ducking); бул модуль визуалды гана жасайт.
"""
import math
import os
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG = (247, 241, 229)
INK = (22, 22, 26)
ACCENTS = [(255, 90, 54), (36, 99, 235), (22, 163, 74), (147, 51, 234), (217, 119, 6), (219, 39, 119)]
TEXT_W = 860
SAFE_TOP, SAFE_BOTTOM = 130, 1690          # Instagram интерфейси: жогоруда/төмөндө кабатталбасын


def _font(size):
    return ImageFont.truetype(FB, size)


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


# ---------------- сөз убакыттары ----------------
def _tokens(text):
    """Сөздөр; тыныш белгисинен гана турган токен («—») мурунку сөзгө жабышат (өзүнчө түстүү куту болуп калбасын)."""
    out = []
    for t in text.split():
        if out and not re.search(r"\w", t):
            out[-1] += " " + t
        else:
            out.append(t)
    return out


def rechunk(cues, max_words=4):
    """Узун субтитр бөлүктөрүн ≤max_words сөзгө бөлөт (текст чоң жана окулуучу болсун); убакыт тамга санына пропорционал."""
    from .video import _split_even
    out = []
    for a, b, text in cues:
        words = _tokens(text)
        if len(words) <= max_words:
            out.append((a, b, " ".join(words))); continue
        parts = _split_even(words, max_words)
        if any(len(pt) > max_words for pt in parts):               # үтүргө жакындоо чекти ашса — так тең бөлүү
            n = len(words); k = -(-n // max_words)
            edges = [round(i * n / k) for i in range(k + 1)]
            parts = [words[edges[i]:edges[i + 1]] for i in range(k)]
        lens = [sum(len(w) + 1 for w in pt) for pt in parts]
        tot, acc = sum(lens), 0
        for pt, ln in zip(parts, lens):
            out.append((a + (b - a) * acc / tot, a + (b - a) * (acc + ln) / tot, " ".join(pt))); acc += ln
    return out


def word_times(cues):
    """[(a, b, text)] → [(a, b, [(word, w_start, w_end)])]: сөздөр тамга санына пропорционал бөлүнөт."""
    out = []
    for a, b, text in cues:
        words = _tokens(text)
        if not words:
            continue
        w = [len(x) + 1 for x in words]
        tot, acc, ws = sum(w), 0.0, []
        for x, wi in zip(words, w):
            s0 = a + (b - a) * acc / tot
            acc += wi
            ws.append((x, s0, a + (b - a) * acc / tot))
        out.append((a, b, ws))
    return out


# ---------------- сүрөт рамкасы ----------------
def fit_frame(im, max_w=960, max_h=860, min_aspect=0.8):
    """Сүрөттү рамкага ыңгайлайт: өтө тик болсо жогору жагын сактап кесет (баш көрүнсүн). Кайтарат (сүрөт, w, h)."""
    im = im.convert("RGB")
    asp = im.width / im.height
    if asp < min_aspect:
        nh = int(im.width / min_aspect)
        top = int((im.height - nh) * 0.2)
        im = im.crop((0, top, im.width, top + nh))
        asp = im.width / im.height
    w = max_w
    h = int(w / asp)
    if h > max_h:
        h = max_h
        w = int(h * asp)
    return im, w - w % 2, h - h % 2


def _rounded_mask(size, r):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


# ---------------- текст ----------------
def layout_words(words, font, draw, max_w):
    """words → сап тизмеси: [[(index, word, x, w)]], ар сап өз ичинде ортого коюлган (x — сап башынан)."""
    space = draw.textlength(" ", font=font)
    lines, cur, cur_w = [], [], 0.0
    for i, wd in enumerate(words):
        ww = draw.textlength(wd, font=font)
        if cur and cur_w + space + ww > max_w:
            lines.append(cur); cur, cur_w = [], 0.0
        x = cur_w + (space if cur else 0)
        cur.append((i, wd, x, ww)); cur_w = x + ww
    if cur:
        lines.append(cur)
    return lines


def fit_text(words, draw, max_w=TEXT_W, sizes=(112, 104, 96, 88, 80, 72, 64, 56)):
    for s in sizes:
        f = _font(s)
        lines = layout_words(words, f, draw, max_w)
        if len(lines) <= 3 and all(ln[-1][2] + ln[-1][3] <= max_w for ln in lines):   # бир сөз да рамкадан чыкпасын
            return f, s, lines
    return f, s, lines


def text_layer(words, font, size, lines, active, accent, width=TEXT_W + 60):
    lh = int(size * 1.32)
    h = lh * len(lines) + 20
    im = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for li, ln in enumerate(lines):
        total = ln[-1][2] + ln[-1][3]
        x0 = (width - total) / 2
        y = 10 + li * lh
        for i, wd, x, ww in ln:
            if i == active:
                d.rounded_rectangle((x0 + x - 14, y + 4, x0 + x + ww + 14, y + lh - 6), 22, fill=accent)
                d.text((x0 + x, y + (lh - size) / 2 - 6), wd, font=font, fill=(255, 255, 255))
            else:
                d.text((x0 + x, y + (lh - size) / 2 - 6), wd, font=font, fill=INK)
    return im


def sticker(text, accent):
    f = _font(46)
    d0 = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    words = text.split()
    lines = layout_words(words, f, d0, 520)[:2]
    wmax = max(l[-1][2] + l[-1][3] for l in lines)
    lh = 60
    im = Image.new("RGBA", (int(wmax) + 56, lh * len(lines) + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, im.width - 1, im.height - 1), 26, fill=INK)                      # көлөкө эмес — кара пилюля
    d.rounded_rectangle((0, 0, im.width - 9, im.height - 9), 26, fill=accent, outline=INK, width=5)
    for li, ln in enumerate(lines):
        total = ln[-1][2] + ln[-1][3]
        for i, wd, x, ww in ln:
            d.text(((im.width - 9 - total) / 2 + x, 12 + li * lh), wd, font=f, fill=(255, 255, 255))
    return im.rotate(3, resample=Image.BICUBIC, expand=True)


def _bg_numeral(num, size=1100):
    f = _font(size)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tw = d.textlength(str(num), font=f)
    d.text((W - tw - 10, H - size * 1.05), str(num), font=f, fill=(0, 0, 0, 16))
    return im


# ---------------- негизги ----------------
def render(shots, cues, voice, music, out, work, ffmpeg_audio=None):
    """shots: [{file, duration, onscreen, seg}]; cues: [(a,b,text)] (субтитр бөлүктөрү, секунд). Видео+аудио → out."""
    os.makedirs(work, exist_ok=True)
    total = sum(float(s["duration"]) for s in shots)
    nfr = int(round(total * FPS))
    draw0 = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    wt = word_times(rechunk(cues))
    # --- кадр даярдоо
    starts, t = [], 0.0
    for s in shots:
        starts.append(t); t += float(s["duration"])
    seg_ids = sorted({s.get("seg", i) for i, s in enumerate(shots)})
    seg_num = {}
    for s in shots:
        m = re.match(r"\s*(\d+)\s*[.)]", s.get("onscreen", ""))
        if m:
            seg_num.setdefault(s.get("seg"), int(m.group(1)))
    prep = []
    for i, s in enumerate(shots):
        a0, b0 = starts[i], starts[i] + float(s["duration"])
        im, iw, ih = fit_frame(Image.open(s["file"]))
        big = im.resize((iw * 2, ih * 2), Image.LANCZOS)
        # текст үчүн орун: ушул кадрга тийген эң чоң cue
        th = 0
        for ca, cb, ws in wt:
            if cb > a0 and ca < b0:
                f, sz, lines = fit_text([w[0] for w in ws], draw0)
                th = max(th, int(sz * 1.32) * len(lines) + 20)
        bd = 8
        group = ih + 2 * bd + 70 + th
        y0 = SAFE_TOP + max(10, (SAFE_BOTTOM - SAFE_TOP - group) // 2)
        accent = ACCENTS[seg_ids.index(s.get("seg", i)) % len(ACCENTS)]
        bg = Image.new("RGB", (W, H), BG)
        if seg_num.get(s.get("seg")):
            num = _bg_numeral(seg_num[s.get("seg")])
            bg = Image.alpha_composite(bg.convert("RGBA"), num).convert("RGB")
        card_mask = _rounded_mask((iw, ih), 30)
        prep.append({"a": a0, "b": b0, "big": big, "iw": iw, "ih": ih, "bd": bd, "y0": y0, "th": th, "accent": accent,
                     "bg": bg, "mask": card_mask, "sticker": sticker(s.get("onscreen", ""), accent) if s.get("onscreen") else None,
                     "dir": 1 if i % 2 == 0 else -1})
    cache = {}

    def layer_for(ci, active, accent):
        key = (ci, active, accent)
        if key not in cache:
            ca, cb, ws = wt[ci]
            f, sz, lines = fit_text([w[0] for w in ws], draw0)
            cache[key] = text_layer([w[0] for w in ws], f, sz, lines, active, accent)
        return cache[key]

    silent = os.path.join(work, "kinetic_silent.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", silent],
                          stdin=subprocess.PIPE)
    si = 0
    for fi in range(nfr):
        ts = fi / FPS
        while si < len(prep) - 1 and ts >= prep[si]["b"]:
            si += 1
        P = prep[si]
        lt = ts - P["a"]
        p = min(1.0, lt / max(P["b"] - P["a"], 0.01))
        canvas = P["bg"].copy()
        d = ImageDraw.Draw(canvas)
        # прогресс сызыгы
        d.rounded_rectangle((60, 66, W - 60, 80), 7, fill=(215, 205, 185))
        fw = int((W - 120) * min(ts / total, 1.0))
        if fw > 14:
            d.rounded_rectangle((60, 66, 60 + fw, 80), 7, fill=P["accent"])
        # сүрөт рамкасы: zoom + кирүү анимациясы
        iw, ih, bd = P["iw"], P["ih"], P["bd"]
        z = 1.0 + 0.07 * p + (0.06 * (1 - ease_out(lt / 0.35)) if lt < 0.35 else 0)
        cw, chh = int(P["big"].width / z), int(P["big"].height / z)
        cx, cy = (P["big"].width - cw) // 2, int((P["big"].height - chh) * 0.35)
        view = P["big"].crop((cx, cy, cx + cw, cy + chh)).resize((iw, ih), Image.BILINEAR)
        card = Image.new("RGBA", (iw + 2 * bd, ih + 2 * bd), (0, 0, 0, 0))
        ImageDraw.Draw(card).rounded_rectangle((0, 0, iw + 2 * bd - 1, ih + 2 * bd - 1), 36, fill=INK)
        card.paste(view, (bd, bd), P["mask"])
        shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle((0, 0, card.width - 1, card.height - 1), 36, fill=P["accent"])
        e = ease_out(lt / 0.32)
        dx = int(P["dir"] * (1 - e) * W * 0.85)
        ang = P["dir"] * 5 * (1 - e)
        px = (W - card.width) // 2 + dx
        py = P["y0"]
        if ang != 0:
            shadow_r = shadow.rotate(ang, resample=Image.BILINEAR, expand=True)
            card_r = card.rotate(ang, resample=Image.BILINEAR, expand=True)
            ox, oy = (card_r.width - card.width) // 2, (card_r.height - card.height) // 2
            canvas.paste(shadow_r, (px - ox + 16, py - oy + 16), shadow_r)
            canvas.paste(card_r, (px - ox, py - oy), card_r)
        else:
            canvas.paste(shadow, (px + 16, py + 16), shadow)
            canvas.paste(card, (px, py), card)
        # стикер
        if P["sticker"] is not None and lt > 0.18:
            sk = P["sticker"]
            pop = ease_out((lt - 0.18) / 0.15)
            if pop < 1:
                sk = sk.resize((max(1, int(sk.width * (0.6 + 0.4 * pop))), max(1, int(sk.height * (0.6 + 0.4 * pop)))), Image.BILINEAR)
            canvas.paste(sk, (px + 14, py - sk.height // 2 - 6), sk)
        # караоке текст
        ci = None
        for k, (ca, cb, ws) in enumerate(wt):
            if ca - 0.04 <= ts:
                ci = k
            else:
                break
        if ci is not None:
            ca, cb, ws = wt[ci]
            active = -1
            if ts < cb + 0.05:
                for wi, (wd, w0, w1) in enumerate(ws):
                    if ts >= w0:
                        active = wi
            tl = layer_for(ci, active, P["accent"])
            dt = ts - ca
            if 0 <= dt < 0.14:
                f = 0.93 + 0.07 * ease_out(dt / 0.14)
                tl = tl.resize((int(tl.width * f), int(tl.height * f)), Image.BILINEAR)
            ty = P["y0"] + ih + 2 * bd + 70 + (P["th"] - tl.height) // 2
            canvas.paste(tl, ((W - tl.width) // 2, ty), tl)
        ff.stdin.write(canvas.tobytes())
    ff.stdin.close(); ff.wait()
    # --- аудио (assemble() менен бирдей: музыка диктор сүйлөгөндө акырындайт)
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
