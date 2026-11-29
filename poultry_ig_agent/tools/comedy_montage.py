"""Күлкүлүү диалог Reels монтажы (Reels №10 үчүн жазылган, башка диалог видеолорго да ылайык).
Кирүү: <папка>/comedy.json + audio/<id>.wav (comedy_assets.py жараткан) + montage.json (кадр планы).
Чыгуу: <папка>/<output_name>.mp4 (1080x1920, 30 fps).

Стиль: бүдөмүк фон + чоң сүрөт, жай чоңоюу; «crash zoom» + титирөө (shock кадрлары); ким сүйлөп жатканы
тамгасы (ФЕРМЕР / ТООК) жана чоң субтитр; өзүбүз жараткан үн эффекттери (boing, whoosh, sting, ding);
тооктун үнү бийигирээк (pitch up) — мультфильм эффекти; фондук музыка — music_gen (өз чыгармабыз).
"""
import json
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(HERE))
from poultry_ig_agent import music_gen  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 48000
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SPEAKER = {"farmer": ("ФЕРМЕР", (255, 255, 255), (30, 110, 60)), "hen": ("ТООК", (25, 20, 0), (255, 205, 40))}


def run(cmd):
    subprocess.run(cmd, check=True)


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]))


# ---------- үн эффекттери (өзүбүз жаратабыз — лицензия маселеси жок) ----------
def _write(path, x):
    x = np.clip(x, -1, 1)
    st = np.stack([x, x], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype("<i2").tobytes())


def sfx(kind, path):
    t = np.arange(int(SR * {"boing": 0.6, "whoosh": 0.45, "sting": 0.9, "ding": 1.2, "pop": 0.12}[kind])) / SR
    if kind == "boing":     # пружина: жыштыгы термелип төмөндөйт
        f = 180 + 260 * np.exp(-t * 6) * (1 + 0.35 * np.sin(2 * np.pi * 14 * t))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5) * 0.6
    elif kind == "whoosh":  # шамал: фильтрленген ызы-чуу
        n = np.random.default_rng(1).normal(0, 1, len(t))
        k = np.hanning(len(t))
        x = np.convolve(n, np.ones(30) / 30, "same") * k * 0.9
    elif kind == "sting":   # драма «дун-дун»
        x = np.zeros(len(t))
        for st0, f0 in ((0.0, 110), (0.35, 92)):
            m = t >= st0
            tt = t[m] - st0
            x[m] += (np.sin(2 * np.pi * f0 * tt) + 0.5 * np.sin(2 * np.pi * f0 * 2 * tt) + 0.3 * np.sin(2 * np.pi * f0 * 3 * tt)) * np.exp(-tt * 3) * 0.45
    elif kind == "ding":    # коңгуроо
        x = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((1320, 0.5), (2640, 0.2), (3960, 0.1))) * np.exp(-t * 3.5)
    else:                   # pop — текст чыкканда
        x = np.sin(2 * np.pi * (900 - 3000 * t) * t) * np.exp(-t * 40) * 0.5
    _write(path, x)


# ---------- текст катмарлары (PIL → PNG, ffmpeg overlay) ----------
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


def text_layer(path, speaker=None, sub=None, title=None, final=None):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if title:
        f = ImageFont.truetype(FB, 52)
        lines = wrap(d, title, f, W - 160)
        y = 150
        for ln in lines:
            tw = d.textlength(ln, font=f)
            d.rounded_rectangle(((W - tw) / 2 - 24, y - 12, (W + tw) / 2 + 24, y + 66), 18, fill=(200, 30, 30, 235))
            d.text(((W - tw) / 2, y), ln, font=f, fill="white")
            y += 84
    if sub:
        f = ImageFont.truetype(FB, 60)
        lines = wrap(d, sub, f, W - 150)
        lh = 76
        y0 = 1330
        if speaker:
            name, fg, bg = SPEAKER[speaker]
            fs = ImageFont.truetype(FB, 40)
            tw = d.textlength(name, font=fs)
            d.rounded_rectangle((70, y0 - 78, 70 + tw + 44, y0 - 22), 14, fill=bg + (245,))
            d.text((92, y0 - 72), name, font=fs, fill=fg)
        box_h = len(lines) * lh + 40
        d.rounded_rectangle((50, y0 - 12, W - 50, y0 - 12 + box_h), 26, fill=(0, 0, 0, 175))
        col = (255, 225, 80) if speaker == "hen" else (255, 255, 255)
        for i, ln in enumerate(lines):
            tw = d.textlength(ln, font=f)
            d.text(((W - tw) / 2, y0 + 8 + i * lh), ln, font=f, fill=col, stroke_width=3, stroke_fill="black")
    if final:
        f = ImageFont.truetype(FB, 66)
        lines = wrap(d, final, f, W - 170)
        lh = 84
        y0 = 1250
        d.rounded_rectangle((60, y0 - 30, W - 60, y0 - 30 + len(lines) * lh + 60), 30, fill=(200, 30, 30, 240))
        for i, ln in enumerate(lines):
            tw = d.textlength(ln, font=f)
            d.text(((W - tw) / 2, y0 + i * lh), ln, font=f, fill="white", stroke_width=2, stroke_fill=(90, 0, 0))
    im.save(path)


