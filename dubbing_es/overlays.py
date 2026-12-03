"""Видеого күйгүзүлгөн англисче текстти испанчага алмаштыруу.

Көп видеодо (мис. ENIAC документалдык) англисче субтитр жана маалымат белгилери («40 Hours», «The Giant Brain»)
сүрөттүн өзүнө жазылган — аудиону алмаштыруу жетишсиз. Бул модуль:
  1. Кадрларды (ар 1.5 сек, 480 px) Gemini'ге (акысыз текст модели, сүрөт менен) көрсөтүп, субтитр тилкесин жана
     түстүү белгилерди (бокс, текст, түстөр) табат; бир кыска алдын ала текшерүү (6 кадр) текст жок болсо калганын өткөрөт.
  2. Субтитр тилкесин бүдөмүктөтүп (англисче окулбайт), ошол жерге ошол стилде (ак, калың, кара контур) испанча
     субтитр жазат; белгилерди ошол түстөгү бокс менен жаап, испанча котормосун жазат.
Натыйжа `overlays.json` кэшке сакталат (кайра иштеткенде Gemini кайра суралбайт).
"""
from __future__ import annotations

import json
import re
import statistics
from pathlib import Path

from . import media
from .media import DubError

STEP = 3.0          # кадр аралыгы (мурун 1.5) — белгилер адатта 3+ сек турат
BATCH = 48          # кадр/суроо (мурун 24): 12 мүн видео ≈5 көрүү суроосу (мурун ≈20)
VISION_MODELS = ("gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.1-flash-lite")  # 3.8 котормо үчүн сакталат

PROMPT = """These are frames (index given before each image) from a video. Find text that was BURNED INTO the video
as graphics (subtitles/captions and on-screen labels or title cards). IGNORE text that is physically part of the filmed
scene (signs on machines, paper, screens inside the picture).
For each frame return:
  "subtitle": box of the spoken-dialogue subtitle/caption line if present, else null,
  "cards": list of other graphic text labels: {"text": exact text, "box": box of the whole label incl. its background,
           "bg": label background color as #RRGGBB or null if no solid background, "fg": text color #RRGGBB}.
Boxes are [ymin, xmin, ymax, xmax] normalized to 0-1000.
Return ONLY JSON: {"frames": [{"i": <frame index>, "subtitle": [..] or null, "cards": [...]}, ...]} for every frame."""

TRANSLATE = """Translate these short on-screen video labels from English into natural neutral Latin-American Spanish.
Keep numbers, names and units meaning (convert units only if the label is just a unit expression; keep it short).
Keep them as short as the original (labels, not sentences). Return ONLY JSON: {"es": ["...", ...]} same order."""

VERIFY = """These frames are from a Spanish-dubbed video. Is any ENGLISH text burned into the video graphics
(subtitles, captions, labels, title cards)? Ignore proper names (people, places, ENIAC, etc.), numbers, and text that is
physically part of the filmed scene. Return ONLY JSON: {"english_found": true|false, "examples": ["..."]}."""


def sample(video: Path, out: Path, step: float = STEP) -> list[tuple[float, Path]]:
    out.mkdir(parents=True, exist_ok=True)
    if not any(out.glob("f_*.jpg")):
        media.ff("-i", str(video), "-vf", f"fps=1/{step},scale=384:-2", "-q:v", "5", str(out / "f_%05d.jpg"))
    files = sorted(out.glob("f_*.jpg"))
    return [((i + 0.5) * step, f) for i, f in enumerate(files)]


def _box(b):
    try:
        y0, x0, y1, x1 = [float(v) for v in b]
    except (TypeError, ValueError):
        return None
    if not (0 <= y0 < y1 <= 1000 and 0 <= x0 < x1 <= 1000):
        return None
    return [y0, x0, y1, x1]


def analyze(gem, frames: list[tuple[float, Path]], log=print, batch: int = BATCH,
            partial: Path | None = None) -> dict:
    """-> {"t": [..], "subtitle": [box|None], "cards": [[card,..]]} кадр сайын.
    partial: бүткөн топтор ушул файлга сакталат — токтоп калса кийинки иштетүүдө ошол жерден улантат."""
    import json as _json
    res = {"t": [t for t, _ in frames], "subtitle": [None] * len(frames), "cards": [[] for _ in frames], "done": 0}
    if partial and partial.exists():
        old = _json.loads(partial.read_text(encoding="utf-8"))
        if len(old.get("t", [])) == len(frames):
            res = old
            log(f"   (кэш) кадрлар {res.get('done', 0)}/{len(frames)} мурун талданган")
    if not res.get("done"):
        # алдын ала: 6 кадр — текст барбы?
        probe = [frames[int(k * (len(frames) - 1) / 5)] for k in range(6)] if len(frames) >= 6 else frames
        d = gem.vision_json(PROMPT, [p.read_bytes() for _, p in probe], VISION_MODELS)
        if not any((f.get("subtitle") or f.get("cards")) for f in d.get("frames", [])):
            log("   видеодо күйгүзүлгөн текст табылган жок — сүрөт өзгөртүлбөйт")
            res["none"] = True
            return res
    for i in range(res.get("done", 0), len(frames), batch):
        part = frames[i:i + batch]
        d = gem.vision_json(PROMPT, [p.read_bytes() for _, p in part], VISION_MODELS)
        for f in d.get("frames", []):
            try:
                k = int(f.get("i"))
            except (TypeError, ValueError):
                continue
            if not 0 <= k < len(part):
                continue
            res["subtitle"][i + k] = _box(f.get("subtitle"))
            cards = []
            for c in f.get("cards") or []:
                b = _box(c.get("box"))
                if b and str(c.get("text", "")).strip():
                    cards.append({"text": str(c["text"]).strip(), "box": b, "bg": c.get("bg"), "fg": c.get("fg")})
            res["cards"][i + k] = cards
        res["done"] = min(i + batch, len(frames))
        if partial:
            partial.write_text(_json.dumps(res, ensure_ascii=False), encoding="utf-8")
        log(f"   👁 кадрлар {res['done']}/{len(frames)} талдоо")
    return res


