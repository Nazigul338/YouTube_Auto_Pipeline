import os, io, json, time, subprocess
from pathlib import Path
import asyncio
import edge_tts
import requests
from PIL import Image, ImageDraw, ImageFont
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                      http_options=types.HttpOptions(api_version="v1beta", timeout=180000))  # TTS works on v1beta only
_tts_key = os.environ.get("TTS_API_KEY", "")
tts_client = (genai.Client(api_key=_tts_key, http_options=types.HttpOptions(api_version="v1beta", timeout=180000))
              if _tts_key else client)
print("tts key:", "separate TTS key" if _tts_key else "main key")
VOICE = os.environ.get("VOICE", "ru-RU-DmitryNeural")      # free Microsoft voice (edge-tts)
VOICE_RATE = os.environ.get("VOICE_RATE", "-5%")
SCENE_SECONDS = int(os.environ.get("SCENE_SECONDS", "11"))   # longer scene = fewer images = fits free quota
IMAGE_DELAY = float(os.environ.get("IMAGE_DELAY", "7"))      # pause between images (free per-minute limit)

# ---- settings come from environment (set in the GitHub workflow) ----
TOPIC = os.environ["TOPIC"]
LANG_NAME = os.environ.get("LANG_NAME", "Russian")
DAY_WORD = os.environ.get("DAY_WORD", "ДЕНЬ")
TARGET_MINUTES = int(os.environ.get("TARGET_MINUTES", "8"))
MUSIC_PATH = os.environ.get("MUSIC_PATH", "")
CHARACTER = os.environ.get("CHARACTER",
    "a stick-figure man with a huge round white head, simple black oval eyes and thin eyebrows, "
    "thin body in a dark navy business suit, white shirt, black tie and white cartoon gloves")
STYLE = os.environ.get("STYLE",
    "clean 2D cartoon illustration, bold black outlines, rich detailed background with warm cinematic "
    "lighting and potted plants, vivid slightly muted colors")
TEXT_MODELS = [m for m in os.environ.get("TEXT_MODELS", "gemini-3.8-flash,gemini-3.5-flash,gemini-3.1-flash-lite").split(",") if m]
IMAGE_MODELS = [m for m in os.environ.get("IMAGE_MODELS", "gemini-2.5-flash-image").split(",") if m]
OWN_SCRIPT = os.environ.get("OWN_SCRIPT", "")           # ready-made script json (own/debt_script.json)
OWN = os.environ.get("OWN_IMAGES", "") == "1"          # use the user's own picture grid (stickman/own/grid.png)
WORK = Path("out")
for d in ["img", "ov", "audio", "clips"]:
    (WORK / d).mkdir(parents=True, exist_ok=True)

FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def split_scenes(scenes):
    """Change the picture often: every narration is cut into 2 parts at a sentence/comma near the middle;
    the second part shows another crop of the same panel (new framing every ~5-6 seconds)."""
    import re
    out = []
    for sc in scenes:
        words = sc["narration"].split()
        parts = re.split(r"(?<=[.?!])\s+", sc["narration"])
        if len(parts) < 2:
            parts = re.split(r"(?<=,)\s+", sc["narration"])
        if len(words) < 24 or len(parts) < 2:
            out.append(sc)
            continue
        best, acc = 1, 0
        for n in range(1, len(parts)):
            acc = len(" ".join(parts[:n]).split())
            if acc >= len(words) * 0.4:
                best = n
                break
        else:
            best = len(parts) - 1
        a, b = " ".join(parts[:best]), " ".join(parts[best:])
        out.append({**sc, "narration": a})
        out.append({**sc, "narration": b, "key": ""})
    return out