# ---------- бир кадр ----------
def shot_clip(src, seconds, out, overlay, effect="slow", is_video=False, tmp="."):
    """src: сүрөт же видео. effect: slow (жай чоңоюу) | crash (тез жакындап, титирейт) | pan."""
    n = max(1, int(round(seconds * FPS)))
    if is_video:
        inp = ["-stream_loop", "-1", "-t", f"{seconds:.3f}", "-i", src]
        base = "[0:v]fps=30,setpts=PTS-STARTPTS"
    else:
        big = os.path.join(tmp, os.path.basename(out) + ".src.png")
        im = Image.open(src).convert("RGB")
        s = max(1600 / im.width, 1)        # жогорураак чечим — zoompan үчүн
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
        im.save(big)
        inp = ["-loop", "1", "-t", f"{seconds:.3f}", "-i", big]
        base = "[0:v]fps=30"
    if effect == "crash":
        z = f"if(lt(on,6),1.35-0.05*on,1.05+0.0008*on)"
        shake = "x='iw/2-(iw/zoom/2)+if(lt(on,14),12*sin(on*2.1),0)':y='ih/2-(ih/zoom/2)+if(lt(on,14),9*cos(on*2.7),0)'"
    elif effect == "pan":
        z = "1.12"
        shake = f"x='(iw-iw/zoom)*on/{n}':y='ih/2-(ih/zoom/2)'"
    else:
        z = f"1.0+0.10*on/{n}"
        shake = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    fg_w = W
    fc = (f"{base},split[a][b];"
          f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=28:3,eq=brightness=-0.25:saturation=1.1[bg];"
          f"[b]scale={fg_w}:-2,zoompan=z='{z}':{shake}:d=1:s={fg_w}x{{FGH}}:fps=30[fg];"
          f"[bg][fg]overlay=0:(H-h)/2-170[v0];[v0][1:v]overlay=0:0,setsar=1,format=yuv420p[v]")
    # алдыңкы сүрөттүн бийиктиги (катыштыкты сактоо)
    if is_video:
        wv, hv = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                                    "stream=width,height", "-of", "csv=p=0", src]).decode().strip().split(","))
        fgh = int(fg_w * hv / wv) // 2 * 2
    else:
        im2 = Image.open(big)
        fgh = int(fg_w * im2.height / im2.width) // 2 * 2
    fgh = min(fgh, 1250)
    fc = fc.replace("{FGH}", str(fgh))
    run(["ffmpeg", "-v", "error", "-y", *inp, "-loop", "1", "-t", f"{seconds:.3f}", "-i", overlay,
         "-filter_complex", fc, "-map", "[v]", "-frames:v", str(n), "-r", "30",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-an", out])
    return out


def main(folder):
    cfg = json.load(open(os.path.join(folder, "comedy.json"), encoding="utf-8"))
    plan = json.load(open(os.path.join(folder, "montage.json"), encoding="utf-8"))
    tmp = os.path.join(folder, "work"); os.makedirs(tmp, exist_ok=True)
    lines = {ln["id"]: ln for ln in cfg["lines"]}
    # 1) үн: ар фраза → 48 кГц; тооктун үнү бийик
    t, gap, events = plan.get("start", 0.2), plan.get("gap", 0.28), []
    for lid in plan["order"]:
        ln = lines[lid]
        src = os.path.join(folder, "audio", f"{lid}.wav")
        out = os.path.join(tmp, f"{lid}.wav")
        af = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
        if ln["who"] == "hen":
            p = plan.get("hen_pitch", 1.22)
            af += f",asetrate=24000*{p},aresample={SR},atempo={1 / p * plan.get('hen_speed', 1.06):.4f}"
        else:
            af += f",aresample={SR},atempo={plan.get('farmer_speed', 1.0)}"
        run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", af + ",aformat=channel_layouts=stereo", out])
        d = dur(out)
        events.append({"id": lid, "start": t, "end": t + d, "who": ln["who"], "sub": ln["sub"], "file": out})
        t += d + gap
    total = t + plan.get("final_seconds", 3.2)
    # 2) кадрлар: ар фраза бир же бир нече кадрга бөлүнөт (2–4 сек)
    clips, sfx_events = [], []
    cuts = []
    for ev in events:
        parts = plan["shots"][ev["id"]]
        L = ev["end"] - ev["start"] + gap
        acc = ev["start"] if not cuts else cuts[-1][1]
        for i, sh in enumerate(parts):
            seg_end = ev["start"] + L * sh.get("until", (i + 1) / len(parts)) if i < len(parts) - 1 else ev["end"] + gap
            cuts.append((sh, seg_end, ev))
            acc = seg_end
    prev_end = 0.0
    for k, (sh, seg_end, ev) in enumerate(cuts):
        seconds = seg_end - prev_end
        ov = os.path.join(tmp, f"ov{k}.png")
        text_layer(ov, speaker=ev["who"], sub=ev["sub"], title=sh.get("title"))
        src = os.path.join(HERE, sh["src"]) if not os.path.isabs(sh["src"]) else sh["src"]
        if sh.get("video") and os.path.exists(os.path.join(folder, sh["video"])):
            src, isv = os.path.join(folder, sh["video"]), True
        else:
            isv = False
        clips.append(shot_clip(src, seconds, os.path.join(tmp, f"s{k:02d}.mp4"), ov, sh.get("effect", "slow"), isv, tmp))
        if sh.get("sfx"):
            sfx_events.append((sh["sfx"], prev_end + sh.get("sfx_at", 0.0)))
        prev_end = seg_end
    # финал
    ov = os.path.join(tmp, "ov_final.png")
    text_layer(ov, final=plan["final_text"])
    fs = plan["final_shot"]
    clips.append(shot_clip(os.path.join(HERE, fs["src"]), total - prev_end, os.path.join(tmp, "s_final.mp4"), ov,
                           fs.get("effect", "slow"), False, tmp))
    sfx_events.append(("ding", prev_end + 0.1))
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in clips))
    vid = os.path.join(tmp, "video.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid])
    # 3) аудио аралаштыруу: үндөр + эффекттер + музыка (үн учурунда басылат)
    inputs, filt, labels = [], [], []
    for i, ev in enumerate(events):
        inputs += ["-i", ev["file"]]
        filt.append(f"[{i + 1}:a]adelay={int(ev['start'] * 1000)}|{int(ev['start'] * 1000)}[v{i}]"); labels.append(f"[v{i}]")
    n0 = len(events)
    for j, (kind, at) in enumerate(sfx_events):
        p = os.path.join(tmp, f"sfx_{kind}.wav")
        if not os.path.exists(p):
            sfx(kind, p)
        inputs += ["-i", p]
        filt.append(f"[{n0 + j + 1}:a]volume={plan.get('sfx_volume', 0.55)},adelay={int(at * 1000)}|{int(at * 1000)}[f{j}]"); labels.append(f"[f{j}]")
    mpath = os.path.join(tmp, "music.wav")
    minfo = music_gen.generate(mpath, total + 0.5, plan.get("music_seed", "comedy"), plan.get("music_mood", "warm"))
    inputs += ["-i", mpath]
    mi = n0 + len(sfx_events) + 1
    filt.append(f"{''.join(labels[:n0])}amix=inputs={n0}:normalize=0,asplit[voice][vk0];[vk0]apad[vkey]")
    filt.append(f"{''.join(labels[n0:])}amix=inputs={max(1, len(sfx_events))}:normalize=0[fx]" if sfx_events else "anullsrc=r=48000:cl=stereo,atrim=0:1[fx]")
    filt.append(f"[{mi}:a]aresample={SR},volume={plan.get('music_volume', 0.20)}[m];[m][vkey]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[md]")
    filt.append("[voice][fx][md]amix=inputs=3:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    out = os.path.join(folder, plan["output_name"])
    run(["ffmpeg", "-v", "error", "-y", "-i", vid, *inputs, "-filter_complex", ";".join(filt),
         "-map", "0:v", "-map", "[a]", "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "21",
         "-maxrate", "8M", "-bufsize", "16M", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out])
    json.dump({"events": [{k: v for k, v in e.items() if k != "file"} for e in events], "total": total,
               "music": minfo, "sfx": sfx_events}, open(os.path.join(folder, "montage_log.json"), "w"), ensure_ascii=False, indent=2)
    print(out, round(total, 2))


if __name__ == "__main__":
    main(sys.argv[1])
