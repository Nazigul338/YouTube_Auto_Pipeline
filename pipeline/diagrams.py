"""Оригиналдуу Remotion диаграммалары + каарман «The Keeper» (Survival History, 2026-12-20).

Бул — документалдык видеодо түшүндүрмө сахналарына (туз/осмос, жер төлө, даталар) сток ордуна өз кыймылдуу
диаграмма коюу. Ниша `diagrams: true` дегенде жана Remotion иштегенде (TEST папка + YTA_REMOTION=1) гана иштейт;
болбосо сток калат (видео токтобойт).

Ирети:
  1. plan()      — Gemini БИР суроо менен диаграмма үчүн сахналарды жана шаблонду сунуштайт (JSON);
  2. validate()  — ЧЫНЫГЫ ЭРЕЖЕ: диаграммадагы бардык сан/дата сценарийдин текстинде БОЛУШУ керек (ойдон сан жок),
                   сөздөр кыска, шаблон/поза белгилүү, сахналар катар эмес, hook'тон кийин;
  3. apply()     — ар диаграмма бир нече кадрды (≤ MAX_SPAN сек) каптайт: ОДИН MP4 рендерленет, ар кадр ошол файлдын
                   өз бөлүгүн (offset) алат; асset id кадр сайын уникалдуу; лицензия: өз эмгегибиз.
Рендер иштебесе — ошол диаграмма өткөрүлөт (сток калат). Эч нерсе ойдон чыгарылбайт, AI баа жасалма коюлбайт.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Callable

from . import remotion_render as rr

TEMPLATES = ("cellar", "osmosis", "timeline")
POSES = ("idle", "point", "think", "surprise", "worry", "cheer", "walk")
MAX_DIAGRAMS = 6
MAX_SPAN = 12.0           # бир диаграмма каптай турган эң көп убакыт (сек)
MIN_SPAN = 4.5            # андан кыска болсо анимация бүтпөйт — өткөрүлөт
MIN_SCENE_ID = 3          # алгачкы сахналар (hook) — сток/кино калсын
TAIL = 0.9                # s8 өтүү үчүн акыркы кадрды узартат → клип ошончо узунураак

PALETTES = [
    {"name": "parchment", "paper": "#efe3c8", "ink": "#2b2118", "accent": "#c4552d", "accent2": "#d79a3b",
     "soil": "#8a6a46", "soil2": "#6f5236", "water": "#3f7fa6"},
    {"name": "slate_blue", "paper": "#dfe6ea", "ink": "#1d2a33", "accent": "#2f6f8f", "accent2": "#e0a43a",
     "soil": "#6e7f86", "soil2": "#56666d", "water": "#c0522d"},
    {"name": "olive", "paper": "#e8e6cf", "ink": "#262a1a", "accent": "#6a7d2b", "accent2": "#c9772f",
     "soil": "#807554", "soil2": "#665c3f", "water": "#3d7a8a"},
    {"name": "rose_clay", "paper": "#f0ddd2", "ink": "#33211d", "accent": "#b5473f", "accent2": "#d3a24a",
     "soil": "#94684f", "soil2": "#74503c", "water": "#456f8c"},
]

PROMPT = """You plan a few explanatory animated diagrams for a history-of-everyday-survival documentary.
The narration is split into numbered scenes. Choose at most {n} scenes where a diagram explains the idea better than
a stock photo. Use ONLY these templates:
- "cellar": underground storage / temperature below the frost line (labels: [frost-line label, storage label, comfort label],
  numbers: [depth, temperature]).
- "osmosis": salt/sugar pulling water out of microbes (labels: [what pulls water, the one-line takeaway]).
- "timeline": real dates of an invention story (events: 2–5 items {{"year","label"}}).

HARD RULES:
- Every number and year you write MUST appear in the scene's narration or elsewhere in the script text (verbatim digits).
  If the script does not contain the needed numbers, do not choose that template for that scene.
- Labels: at most 4 words each; title at most 6 words; English; no new facts.
- Scenes must not be neighbours; do not choose scenes numbered below {min_scene}.
- pose = how the guide character reacts: "point" (explaining), "surprise" (surprising number/fact), "worry" (danger),
  "think" (a question), "cheer" (success), "idle", "walk". side = "left" or "right".
Reply ONLY with JSON: {{"diagrams":[{{"scene":<number>,"template":"...","pose":"...","side":"left|right","title":"...",
"labels":[...],"numbers":[...],"events":[{{"year":"...","label":"..."}}]}}]}}