def gen_script():
    f = WORK / "script.json"
    if f.exists():
        return json.loads(f.read_text())
    if OWN_SCRIPT:
        d = json.loads((Path(__file__).parent / OWN_SCRIPT).read_text(encoding="utf-8"))
        d["scenes"] = split_scenes(d["scenes"])
        f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        return d
    scenes_n = int(TARGET_MINUTES * 60 / SCENE_SECONDS)
    words = TARGET_MINUTES * 125
    if OWN:
        prompt = f"""Write an ORIGINAL educational video script in {LANG_NAME} about personal finance.
Theme: {TOPIC}
The video shows 9 fixed pictures of one cartoon man (the viewer's alter ego), in this story order:
1 stormy night, he worries, thought bubble with an empty wallet; 2 he holds his head over a laptop, an expenses
list (housing -500, food -300, transport -150, other -100, total -1050); 3 he reads the book "Financial literacy";
4 he writes a PLAN checklist (budget, savings, investments, goals); 5 laptop with a growing green chart, coins,
growth and sprout icons; 6 he drops coins into three jars: reserve, investments, big goals; 7 he proudly points at
a board "passive income" with a rising chart; 8 he relaxes at sunset by a house and a car; 9 board "RESULT":
financial freedom, stable income, investments work, more time for life.
Rules:
- Second person ("you"), warm, calm, motivating, concrete and practical; each scene gives a NEW idea or example
  (budget rules like 50/30/20, pay yourself first, emergency fund of 3-6 months, compound interest explained with a
  simple illustrative example, diversification, small regular habits). No repetition, no filler.
- NO promises of guaranteed returns, no specific stocks or products. Say once near the end that this is general
  education, not financial advice.
- About {words} words in total, exactly about {scenes_n} scenes, each 2 short sentences (22-30 words).
- "panel": integer 1..9, NON-DECREASING, the picture that fits the scene; every panel gets roughly equal time
  (about {max(1, scenes_n // 9)} scenes each) and the narration must match what that picture shows.
- Also "title" (clickable, max 70 chars, honest), "description" (3 sentences), "tags" (12), "hud_title": "".
Return ONLY JSON:
{{"title":"","description":"","tags":[],"hud_title":"","thumbnail_prompt":"",
"scenes":[{{"panel":1,"narration":""}}]}}"""
    else:
      prompt = f"""Write an ORIGINAL illustrated survival video script in {LANG_NAME}.
Premise: {TOPIC}
Rules:
- Narration is in SECOND PERSON ("you"), the viewer is the protagonist. Calm, tense, cinematic tone.
- Structure: strong hook in the first 2 scenes, then Day 1 ... Day 30 with rising tension, a twist around Day 15,
  and a satisfying ending. Every day must bring a NEW problem and a NEW decision (no repetition).
- About {words} words of narration in total and exactly about {scenes_n} scenes. Each scene = 2 short sentences (22-30 words), it lasts about {SCENE_SECONDS} seconds.
- Scenes are numbered by "day" (integer, non-decreasing, 1..30; the hook scenes use day 1).
- "image_prompt": English, one concrete visual of the moment (setting, action, camera). Do not describe the main
  character's looks (it is added automatically). No text or letters in the picture.
- "hud": 2-3 status values shown in a game-style panel, as an object label->value, in {LANG_NAME}
  (e.g. food, fuel, days left). Keep the SAME labels in every scene and change values as the story goes.
- Also give "title" (clickable YouTube title, max 70 chars), "description" (3 sentences), "tags" (12 tags),
  "hud_title" (panel title, 1-2 words), "thumbnail_prompt" (English: split-screen DAY 1 calm vs DAY 30 scary).
Return ONLY JSON:
{{"title":"","description":"","tags":[],"hud_title":"","thumbnail_prompt":"",
"scenes":[{{"day":1,"narration":"","image_prompt":"","hud":{{"label":"value"}}}}]}}"""
    r = None
    for m in TEXT_MODELS:
        try:
            r = client.models.generate_content(
                model=m, contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=1.0))
            print("text model:", m)
            break
        except Exception as e:
            print(f"text model {m} failed:", str(e)[:160])
    if r is None:
        raise RuntimeError("no text model worked (see log above)")
    data = json.loads(r.text)
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    return data


GRID = Path(__file__).parent / "own" / "grid.png"
# crop windows inside a panel (x0, y0, x1, y1 as fractions): different framing for every scene of a panel
VARIANTS = [(0, 0, 1, 1), (0, 0, .7, .7), (.3, 0, 1, .7), (.15, .15, .85, .85), (0, .3, .7, 1), (.3, .3, 1, 1),
            (.1, 0, .9, .9)]


DEBT = Path(__file__).parent / "own" / "debt"
HEADER = 0.20        # top part of every panel holds a title bar (Kyrgyz text / number): cut it out
_BOXES = {}


