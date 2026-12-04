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

VERIFY = """These frames are from a Spanish-dubbed video. Classify every piece of ENGLISH text you see:
- "overlay": text added to the video as graphics in post-production — subtitles/captions, on-screen labels, title cards,
  lower thirds (usually crisp, flat, in a box or with outline, not following the scene's perspective);
- "scene": text that physically exists in the filmed scene — signs on buildings or vehicles (e.g. POLICE), shop names,
  posters, screens, clothing, machines.
Ignore proper names of people/places, numbers and times. Return ONLY JSON:
{"overlay_english": ["..."], "scene_english": ["..."]}"""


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


def res_step(res: dict) -> float:
    """Кэштеги кадрлардын чыныгы аралыгы (эски кэш 1.5 сек, жаңысы 3 сек)."""
    t = res.get("t") or []
    return round(t[1] - t[0], 3) if len(t) > 1 else STEP


def card_events(res: dict, step: float | None = None) -> list[dict]:
    """Катар кадрлардагы бирдей белгилерди бир окуяга бириктирет: текст, бокс (медиана), түстөр, убакыт."""
    step = step or res_step(res)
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
                    "t0": res["t"][e["first"]], "t1": res["t"][e["last"]]})
    out = _merge_fragments(out, step)
    for e in out:                                       # жарым кадр аралыгы запас (мурун толук step — кабатташчу)
        e["start"] = max(0.0, e["t0"] - step / 2)
        e["end"] = e["t1"] + step / 2
    _split_overlaps(out)
    return out


def _iou(a, b) -> float:
    y0, x0 = max(a[0], b[0]), max(a[1], b[1])
    y1, x1 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, y1 - y0) * max(0.0, x1 - x0)
    area = lambda r: (r[2] - r[0]) * (r[3] - r[1])
    return inter / max(1e-6, area(a) + area(b) - inter)


def _same_place(a, b) -> bool:
    return _iou(a["box"], b["box"]) > 0.2 or (abs(a["box"][0] - b["box"][0]) < 40 and abs(a["box"][1] - b["box"][1]) < 120)


def _merge_fragments(evs: list[dict], step: float) -> list[dict]:
    """Анимация учурунда жарым окулган белгилерди («ned Tent» ← «Abandoned Tent») толугуна кошот."""
    evs = sorted(evs, key=lambda e: e["t0"])
    keep = []
    for e in evs:
        host = next((h for h in keep if _same_place(h, e) and e["t0"] - h["t1"] <= 2 * step and h["t0"] - e["t1"] <= 2 * step
                     and (_norm(e["text"]) in _norm(h["text"]) or _norm(h["text"]) in _norm(e["text"]))), None)
        if host is None:
            keep.append(dict(e))
            continue
        if len(e["text"]) > len(host["text"]):
            host.update(text=e["text"], box=e["box"], bg=e["bg"], fg=e["fg"])
        host["t0"], host["t1"] = min(host["t0"], e["t0"]), max(host["t1"], e["t1"])
    return keep


def _split_overlaps(evs: list[dict]) -> None:
    """Бир жердеги эки белги бир убакта көрүнбөсүн: убакыттары кесилишсе, ортосунан бөлүнөт.
    run #47185461905: «Análisis molecular» менен «Grid…» бир кутуда үстү-үстүнө жазылып калган."""
    evs.sort(key=lambda e: e["start"])
    for i, a in enumerate(evs):
        for b in evs[i + 1:]:
            if b["start"] >= a["end"]:
                continue
            if not _same_place(a, b):
                continue
            mid = (a["t1"] + b["t0"]) / 2 if b["t0"] > a["t1"] else (a["start"] + b["end"]) / 2
            a["end"] = min(a["end"], mid - 0.02)
            b["start"] = max(b["start"], mid)
    evs[:] = [e for e in evs if e["end"] - e["start"] > 0.2]


def _rgb(hexc):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", (hexc or "").strip())
    if not m:
        return None
    h = m.group(1)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def presence_runs(video: Path, events: list[dict], size=(192, 108), thr: float = 0.35) -> list[dict]:
    """Белгилүү белгилердин түсү/орду боюнча ар секунд жергиликтүү скан (Gemini'сиз).
    -> [{"box", "rgb", "a", "b"}] — ошол түстөгү кутуча көрүнгөн үзгүлтүксүз аралыктар."""
    import subprocess

    import numpy as np
    temps = []
    for e in events:
        rgb = _rgb(e.get("bg"))
        if rgb and not any(_same_place(t, e) and sum(abs(x - y) for x, y in zip(rgb, t["rgb"])) < 60 for t in temps):
            temps.append({"box": e["box"], "rgb": rgb})
    if not temps:
        return []
    w, h = size
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps=1,scale={w}:{h}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(raw) // (w * h * 3)
    frames = np.frombuffer(raw[: n * w * h * 3], np.uint8).reshape(n, h, w, 3).astype(np.int16)
    runs = []
    for tp in temps:
        y0, x0, y1, x1 = tp["box"]
        ys, ye = int(y0 / 1000 * h), max(int(y0 / 1000 * h) + 1, int(y1 / 1000 * h))
        xs, xe = int(x0 / 1000 * w), max(int(x0 / 1000 * w) + 1, int(x1 / 1000 * w))
        frac = ((np.abs(frames[:, ys:ye, xs:xe, :] - np.array(tp["rgb"], dtype=np.int16)).sum(-1) < 60)
                .mean(axis=(1, 2)))
        cur = None
        for i in range(n):
            if frac[i] > thr:
                cur = [i, i + 1] if cur is None else [cur[0], i + 1]
            elif cur is not None:
                runs.append({"box": tp["box"], "rgb": tp["rgb"], "a": float(cur[0]), "b": float(cur[1])})
                cur = None
        if cur is not None:
            runs.append({"box": tp["box"], "rgb": tp["rgb"], "a": float(cur[0]), "b": float(cur[1])})
    return runs