SCENES:
{scenes}
"""


def enabled(ctx) -> bool:
    nd = getattr(getattr(ctx, "cfg", None), "niche_data", None) or {}
    return bool(nd.get("diagrams")) and rr.active(getattr(ctx, "store", None))


def _digits(s: str) -> list[str]:
    return re.findall(r"\d+(?:[.,]\d+)?", s or "")


_UNITS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
          "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
          "seventeen": 17, "eighteen": 18, "nineteen": 19}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}


def script_numbers(script: str) -> set[str]:
    """Сценарийдеги сандар: цифра менен ЖАНА сөз менен («three», «ninety-five»); 12,000 → 12000 да, 12 жана 000 да."""
    out: set[str] = set()
    for h in re.findall(r"\d+(?:[.,]\d+)*", script or ""):
        out.add(h.replace(",", "."))
        out.add(h.replace(",", ""))
        out.update(x for x in re.split(r"[.,]", h) if x)
    for m in re.finditer(r"\b(" + "|".join(list(_TENS) + list(_UNITS)) + r")(?:[- ](" + "|".join(list(_UNITS)[1:10]) + r"))?\b",
                         (script or "").lower()):
        a, b = m.group(1), m.group(2)
        if a in _TENS:
            out.add(str(_TENS[a] + (_UNITS[b] if b else 0)))
            if b:
                out.add(str(_UNITS[b]))
            out.add(str(_TENS[a]))
        else:
            out.add(str(_UNITS[a]))
    return out


def number_supported(token: str, script: str) -> bool:
    """Диаграммадагы сан сценарийде бар болушу керек (цифра же сөз менен). Жок болсо — ойдон сан, диаграммага түшпөйт."""
    t = token.replace(",", ".")
    nums = script_numbers(script)
    return t in nums or token.replace(",", "") in nums


def _short(s: Any, max_words: int) -> bool:
    return isinstance(s, str) and 0 < len(s.split()) <= max_words and len(s) <= 40


def validate(spec: dict, scene_ids: set[int], script: str) -> tuple[dict | None, str]:
    """(тазаланган spec же None, себеби)."""
    try:
        sid = int(spec.get("scene"))
    except (TypeError, ValueError):
        return None, "сахна номери жок"
    if sid not in scene_ids or sid < MIN_SCENE_ID:
        return None, f"сахна {sid} жарактуу эмес"
    tpl = spec.get("template")
    if tpl not in TEMPLATES:
        return None, f"белгисиз шаблон {tpl}"
    pose = spec.get("pose") if spec.get("pose") in POSES else "point"
    side = spec.get("side") if spec.get("side") in ("left", "right") else "right"
    title = spec.get("title")
    if not _short(title, 6):
        return None, "аталыш өтө узун/бош"
    labels = [x for x in (spec.get("labels") or []) if isinstance(x, str)]
    if not all(_short(x, 5) for x in labels):
        return None, "жазуу өтө узун"
    numbers = [str(x) for x in (spec.get("numbers") or [])]
    events = [e for e in (spec.get("events") or []) if isinstance(e, dict)]
    for tok in [d for x in numbers for d in _digits(x)] + [d for e in events for d in _digits(str(e.get("year", "")))]:
        if not number_supported(tok, script):
            return None, f"«{tok}» сценарийде жок — ойдон сан"
    if tpl == "timeline":
        if not 2 <= len(events) <= 5:
            return None, "timeline үчүн 2–5 окуя керек"
        if not all(_short(str(e.get("label", "")), 4) and re.fullmatch(r"\d{3,4}", str(e.get("year", ""))) for e in events):
            return None, "окуя форматы туура эмес"
        events = [{"year": str(e["year"]), "label": str(e["label"])} for e in events]
    elif tpl == "cellar":
        if len(labels) < 3 or len(numbers) < 2:
            return None, "cellar үчүн 3 жазуу жана 2 сан керек"
    elif tpl == "osmosis" and len(labels) < 2:
        return None, "osmosis үчүн 2 жазуу керек"
    return {"scene": sid, "template": tpl, "pose": pose, "side": side, "title": title.strip(),
            "labels": [x.strip() for x in labels], "numbers": numbers, "events": events if tpl == "timeline" else []}, "ok"


def pick_palette(video_id: str, registry: dict | None) -> dict:
    used = [v.get("diagram_palette") for k, v in sorted(((registry or {}).get("videos") or {}).items()) if k != video_id]
    seed = int(hashlib.md5(video_id.encode()).hexdigest(), 16)
    order = sorted(range(len(PALETTES)), key=lambda i: (used.count(PALETTES[i]["name"]), (i ^ seed) % 7))
    return PALETTES[order[0]]


def plan(ctx, g, scenes: list[dict], script: str, log=print) -> list[dict]:
    """Gemini (1 суроо) → validate. Кэш: script/diagrams_plan.json."""
    cache = ctx.path("script", "diagrams_plan.json")
    ids = {int(s["id"]) for s in scenes}
    if cache.exists():
        try:
            return json.loads(cache.read_text(encoding="utf-8"))["diagrams"]
        except Exception:
            pass
    numbered = "\n".join(f"{s['id']}. {s.get('text', '')}" for s in scenes)
    data = g.json(PROMPT.format(n=MAX_DIAGRAMS, min_scene=MIN_SCENE_ID, scenes=numbered),
                  purpose="diagram_plan", temperature=0.4)
    raw = data.get("diagrams") if isinstance(data, dict) else data
    good, last = [], -10
    rejected = []
    for spec in raw if isinstance(raw, list) else []:
        if not isinstance(spec, dict):
            continue
        v, why = validate(spec, ids, script)
        if v is None:
            rejected.append(why)
            continue
        if abs(v["scene"] - last) <= 1 or any(abs(v["scene"] - x["scene"]) <= 1 for x in good):
            rejected.append(f"сахна {v['scene']} кошуна диаграмма менен катар")
            continue
        good.append(v)
        last = v["scene"]
        if len(good) >= MAX_DIAGRAMS:
            break
    good.sort(key=lambda x: x["scene"])
    log(f"   📐 Диаграммалар: сунушталды {len(raw) if isinstance(raw, list) else 0}, кабыл алынды {len(good)}"
        + (f"; четке кагылды: {'; '.join(rejected[:4])}" if rejected else ""))
    cache.write_text(json.dumps({"diagrams": good, "rejected": rejected}, ensure_ascii=False, indent=1), encoding="utf-8")
    return good


def apply(ctx, shots: list[dict], licenses: list[dict], specs: list[dict], palette: dict, log=print,
          render: Callable[..., Path] | None = None, guide: bool = True) -> dict:
    """Диаграмма сахналарынын кадрларын алмаштырат (shots жана licenses ТҮЗ өзгөрөт). → отчет."""
    render = render or rr.render
    lic_by_shot = {l["shot"]: l for l in licenses}
    cdir = ctx.path("clips")
    done, skipped, replaced = [], [], 0
    for spec in specs:
        group = sorted((s for s in shots if s["scene"] == spec["scene"]), key=lambda s: s["i"])
        span, take = 0.0, []
        for s in group:
            if span + s["dur"] > MAX_SPAN and take:
                break
            take.append(s)
            span += s["dur"]
        if span < MIN_SPAN:
            skipped.append({"scene": spec["scene"], "why": f"сахна өтө кыска ({span:.1f} сек)"})
            continue
        name = f"diagram_{ctx.video_id}_s{spec['scene']}.mp4"
        out = cdir / name
        props = {"template": spec["template"], "seconds": round(span + TAIL, 2),
                 "seed": f"{ctx.video_id}-{spec['scene']}", "palette": {k: v for k, v in palette.items() if k != "name"},
                 "title": spec["title"], "labels": spec["labels"], "numbers": spec["numbers"],
                 "events": spec["events"], "guide": {"pose": spec["pose"], "side": spec["side"]} if guide else None}
        try:
            render("Diagram", props, out, log=log)
        except Exception as e:                       # рендер иштебесе — сток калат, видео токтобойт
            skipped.append({"scene": spec["scene"], "why": f"рендер катасы: {str(e)[:120]}"})
            out.unlink(missing_ok=True)
            continue
        t0 = 0.0
        for k, s in enumerate(take):
            s.update({"kind": "video", "asset": f"diagram:{ctx.video_id}:{spec['scene']}:{k}", "file": name,
                      "source": "diagram", "query": spec["template"], "url": "", "page_url": "", "tier": "own",
                      "match": 1.0, "reused": False, "real_duration": round(span + TAIL, 2),
                      "offset": round(t0, 3), "diagram": spec["template"]})
            s.pop("extend", None)
            s.pop("ai_score", None)
            lic_by_shot[s["i"]].update({"type": "video", "source": "diagram", "id": s["asset"], "author": "own",
                                        "page_url": "", "license": "Original work (generated in-house with Remotion)",
                                        "license_url": "", "file": name, "query": spec["template"]})
            t0 += s["dur"]
            replaced += 1
        done.append({"scene": spec["scene"], "template": spec["template"], "pose": spec["pose"],
                     "shots": [s["i"] for s in take], "seconds": round(span, 2), "file": name})
    return {"diagrams": done, "skipped": skipped, "shots_replaced": replaced, "palette": palette["name"]}