def _runs(frac, n=3):
    """The n widest stretches where the picture is NOT white (white = gutters between panels)."""
    runs, start = [], None
    for i, v in enumerate(list(frac) + [1.0]):
        if v < 0.9 and start is None:
            start = i
        elif v >= 0.9 and start is not None:
            runs.append((start, i))
            start = None
    runs = sorted(sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:n])
    return runs


def _boxes(g, name):
    if name not in _BOXES:
        import numpy as np
        a = np.asarray(g.convert("L")) > 246
        cols, rows = _runs(a.mean(axis=0)), _runs(a.mean(axis=1))
        if len(cols) != 3 or len(rows) != 3:      # detection failed: even 3x3 split
            W, H = g.size
            cols = [(int(i * W / 3) + 4, int((i + 1) * W / 3) - 4) for i in range(3)]
            rows = [(int(i * H / 3) + 4, int((i + 1) * H / 3) - 4) for i in range(3)]
        _BOXES[name] = (cols, rows)
    return _BOXES[name]


def own_image(panel, k, path):
    if OWN_SCRIPT:
        n, idx = divmod(panel - 1, 9)
        g = Image.open(DEBT / f"grid{n + 1}.jpg").convert("RGB")
        cols, rows = _boxes(g, n)
        r, c = divmod(idx, 3)
        (x0, x1), (y0, y1) = cols[c], rows[r]
        hd = 0.30 if panel == 23 else 0.235 if panel in (28, 29, 30, 37, 38, 39) else HEADER
        y0 = y0 + int(hd * (y1 - y0))
        pan = g.crop((x0 + 2, y0, x1 - 2, y1 - 2))
        fx0, fy0, fx1, fy1 = VARIANTS[k % len(VARIANTS)]
        w, h = pan.size
        fit_16_9(pan.crop((int(fx0 * w), int(fy0 * h), int(fx1 * w), int(fy1 * h)))).save(path)
        return
    g = Image.open(GRID).convert("RGB")
    W, H = g.size
    pw, ph = W / 3, H / 3
    r, c = divmod(panel - 1, 3)
    x0, y0 = c * pw + 5, r * ph + 5
    pan = g.crop((int(x0), int(y0), int(x0 + pw - 10), int(y0 + ph - 10)))
    fx0, fy0, fx1, fy1 = VARIANTS[k % len(VARIANTS)]
    w, h = pan.size
    im = pan.crop((int(fx0 * w), int(fy0 * h), int(fx1 * w), int(fy1 * h)))
    fit_16_9(im).save(path)


def fit_16_9(img):
    w, h = img.size
    target = 16 / 9
    if w / h > target:
        nw = int(h * target)
        img = img.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / target)
        img = img.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return img.resize((1920, 1080), Image.LANCZOS)


class QuotaStop(Exception):
    pass


# Free image provider: Cloudflare Workers AI (FLUX schnell), reuses the main pipeline client.
# Used when CLOUDFLARE_* secrets exist (Gemini image generation has no free quota on this key: 429).
CF = None
if (os.environ.get("CLOUDFLARE_API_TOKEN") and os.environ.get("CLOUDFLARE_ACCOUNT_ID")
        and os.environ.get("IMAGE_PROVIDER", "cloudflare") == "cloudflare"):
    import sys
    sys.path.insert(0, os.environ.get("REPO_ROOT", ".."))
    from pipeline.cloudflare_ai import CloudflareAI, QuotaError as CFQuotaError
    CF = CloudflareAI.from_env(max_images=300)
print("image provider:", "cloudflare-flux" if CF else "gemini")


SOFT = {
    r"\bblood\w*": "dark red paint", r"\bgor\w*": "mess", r"\bdead\b|\bdeath\b|\bcorpse\w*|\bbod(y|ies)\b": "motionless shape",
    r"\bkill\w*|\bmurder\w*|\bstab\w*|\bknife\b|\bgun\b|\bweapon\w*": "threat", r"\bscream\w*": "shout",
    r"\bnak\w+": "covered", r"\bskull\w*|\bbones?\b|\bwound\w*|\binjur\w*": "old equipment",
    r"\bsuffer\w*|\btortur\w*|\bcreep\w*|\bterrifying\b|\bhorrif\w*": "mysterious",
}


