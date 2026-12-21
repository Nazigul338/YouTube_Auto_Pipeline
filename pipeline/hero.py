"""Анимациялык сахналар: каарман + SVG фон (Remotion «HeroScene»), stock ордуна (Survival History, 2026-12-21).

Колдонуучунун чечими: референс (The Shelter Log) сыяктуу — каарман ар сахнада, ошол чөйрөдө аракет кылат.
Ниша `hero: true` жана Remotion иштегенде (TEST папка + YTA_REMOTION=1) гана иштейт; болбосо сток калат.

  plan()     — Gemini БИР суроо: ар сахнага фон/поза/тарап/кыска жазуу/буюмдар (JSON);
  validate   — enum'дар белгилүү, жазуу сахнанын текстинен САЛАМ цитата (≤8 сөз), буюм ≤3; жараксыз талаа → демейки;
  apply()    — ар сахна ≤MAX_SPAN сек кесиндилерге бөлүнүп рендерленет; shots/licenses түз өзгөрөт.
Рендер иштебесе — ошол сахнада сток калат. Диаграмма алган сахналар өткөрүлөт. Жасалма AI баа коюлбайт.
"""
from __future__ import annotations

import json
import re
from typing import Callable

from . import remotion_render as rr

BGS = ("winter", "cellar", "cabin", "sea")
SPRITES = ("chop", "fire", "run", "map", "stand", "back")
SIDES = ("left", "right", "center")
PROPS = ("jar", "ice", "barrel", "lantern", "cabbage")
MAX_SPAN = 12.0
TAIL = 0.9
MAX_CAPTION_WORDS = 8

PROMPT = """You direct an animated documentary about everyday survival history. One hero character (a young traveller
in a winter jacket and red headband) appears in EVERY scene. For each numbered scene pick how the scene is drawn.
Allowed values only:
- bg: "winter" (outdoors, snow, trees), "cellar" (underground storage), "cabin" (indoors, wooden room), "sea" (ships, water)
- sprite (hero pose): "chop" (chopping wood / hard work), "fire" (crouching by a campfire, cooking, warmth),
  "run" (hurry, danger, journey), "map" (planning, looking at a plan or route), "stand" (neutral, explaining),
  "back" (seen from behind, looking at something far away)
- side: "left", "right" or "center" (alternate between scenes)
- props: up to 3 of "jar","ice","barrel","lantern","cabbage" that match the scene (or [])
- caption: 3–8 words COPIED VERBATIM from that scene's narration (the key phrase), or "" if nothing fits.
Vary the pose and background between neighbouring scenes. Do not invent anything not in the narration.
Reply ONLY with JSON: {{"scenes":[{{"scene":<number>,"bg":"...","sprite":"...","side":"...","props":[...],"caption":"..."}}]}}

SCENES:
{scenes}
"""


def enabled(ctx) -> bool:
    nd = getattr(getattr(ctx, "cfg", None), "niche_data", None) or {}
    return bool(nd.get("hero")) and rr.active(getattr(ctx, "store", None))


def caption_ok(caption: str, text: str) -> bool:
    c = " ".join(re.sub(r"[^a-z0-9 ]+", " ", (caption or "").lower()).split())
    t = " ".join(re.sub(r"[^a-z0-9 ]+", " ", (text or "").lower()).split())
    return bool(c) and 1 <= len(c.split()) <= MAX_CAPTION_WORDS and c in t


def validate(spec: dict, text: str) -> dict:
    """Жараксыз талаа — демейки (сахна өзү чыгарылбайт)."""
    bg = spec.get("bg") if spec.get("bg") in BGS else "winter"
    sprite = spec.get("sprite") if spec.get("sprite") in SPRITES else "stand"
    side = spec.get("side") if spec.get("side") in SIDES else "left"
    props = [p for p in (spec.get("props") or []) if p in PROPS][:3] if isinstance(spec.get("props"), list) else []
    cap = str(spec.get("caption") or "").strip()
    cap = cap if caption_ok(cap, text) else ""
    return {"scene": int(spec["scene"]), "bg": bg, "sprite": sprite, "side": side, "props": props, "caption": cap}