def subtitle_band(res: dict) -> list[float] | None:
    """Бардык субтитр боксторунун туруктуу тилкеси [ymin, xmin, ymax, xmax] (0–1000) + запас."""
    boxes = [b for b in res["subtitle"] if b]
    if len(boxes) < 3:
        return None
    y0 = statistics.median(b[0] for b in boxes)
    y1 = statistics.median(b[2] for b in boxes)
    xs0 = sorted(b[1] for b in boxes)
    xs1 = sorted(b[3] for b in boxes)
    x0 = xs0[max(0, int(0.03 * len(xs0)))]
    x1 = xs1[min(len(xs1) - 1, int(0.97 * len(xs1)))]
    h = y1 - y0
    return [max(0, y0 - 0.45 * h), max(0, x0 - 40), min(1000, y1 + 0.45 * h), min(1000, x1 + 40)]


def _norm(t: str) -> str:
    return re.sub(r"\W+", " ", t.lower()).strip()


def card_events(res: dict, step: float = STEP) -> list[dict]:
    """Катар кадрлардагы бирдей белгилерди бир окуяга бириктирет: текст, бокс (медиана), түстөр, убакыт."""
    events: list[dict] = []
    open_: list[dict] = []
    for k, cards in enumerate(res["cards"]):
        t = res["t"][k]
        still = []
        for c in cards:
            ev = next((e for e in open_ if _norm(e["text"]) == _norm(c["text"]) and k - e["last"] <= 2), None)
            if ev is None:
                ev = {"text": c["text"], "boxes": [], "bg": c.get("bg"), "fg": c.get("fg"), "first": k, "last": k}
                events.append(ev)
            ev["boxes"].append(c["box"])
            ev["last"] = k
            still.append(ev)
        open_ = [e for e in open_ if k - e["last"] <= 2]
        for e in still:
            if e not in open_:
                open_.append(e)
    out = []
    for e in events:
        box = [statistics.median(b[j] for b in e["boxes"]) for j in range(4)]
        out.append({"text": e["text"], "box": box, "bg": e["bg"], "fg": e["fg"],
                    "start": max(0.0, res["t"][e["first"]] - step), "end": res["t"][e["last"]] + step})
    return out


def translate_cards(gem, events: list[dict]) -> None:
    if not events:
        return
    texts = sorted({e["text"] for e in events})
    d = gem.json(json.dumps({"labels": texts}, ensure_ascii=False), TRANSLATE)
    es = d.get("es") or []
    table = {t: (str(es[i]).strip() if i < len(es) and str(es[i]).strip() else t) for i, t in enumerate(texts)}
    for e in events:
        e["es"] = table[e["text"]]


# ------------------------------------------------------------ рендер
def _ass_color(hexc: str | None, default: str) -> str:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", (hexc or "").strip())
    h = m.group(1) if m else default
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def _ff_color(hexc: str | None, default: str) -> str:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", (hexc or "").strip())
    return "0x" + (m.group(1) if m else default)


def split_line(text: str, limit: int = 40) -> list[str]:
    words, out, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > limit:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        out.append(cur)
    return out