def soften(p):
    import re
    for pat, rep in SOFT.items():
        p = re.sub(pat, rep, p, flags=re.I)
    return p


def safe_prompt():
    return (f"{STYLE}. Main character: {CHARACTER}. Standing in a dim abandoned polar research station room, "
            "worried face, soft shadows, cinematic wide shot, subject in the center, no text, no letters.")


def scene_prompt(desc):
    if CF:   # FLUX has no reference image: repeat the character description every time
        return (f"{STYLE}. Main character: {CHARACTER}. {desc}. Cinematic wide shot, subject in the center "
                "with empty space above and below, no text, no letters, no captions.")
    return (f"Use the attached character reference for the main character exactly. {STYLE}. "
            f"Wide 16:9 composition. {desc}. No text, no letters, no captions.")


def gen_image(prompt, path, ref=None):
    if path.exists():
        return
    if CF:
        cur, nsfw = prompt, 0
        for attempt in range(6):
            try:
                raw = CF.generate_image(cur, steps=4)
                fit_16_9(Image.open(io.BytesIO(raw)).convert("RGB")).save(path)
                return
            except CFQuotaError as e:
                raise QuotaStop("cloudflare free limit: " + str(e)[:120])
            except Exception as e:
                msg = str(e)
                print("  cloudflare image error:", msg[:160])
                if "NSFW" in msg:           # Cloudflare content filter: soften the prompt, then use a safe one
                    nsfw += 1
                    cur = soften(prompt) if nsfw == 1 else safe_prompt()
                    print("  -> retrying with", "softened" if nsfw == 1 else "safe", "prompt")
                time.sleep(3 * (attempt + 1))
        raise RuntimeError(f"image failed: {path.name}")
    contents = []
    if ref:
        contents.append(types.Part.from_bytes(data=ref, mime_type="image/png"))
    contents.append(prompt)
    quota_hits = 0
    for attempt in range(5):
        try:
            r = client.models.generate_content(model=IMAGE_MODELS[0], contents=contents)
            for p in r.candidates[0].content.parts:
                if getattr(p, "inline_data", None) and p.inline_data.data:
                    img = Image.open(io.BytesIO(p.inline_data.data)).convert("RGB")
                    fit_16_9(img).save(path)
                    time.sleep(IMAGE_DELAY)
                    return
            raise RuntimeError("model returned no image")
        except Exception as e:
            msg = str(e)
            print("  image error:", msg[:160])
            if ("404" in msg or "NOT_FOUND" in msg) and len(IMAGE_MODELS) > 1:
                print("  image model", IMAGE_MODELS[0], "unavailable, switching")
                IMAGE_MODELS.pop(0)
                continue
            if "404" in msg or "NOT_FOUND" in msg:
                try:
                    names = [m.name for m in client.models.list() if "image" in m.name]
                    print("  image-capable models for this key:", names[:15])
                except Exception as e2:
                    print("  could not list models:", str(e2)[:100])
                raise QuotaStop("no image model available for this API key")
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                quota_hits += 1
                if quota_hits >= 3:
                    raise QuotaStop("free image quota used up")
                time.sleep(45)          # per-minute limit: wait and retry
            else:
                time.sleep(6 * (attempt + 1))
    raise RuntimeError(f"image failed: {path.name}")


def make_character():
    if CF:
        return b""
    p = WORK / "character.png"
    gen_image(f"{STYLE}. Character reference sheet: {CHARACTER}. Full body, front view, "
              "plain light background, 16:9, no text.", p)
    return p.read_bytes()


def valid_audio(path):
    try:
        out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                       "-of", "default=nw=1:nk=1", str(path)], stderr=subprocess.DEVNULL)
        return float(out.strip()) > 0.8
    except Exception:
        return False


TTS_MODELS = [m for m in os.environ.get("TTS_MODELS", "gemini-3.8-flash-tts,gemini-2.5-flash-preview-tts").split(",") if m]
EDGE_OK = True