def plan(ctx, g, scenes: list[dict], log=print) -> list[dict]:
    """Бардык сахналар үчүн план (Gemini 1 суроо). Кэш: script/hero_plan.json."""
    cache = ctx.path("script", "hero_plan.json")
    if cache.exists():
        try:
            return json.loads(cache.read_text(encoding="utf-8"))["scenes"]
        except Exception:
            pass
    numbered = "\n".join(f"{s['id']}. {s.get('text', '')}" for s in scenes)
    raw = []
    try:
        data = g.json(PROMPT.format(scenes=numbered), purpose="hero_plan", temperature=0.5)
        raw = data.get("scenes") if isinstance(data, dict) else data
    except Exception as e:                           # Gemini жооп бербесе — демейки план (сахна бош калбайт)
        log(f"   ⚠ Hero план Gemini'ден алынган жок ({str(e)[:100]}) — демейки позалар")
    by = {}
    for spec in raw if isinstance(raw, list) else []:
        try:
            by[int(spec["scene"])] = spec
        except Exception:
            continue
    out, prev = [], None
    for k, s in enumerate(scenes):
        sid = int(s["id"])
        spec = validate(by.get(sid) or {"scene": sid, "sprite": SPRITES[k % 5], "bg": BGS[k % 3],
                                        "side": "left" if k % 2 == 0 else "right"}, s.get("text", ""))
        if prev and (prev["sprite"], prev["side"]) == (spec["sprite"], spec["side"]):
            spec["side"] = "right" if spec["side"] != "right" else "left"      # катар бирдей композиция болбосун
        out.append(spec)
        prev = spec
    log(f"   🎭 Hero план: {len(out)} сахна; Gemini сунушу {len(by)}; "
        f"жазуулар {sum(1 for x in out if x['caption'])}; позалар {sorted({x['sprite'] for x in out})}")
    cache.write_text(json.dumps({"scenes": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def apply(ctx, shots: list[dict], licenses: list[dict], specs: list[dict], skip: set[int], log=print,
          render: Callable[..., object] | None = None) -> dict:
    render = render or rr.render
    lic_by_shot = {l["shot"]: l for l in licenses}
    cdir = ctx.path("clips")
    done, skipped, replaced = [], [], 0
    for spec in specs:
        sid = spec["scene"]
        if sid in skip:
            continue
        group = sorted((s for s in shots if s["scene"] == sid and s.get("source") != "diagram"), key=lambda s: s["i"])
        chunks, cur, span = [], [], 0.0
        for s in group:
            if cur and span + s["dur"] > MAX_SPAN:
                chunks.append((cur, span))
                cur, span = [], 0.0
            cur.append(s)
            span += s["dur"]
        if cur:
            chunks.append((cur, span))
        for c, (take, span) in enumerate(chunks):
            name = f"hero_{ctx.video_id}_s{sid}_{c}.mp4"
            out = cdir / name
            props = {"seconds": round(span + TAIL, 2), "bg": spec["bg"], "sprite": spec["sprite"], "side": spec["side"],
                     "caption": spec["caption"] if c == 0 else "", "props": spec["props"], "seed": f"{ctx.video_id}-{sid}-{c}"}
            try:
                render("HeroScene", props, out, log=log)
            except Exception as e:
                skipped.append({"scene": sid, "why": f"рендер катасы: {str(e)[:120]}"})
                out.unlink(missing_ok=True)
                continue
            t0 = 0.0
            for s in take:
                s.update({"kind": "video", "asset": f"hero:{ctx.video_id}:{sid}:{s['i']}", "file": name,
                          "source": "hero", "query": f"{spec['bg']}/{spec['sprite']}", "url": "", "page_url": "",
                          "tier": "own", "match": 1.0, "reused": False, "real_duration": round(span + TAIL, 2),
                          "offset": round(t0, 3), "hero": spec["sprite"]})
                s.pop("extend", None)
                s.pop("ai_score", None)
                lic_by_shot[s["i"]].update({"type": "video", "source": "hero", "id": s["asset"], "author": "own",
                                            "page_url": "", "license": "Original work (generated in-house with Remotion)",
                                            "license_url": "", "file": name, "query": f"{spec['bg']}/{spec['sprite']}"})
                t0 += s["dur"]
                replaced += 1
            done.append({"scene": sid, "bg": spec["bg"], "sprite": spec["sprite"], "shots": [s["i"] for s in take],
                         "seconds": round(span, 2), "file": name})
    return {"scenes": done, "skipped": skipped, "shots_replaced": replaced}