def _ts(t: float) -> str:
    cs = int(round(max(0.0, t) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass(W: int, H: int, band: list[float] | None, items: list[tuple[float, float, str]],
              cards: list[dict]) -> str:
    """Испанча субтитр (баштапкы стилде, бир сап) + белгилердин тексти."""
    if band:
        bh = (band[2] - band[0]) / 1000 * H
        fs = max(28, int(bh / 1.9 * 1.05))                  # тилке = тексттин бийиктиги ×1.9 (запас менен)
        fs = min(fs, int(H * 0.055))
        cy = (band[0] + band[2]) / 2000 * H
    else:
        fs, cy = int(H * 0.05), H * 0.86
    margin_v = int(H - cy - fs * 0.5)
    L = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
         "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
         "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
         "MarginR, MarginV, Encoding",
         f"Style: Sub,DejaVu Sans,{fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,1,0,1,"
         f"{max(2, fs // 14)},{max(1, fs // 28)},2,60,60,{margin_v},1",
         "Style: Card,DejaVu Sans,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1",
         "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for s, e, text in items:
        chunks = split_line(text.replace("\n", " "), 40)
        tot = sum(len(c) for c in chunks) or 1
        t = s
        for c in chunks:
            d = (e - s) * len(c) / tot
            L.append(f"Dialogue: 0,{_ts(t)},{_ts(t + d)},Sub,,0,0,0,,{c}")
            t += d
    for c in cards:
        y0, x0, y1, x1 = c["px"]
        cfs = int(c["fs"])
        L.append(f"Dialogue: 1,{_ts(c['start'])},{_ts(c['end'])},Card,,0,0,0,,"
                 f"{{\\pos({(x0 + x1) // 2},{(y0 + y1) // 2})\\fs{cfs}\\c{_ass_color(c.get('fg'), 'FFFFFF')}}}{c['es']}")
    return "\n".join(L) + "\n"


def layout_cards(events: list[dict], W: int, H: int) -> list[dict]:
    """Ар белги үчүн пиксель бокс + испанча текстке жараша шрифт өлчөмү (сыйбаса бокс кеңейет)."""
    out = []
    for e in events:
        y0, x0, y1, x1 = e["box"]
        px = [int(y0 / 1000 * H) - 4, int(x0 / 1000 * W) - 6, int(y1 / 1000 * H) + 4, int(x1 / 1000 * W) + 6]
        bh = px[2] - px[0]
        fs = max(18, int(bh * 0.5))
        need = int(len(e.get("es", e["text"])) * fs * 0.62) + int(bh * 0.6)
        if need > px[3] - px[1]:
            grow = need - (px[3] - px[1])
            if px[3] > W * 0.6:          # оң жакка жабышкан белги — солго кеңейет
                px[1] -= grow
            elif px[1] < W * 0.4:
                px[3] += grow
            else:
                px[1] -= grow // 2
                px[3] += grow - grow // 2
        px = [max(0, px[0]), max(0, px[1]), min(H, px[2]), min(W, px[3])]
        out.append({**e, "px": px, "fs": fs})
    return out


def _windows(spans: list[tuple[float, float]], merge: float = 2.5) -> list[tuple[float, float]]:
    out: list[list[float]] = []
    for s, e in sorted(spans):
        if out and s - out[-1][1] <= merge:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return [(a, b) for a, b in out]


def filter_graph(W: int, H: int, band: list[float] | None, sub_windows: list[tuple[float, float]],
                 cards: list[dict], ass_path: Path, fps: str = "30") -> str:
    # fps= эң башында: баштапкы файлда убакыт белгиси бузук «тешик» болсо (ENIAC: ~55 сек сүрөт катып калган,
    # 20796 пакеттен 19160 кадр декоддолгон) — тешик кайталанган кадрлар менен толтурулат, ошондуктан испанча
    # субтитр/белгилер ал жерде да үн менен бирге алмашат (мурун бир кадрда катып калган).
    g = [f"[0:v]fps={fps}[v0]"]
    chain = "[v0]"
    if band and sub_windows:
        by0, bx0 = int(band[0] / 1000 * H), int(band[1] / 1000 * W)
        bh, bw = int((band[2] - band[0]) / 1000 * H), int((band[3] - band[1]) / 1000 * W)
        bh, bw = bh - bh % 2, bw - bw % 2
        en = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in sub_windows)
        r = max(4, min(bh // 2 - 1, 28))
        g.append(f"{chain}split[base][tmp];[tmp]crop={bw}:{bh}:{bx0}:{by0},boxblur=luma_radius={r}:luma_power=3:"
                 f"chroma_radius={max(2, r // 2)}:chroma_power=2,eq=brightness=-0.10[bl];"
                 f"[base][bl]overlay={bx0}:{by0}:enable='{en}'[v1]")
        chain = "[v1]"
    boxes = ",".join(
        f"drawbox=x={c['px'][1]}:y={c['px'][0]}:w={c['px'][3] - c['px'][1]}:h={c['px'][2] - c['px'][0]}:"
        f"color={_ff_color(c.get('bg'), '1E2A44')}@1:t=fill:enable='between(t,{c['start']:.2f},{c['end']:.2f})'"
        for c in cards)
    esc = str(ass_path).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    tail = (boxes + "," if boxes else "") + f"subtitles='{esc}',format=yuv420p"
    g.append(f"{chain}{tail}[v]")
    return ";".join(g)


def verify(gem, video: Path, times: list[float], work: Path) -> dict:
    imgs = []
    for k, t in enumerate(times):
        p = work / f"verify_{k:02d}.jpg"
        media.ff("-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=640:-2", "-q:v", "4", str(p))
        imgs.append(p.read_bytes())
    try:
        return gem.vision_json(VERIFY, imgs, VISION_MODELS)
    except DubError as e:
        return {"error": str(e)[:200]}