def gemini_tts(text, path):
    import re
    import wave
    voice = os.environ.get("TTS_VOICE", "Algenib")
    last = ""
    quota = False
    for m in TTS_MODELS:
        for attempt in range(2):
            try:
                r = tts_client.models.generate_content(
                    model=m, contents=text,
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
                part = r.candidates[0].content.parts[0].inline_data
                data, mime = part.data or b"", part.mime_type or ""
                if data[:4] == b"RIFF":
                    wav = data
                else:
                    mm = re.search(r"rate=(\d+)", mime)
                    buf = io.BytesIO()
                    with wave.open(buf, "wb") as w:
                        w.setnchannels(1)
                        w.setsampwidth(2)
                        w.setframerate(int(mm.group(1)) if mm else 24000)
                        w.writeframes(data)
                    wav = buf.getvalue()
                tmp = path.with_suffix(".wav")
                tmp.write_bytes(wav)
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp),
                                "-c:a", "libmp3lame", "-q:a", "3", str(path)], check=True)
                tmp.unlink()
                return
            except Exception as e:
                last = str(e)
                print("  gemini tts error:", last[:140])
                if "429" in last or "RESOURCE_EXHAUSTED" in last:
                    quota = True
                    break                      # this model's free limit is used: try the next model
                if "404" in last or "NOT_FOUND" in last:
                    break
                time.sleep(5)
    if quota:
        raise QuotaStop("gemini tts free limit")
    raise RuntimeError("gemini tts failed: " + last[:150])


EDGE_FAILS = 0
GEM_DONE = False
GTTS_LANG = os.environ.get("GTTS_LANG", "ru")


def tts(text, path):
    """Voice chain (all free): edge-tts (2 voices, retries) -> Gemini TTS (own key, small daily quota) -> gTTS."""
    global EDGE_FAILS
    if path.exists():
        if valid_audio(path):
            return
        print("  bad cached audio, redoing:", path.name)
        path.unlink()
    alts = ("en-US-GuyNeural", "en-US-ChristopherNeural") if GTTS_LANG == "en" else ("ru-RU-DmitryNeural", "ru-RU-SvetlanaNeural")
    voices = [VOICE] + [v for v in alts if v != VOICE]
    if EDGE_FAILS < 3:
        for attempt in range(4):
            v = voices[attempt % len(voices)]
            try:
                async def _run():
                    await edge_tts.Communicate(text, v, rate=VOICE_RATE).save(str(path))
                asyncio.run(_run())
                if path.exists() and valid_audio(path):
                    EDGE_FAILS = 0
                    return
                print("  edge-tts gave a broken file")
            except Exception as e:
                print("  edge-tts error:", str(e)[:90])
            path.unlink(missing_ok=True)
            time.sleep(4)
        EDGE_FAILS += 1
        print("edge-tts failed for this scene, trying gTTS")
    global GEM_DONE
    if not GEM_DONE:
        try:
            gemini_tts(text, path)
            if valid_audio(path):
                return
            print("  gemini tts gave a broken file")
        except QuotaStop:
            GEM_DONE = True
            print("gemini tts free limit used -> gTTS for the rest of this run")
        except Exception as e:
            print("  gemini tts error:", str(e)[:120])
        path.unlink(missing_ok=True)
    try:
        from gtts import gTTS
        gTTS(text, lang=GTTS_LANG).save(str(path))
        if valid_audio(path):
            return
    except Exception as e:
        print("  gTTS error:", str(e)[:120])
    path.unlink(missing_ok=True)
    raise RuntimeError("all voice engines failed for " + path.name)


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "default=nw=1:nk=1", str(path)])
    return float(out.strip())


