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
import random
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
SHOTS = ("wide", "medium", "close", "insert", "silhouette")
MOVES = ("push", "pull", "panl", "panr")
CUT_MIN, CUT_MAX = 3.0, 5.0          # бир кадрдын узактыгы (референс: орточо 3.5 сек)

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


def plan_cuts(span: float, spec: dict, seed: str, prev: dict | None = None) -> list[dict]:
    """Кадр грамматикасы: клипти 3–5 сек кадрларга бөлөт (wide/medium/close/insert/silhouette), ар кадрга камера кыймылы.
    Детерминдүү (seed боюнча), Gemini'ге көз каранды эмес. `prev` — мурунку кадр {shot, side, move}: катар кайталанбайт.
    Акыркы кадр клиптин куйругун (TAIL) да камтыйт."""
    total = span + TAIL
    n_min = max(1, -(-int(round(span * 100)) // int(CUT_MAX * 100)))      # ceil(span/5)
    n_max = max(n_min, int(span // CUT_MIN))
    n = min(max(round(span / 4.0), n_min), n_max)
    rnd = random.Random(seed)
    base = span / n
    durs = [base] * n
    for k in range(n - 1):                                         # жеңил ритм өзгөрүүсү, сумма сакталат
        d = rnd.uniform(-0.35, 0.35)
        if CUT_MIN <= durs[k] + d <= CUT_MAX and CUT_MIN <= durs[k + 1] - d <= CUT_MAX:
            durs[k] += d
            durs[k + 1] -= d
    durs[-1] += TAIL
    props = bool(spec.get("props"))
    last_shot = (prev or {}).get("shot")
    last_side = (prev or {}).get("side")
    last_move = (prev or {}).get("move")
    out, at = [], 0.0
    for k in range(n):
        pool = [x for x in SHOTS if x != last_shot and (x != "insert" or props)]
        if k == 0 and not prev:
            pool = [x for x in pool if x in ("wide", "medium")]
        # эң сейрек колдонулган эмес — айлампа менен ар түрдүүлүк; seed боюнча тандоо
        shot = rnd.choice(pool)
        moves = [m for m in MOVES if m != last_move]
        move = rnd.choice(moves)
        sides = [x for x in SIDES if x != last_side] if shot not in ("insert",) else [spec["side"]]
        side = rnd.choice(sides) if k or prev else spec["side"]
        sprite = "back" if shot in ("wide", "silhouette") and spec["sprite"] != "back" else spec["sprite"]
        out.append({"at": round(at, 2), "dur": round(durs[k], 2), "shot": shot, "move": move, "sprite": sprite, "side": side})
        at += durs[k]
        last_shot, last_side, last_move = shot, side, move
    assert abs(sum(c["dur"] for c in out) - total) < 0.1
    return out


def check_cuts(cuts: list[dict], total: float) -> list[str]:
    """QA: кадр 5 сек'тен узун эмес, катар бирдей (shot, side) эмес, жалпы убакыт толук. Кемчиликтер тизмеси."""
    bad = []
    for c in cuts:
        if c["dur"] > CUT_MAX + 0.9 + 0.05:                        # акыркы кадр TAIL менен
            bad.append(f"кадр {c['at']}с: {c['dur']}с өтө узун")
    for a, b in zip(cuts, cuts[1:]):
        if (a["shot"], a["side"]) == (b["shot"], b["side"]):
            bad.append(f"катар бирдей композиция {b['at']}с")
    if cuts and abs(cuts[-1]["at"] + cuts[-1]["dur"] - total) > 0.15:
        bad.append("кадрлар клипти толук жаппайт")
    return bad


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
    prev = None                                                    # мурунку кадр (сахналар аралыгында да кайталанбасын)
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
            cuts = plan_cuts(span, spec, f"{ctx.video_id}-{sid}-{c}", prev)
            props = {"seconds": round(span + TAIL, 2), "bg": spec["bg"], "sprite": spec["sprite"], "side": spec["side"],
                     "caption": spec["caption"] if c == 0 else "", "props": spec["props"], "seed": f"{ctx.video_id}-{sid}-{c}",
                     "cuts": cuts}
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
            prev = cuts[-1]
            done.append({"scene": sid, "bg": spec["bg"], "sprite": spec["sprite"], "shots": [s["i"] for s in take],
                         "seconds": round(span, 2), "file": name, "cuts": [(k["shot"], k["move"], k["dur"]) for k in cuts]})
    return {"scenes": done, "skipped": skipped, "shots_replaced": replaced}