def extend_to_presence(events: list[dict], runs: list[dict]) -> list[dict]:
    """Белгинин убакытын ал ЧЫНДАП көрүнгөн аралыкка чейин кеңейтет (Gemini 3 сек сайын караганда башы/аягы
    калып кетет — run #47303016918: «Diagnostic warning» 379–381 сек англисче калган). Окуя менен кесилишкен
    run'дун ичинде ошол жердеги башка окуя жок болсо гана кеңейет. -> камтылбай калган run'дар."""
    missing = []
    for r in runs:
        inside = [e for e in events if _same_place(e, r) and e["start"] < r["b"] and r["a"] < e["end"]]
        if len(inside) == 1:
            e = inside[0]
            e["start"], e["end"] = min(e["start"], r["a"]), max(e["end"], r["b"])
        elif not inside:
            near = [e for e in events if _same_place(e, r) and (0 <= r["a"] - e["end"] <= 2 or 0 <= e["start"] - r["b"] <= 2)]
            if len(near) == 1:
                near[0]["start"], near[0]["end"] = min(near[0]["start"], r["a"]), max(near[0]["end"], r["b"])
            else:
                missing.append(r)
        else:                                   # бир run'да бир нече белги — чек араларын жаңыртабыз (башы/аягы)
            inside.sort(key=lambda e: e["start"])
            inside[0]["start"] = min(inside[0]["start"], r["a"])
            inside[-1]["end"] = max(inside[-1]["end"], r["b"])
    return missing


def ask_missed(gem, video: Path, missing: list[dict], work: Path, log=print) -> list[dict]:
    """Белгилүү эч бир белгиге туура келбеген кутучаларды Gemini'ден сурайт (бир суроо ≤48 кадр)."""
    if not missing:
        return []
    log(f"   🔎 Gemini өткөрүп жиберген болушу мүмкүн белгилер: {len(missing)} жер — кайра каралат")
    out = []
    for i in range(0, len(missing), BATCH):
        part = missing[i:i + BATCH]
        imgs = []
        for k, r in enumerate(part):
            p = work / f"missed_{i + k:03d}.jpg"
            media.ff("-ss", f"{(r['a'] + r['b']) / 2:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=480:-2",
                     "-q:v", "4", str(p))
            imgs.append(p.read_bytes())
        d = gem.vision_json(PROMPT, imgs, VISION_MODELS)
        for f in d.get("frames", []):
            try:
                k = int(f.get("i"))
            except (TypeError, ValueError):
                continue
            if not 0 <= k < len(part):
                continue
            r = part[k]
            for c in f.get("cards") or []:
                bx = _box(c.get("box"))
                if bx and str(c.get("text", "")).strip():
                    out.append({"text": str(c["text"]).strip(), "box": bx, "bg": c.get("bg"), "fg": c.get("fg"),
                                "t0": r["a"], "t1": r["b"], "start": r["a"], "end": r["b"]})
    return out


def find_missed_cards(video: Path, events: list[dict], work: Path, gem, log=print) -> list[dict]:
    """presence_runs + extend_to_presence + ask_missed (events ордунда кеңейет). -> жаңы белгилер."""
    return ask_missed(gem, video, extend_to_presence(events, presence_runs(video, events)), work, log)


def overlapping_cards(cards: list[dict]) -> list[tuple[str, str]]:
    """QA: бир убакта бири-бирин жапкан белгилер (болбошу керек)."""
    bad = []
    for i, a in enumerate(cards):
        for b in cards[i + 1:]:
            if a["start"] < b["end"] and b["start"] < a["end"]:
                ya0, xa0, ya1, xa1 = a["px"]
                yb0, xb0, yb1, xb1 = b["px"]
                if ya0 < yb1 and yb0 < ya1 and xa0 < xb1 and xb0 < xa1:
                    bad.append((a["text"], b["text"]))
    return bad


def translate_cards(gem, events: list[dict], known: dict | None = None) -> dict:
    """Белгилерди которот; `known` — мурун которулгандар (кэш). -> жаңыланган {англисче: испанча}."""
    known = dict(known or {})
    texts = sorted({e["text"] for e in events if e["text"] not in known})
    if texts:
        d = gem.json(json.dumps({"labels": texts}, ensure_ascii=False), TRANSLATE)
        es = d.get("es") or []
        for i, t in enumerate(texts):
            known[t] = str(es[i]).strip() if i < len(es) and str(es[i]).strip() else t
    for e in events:
        e["es"] = known.get(e["text"], e["text"])
    return known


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
        d = gem.vision_json(VERIFY, imgs, VISION_MODELS)
    except DubError as e:
        return {"error": str(e)[:200]}
    overlay = [str(x) for x in d.get("overlay_english") or []]
    if "english_found" in d and "overlay_english" not in d:          # эски формат (тесттер)
        overlay = [str(x) for x in d.get("examples") or []] if d.get("english_found") else []
    return {"english_found": bool(overlay), "examples": overlay,
            "scene": [str(x) for x in d.get("scene_english") or []],
            "model": getattr(gem, "last_model", "")}