def make_overlay(path, day, show_day, hud_title, hud):
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if hud:
        rows = list(hud.items())
        w, h = 520, 80 + len(rows) * 52
        x0, y0 = 1920 - w - 50, 50
        d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 18, fill=(16, 26, 60, 235),
                            outline=(214, 170, 60, 255), width=5)
        ft, fr = ImageFont.truetype(FONT_B, 34), ImageFont.truetype(FONT_B, 28)
        tw = d.textlength(str(hud_title).upper(), font=ft)
        d.text((x0 + (w - tw) / 2, y0 + 14), str(hud_title).upper(), font=ft, fill=(240, 200, 80, 255))
        for i, (k, v) in enumerate(rows):
            y = y0 + 78 + i * 52
            d.rectangle([x0 + 22, y + 6, x0 + 44, y + 28], fill=(90, 190, 110, 255))
            d.text((x0 + 58, y), str(k).upper(), font=fr, fill=(235, 235, 235, 255))
            vw = d.textlength(str(v), font=fr)
            d.text((x0 + w - 24 - vw, y), str(v), font=fr, fill=(255, 255, 255, 255))
    if show_day:
        x0, y0, w, h = 50, 50, 230, 250
        d.rounded_rectangle([x0 + 6, y0 + 8, x0 + w + 6, y0 + h + 8], 24, fill=(0, 0, 0, 90))
        d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 24, fill=(250, 242, 222, 255),
                            outline=(30, 30, 30, 255), width=5)
        d.rounded_rectangle([x0, y0, x0 + w, y0 + 70], 24, fill=(214, 60, 48, 255))
        d.rectangle([x0, y0 + 40, x0 + w, y0 + 70], fill=(214, 60, 48, 255))
        f1, f2 = ImageFont.truetype(FONT_B, 40), ImageFont.truetype(FONT_B, 140)
        tw = d.textlength(DAY_WORD, font=f1)
        d.text((x0 + (w - tw) / 2, y0 + 12), DAY_WORD, font=f1, fill=(255, 255, 255, 255))
        tw = d.textlength(str(day), font=f2)
        d.text((x0 + (w - tw) / 2, y0 + 78), str(day), font=f2, fill=(20, 20, 20, 255))
    im.save(path)


def ts(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def make_ass(text, dur, path):
    text = text.replace("{", "").replace("}", "").replace("\n", " ")
    chunks, cur = [], []
    for w in text.split():
        cur.append(w)
        if len(cur) >= 3 or (w.endswith((".", ",", "?", "!", ":", ";")) and len(cur) >= 2):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        chunks.append(" ".join(cur))
    total = sum(len(c) for c in chunks) or 1
    t, lines = 0.0, []
    for c in chunks:
        dd = dur * len(c) / total
        pop = r"{\fad(70,40)\fscx82\fscy82\t(0,130,\fscx100\fscy100)}"
        lines.append(f"Dialogue: 0,{ts(t)},{ts(t + dd)},Default,,0,0,0,,{pop}{c}")
        t += dd
    header = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n\n[V4+ Styles]\n"
              "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
              "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
              "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
              "Style: Default,DejaVu Sans,70,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,"
              "0,0,1,6,0,2,120,120,70,1\n\n[Events]\n"
              "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    path.write_text(header + "\n".join(lines), encoding="utf-8")


# camera moves: x/y/z expressions for zoompan (N = number of frames); a slow sway keeps the picture "alive"
SWAY_X, SWAY_Y = "+26*sin(on/37)", "+18*cos(on/29)"
CX, CY = "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
MOVES = [
    ("1+0.14*on/N", CX + SWAY_X, CY + SWAY_Y),                       # push in
    ("1.14-0.14*on/N", CX + SWAY_X, CY + SWAY_Y),                    # pull out
    ("1.12", "(iw-iw/zoom)*on/N", CY + SWAY_Y),                      # pan right
    ("1.12", "(iw-iw/zoom)*(1-on/N)", CY + SWAY_Y),                  # pan left
    ("1.12", CX + SWAY_X, "(ih-ih/zoom)*(1-on/N)"),                  # tilt up
    ("1.05+0.1*on/N", "(iw-iw/zoom)*on/N", "(ih-ih/zoom)*on/N"),     # diagonal push
]


def render_scene(i, dur, fade_in=False):
    out = f"clipsv2/c{i:03d}.mp4"
    if (WORK / out).exists():
        return
    (WORK / "clipsv2").mkdir(exist_ok=True)
    frames = int(dur * 30) + 12
    zz, xx, yy = MOVES[i % len(MOVES)]
    rep = lambda e: e.replace("N", str(frames))
    fade = f",fade=t=in:st=0:d=0.35" if fade_in else ""
    vf = (f"[0:v]scale=2880:1620,zoompan=z='{rep(zz)}':x='{rep(xx)}':y='{rep(yy)}'"
          f":d={frames}:s=1920x1080:fps=30[bg];[bg][1:v]overlay=0:0,"
          f"eq=brightness='0.02*sin(2*PI*t/3.5)':saturation=1.06:eval=frame,vignette=PI/5.5,noise=alls=5:allf=t,"
          f"ass=s{i:03d}.ass{fade}[v]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-i", f"img/i{i:03d}.png", "-i", f"ov/o{i:03d}.png", "-i", f"audio/a{i:03d}.mp3",
           "-filter_complex", vf, "-map", "[v]", "-map", "2:a", "-af", "apad",
           "-t", f"{dur + 0.35:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", out]
    subprocess.run(cmd, cwd=WORK, check=True)


def assemble(n):
    (WORK / "list.txt").write_text("\n".join(f"file 'clipsv2/c{i:03d}.mp4'" for i in range(n)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", "list.txt", "-c", "copy", "final_nomusic.mp4"], cwd=WORK, check=True)
    if MUSIC_PATH and os.path.exists(MUSIC_PATH):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "final_nomusic.mp4",
                        "-stream_loop", "-1", "-i", MUSIC_PATH, "-filter_complex",
                        "[1:a]volume=0.10[m];[0:a][m]amix=inputs=2:duration=first,volume=1.9[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "final.mp4"],
                       cwd=WORK, check=True)
    else:
        (WORK / "final_nomusic.mp4").replace(WORK / "final.mp4")


# ================== RUN ==================
data = gen_script()
scenes = data["scenes"]
print("Title:", data["title"], "| scenes:", len(scenes))

try:
    char = None if OWN else make_character()
    for i, sc in enumerate(scenes):
        print(f"scene {i + 1}/{len(scenes)}")
        if OWN:
            k = sum(1 for j in range(i) if scenes[j]["panel"] == sc["panel"])
            own_image(sc["panel"], k, WORK / f"img/i{i:03d}.png")
        else:
            gen_image(scene_prompt(sc["image_prompt"]),
                      WORK / f"img/i{i:03d}.png", ref=char)
        tts(sc["narration"], WORK / f"audio/a{i:03d}.mp3")
        dur = duration(WORK / f"audio/a{i:03d}.mp3")
        if OWN:
            make_overlay(WORK / f"ov/o{i:03d}.png", 0, False, "", None)
        else:
            show_day = i == 0 or sc["day"] != scenes[i - 1]["day"]
            make_overlay(WORK / f"ov/o{i:03d}.png", sc["day"], show_day, data.get("hud_title", ""), sc.get("hud"))
        make_ass(sc["narration"], dur, WORK / f"s{i:03d}.ass")
        render_scene(i, dur, fade_in=(i > 0 and scenes[i].get('panel') != scenes[i - 1].get('panel')) or (i > 0 and not OWN and sc['day'] != scenes[i - 1]['day']))

    assemble(len(scenes))
    if OWN:
        if OWN_SCRIPT:
            own_image(int(data.get("thumb_panel", 1)), 0, WORK / "thumb_base.png")
            t = Image.open(WORK / "thumb_base.png").convert("RGB")
        else:
            t = Image.open(WORK / "img/i000.png").convert("RGB")
        d = ImageDraw.Draw(t)
        f = ImageFont.truetype(FONT_B, 150)
        for n, line in enumerate(data.get("thumb_lines") or ["ДЕНЬГИ ТЕБЕ", "СЛУЖАТ?"]):
            for dx, dy in [(-6, -6), (6, -6), (-6, 6), (6, 6)]:
                d.text((70 + dx, 600 + n * 170 + dy), line, font=f, fill=(0, 0, 0))
            d.text((70, 600 + n * 170), line, font=f, fill=(255, 220, 60))
        t.save(WORK / "thumbnail.png")
    else:
      try:
        gen_image(data["thumbnail_prompt"] + f" {STYLE}. Bold big numbers 1 and 30, no other text.",
                  WORK / "thumbnail.png", ref=char)
      except QuotaStop:
        print("thumbnail skipped (quota)")
    (WORK / "youtube_meta.txt").write_text(
        f"{data['title']}\n\n{data['description']}\n\n" + ", ".join(data["tags"]), encoding="utf-8")
    print("DONE ->", WORK / "final.mp4")
except QuotaStop as e:
    print("PAUSED:", e, "- progress is saved, the next run continues from here.")
