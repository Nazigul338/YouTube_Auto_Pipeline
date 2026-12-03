"""Сценарийди БӨЛҮК-БӨЛҮК жаздыруу (2026-12-03; колдонуучунун уруксаты).

Себеп: Video_007'нин 5 run'у s1'де кулады — бир суроо менен жазылган сценарийде формат эрежелери (бир окуя 25–65%да,
10–25% көлөмү, диалогсуз, ≤40 сек бурулушсуз жер, 1100–1200 сөз) бузулуп, «оңдоо» аларды жаңы бузуулар менен
алмаштырып келген (формат оңдоосу 1500+ сөзгө чейин узартып, кыскартуу форматты кайра бузган).

Жаңы ыкма — форматты КОНСТРУКЦИЯСЫ менен камсыздоо:
  1) план (бир JSON суроо): аталыш, карточка, ар 7 бөлүктүн 2–4 ою, ЖАЛГЫЗ окуянын кыскача мазмуну;
  2) жазуу (бир суроо): 7 бөлүк `### <ключ>` белгилери менен, ар бөлүккө сөз бюджети (окуя ~33%да башталат, ~16%);
  3) бюджеттен ±25% ашкан же кем бөлүк гана кайра жазылат (≤2 айлампа).
Жыйынтык мурунку форматтагы draft («НАЗВАНИЕ:/КАРТОЧКА:» + текст) — андан аркы текшерүүлөр (факт, узундук, формат,
hook баасы, оригиналдуулук) ӨЗГӨРБӨЙТ жана сапат дарбазасы катары кала берет. Ката болсо — мурунку бир суроолуу жол.
"""
from __future__ import annotations

import json
import re

KEYS = ["hook", "problem", "causes", "story", "meaning", "practice", "finale"]
# 1150 сөз: окуя 45+140+200 = 385-сөздөн (33%) башталат, көлөмү 190 (16.5%) — эрежелердин ортосунда
BUDGET = {"hook": 45, "problem": 140, "causes": 200, "story": 190, "meaning": 140, "practice": 300, "finale": 135}
TOLERANCE = 0.25
NAMES = {"hook": "HOOK — первые ~20 секунд", "problem": "психологическая проблема зрителя",
         "causes": "причины (почему так происходит)",
         "story": "ОДНА жизненная история-пример (вымышленная, начинается со слов «Представь…» или «Например…»)",
         "meaning": "психологический смысл этой истории и возвращение к теме",
         "practice": "3–4 практических шага и одно упражнение", "finale": "сильный, честный финал"}

PLAN_PROMPT = """{role}

ТЕМА ВИДЕО: {topic}
СТИЛЬ: {style}
ТИП HOOK'А: {hook}

Составь ПЛАН сценария (~8 минут, 7 частей строго по порядку: {keys}). Верни ТОЛЬКО JSON:
{{"title": "<честное название до 70 символов>", "card": "<2–5 слов для экрана>",
  "story": "<2 предложения: кто (вымышленный человек), ситуация, поворот, чем закончилось — без диалогов>",
  "sections": [{{"key": "<ключ>", "points": ["<мысль/вопрос/пример>", "..."]}}]}}
В каждой части 2–4 пункта; в каждой части хотя бы один вопрос к зрителю или поворот мысли.
История — ТОЛЬКО одна и ТОЛЬКО в части story; в других частях нет историй о конкретных людях.
Не повторяй начала, примеры и метафоры наших прошлых видео:
{avoid}
"""

WRITE_PROMPT = """{role}

ТЕМА ВИДЕО: {topic}
СТИЛЬ ПОВЕСТВОВАНИЯ: {style}

ПРАВИЛА КАНАЛА:
{rules}
- Текст только для озвучки: живой разговорный русский, абзацы по 2–5 предложений, без ремарок, эмодзи и списков.
- Запрещены выдуманные исследования, проценты, имена учёных и цитаты; без медицинских советов.
- Без мотивационных штампов; каждый абзац добавляет новую мысль, объяснение, пример или практическую пользу.

ПЛАН (следуй ему):
{plan}

Напиши сценарий из 7 частей. Перед КАЖДОЙ частью отдельная строка-метка `### <ключ>` (метки потом удалятся).
Объём каждой части (слов) — СТРОГО около указанного:
{budgets}
ОБЯЗАТЕЛЬНО:
- hook: первое предложение не длиннее 16 слов; тип hook'а — {hook}; без приветствий; не начинай с: {banned}.
- В КАЖДОЙ части примерно через каждые 60–80 слов — новый вопрос к зрителю, новая мысль или поворот.
- story: ОДНА вымышленная история, начинается со слов «Представь…» или «Например…»; рассказчик пересказывает её
  своими словами — БЕЗ диалогов, без прямой речи и кавычек, без слов «реальная история», «мой знакомый».
- В частях кроме story — никаких историй о конкретных людях (допустим только пример в одно предложение).
- meaning: объясни психологический смысл истории и вернись к теме зрителя.
Верни только 7 частей с метками.
"""

SECTION_PROMPT = """Перепиши только эту часть сценария («{name}») так, чтобы в ней было около {target} слов
(сейчас {n}). Сохрани смысл, стиль и связку с соседними частями. {extra}
Без заголовков и пояснений — верни только текст части.

Перед этой частью: «{before}»
После этой части: «{after}»

ЧАСТЬ:
{text}"""


def _words(s: str) -> int:
    return len(s.split())


def parse_sections(raw: str) -> dict[str, str]:
    """`### ключ` белгилери боюнча бөлөт. Белгисиз ключ же жетишпеген бөлүк болсо — ValueError."""
    parts: dict[str, str] = {}
    cur = None
    buf: list[str] = []
    for line in raw.replace("\r", "").split("\n"):
        m = re.match(r"^\s*#{2,4}\s*([a-zA-Z_]+)\s*$", line)
        if m and m.group(1).lower() in KEYS:
            if cur:
                parts[cur] = "\n".join(buf).strip()
            cur, buf = m.group(1).lower(), []
            continue
        if cur:
            buf.append(line)
    if cur:
        parts[cur] = "\n".join(buf).strip()
    missing = [k for k in KEYS if not parts.get(k)]
    if missing:
        raise ValueError(f"бөлүктөр жок: {missing}")
    return parts


def off_budget(parts: dict[str, str], budget: dict[str, int] = BUDGET, tol: float = TOLERANCE) -> list[str]:
    return [k for k in KEYS if abs(_words(parts[k]) - budget[k]) > tol * budget[k]]


def draft(g, *, role: str, topic: str, style: str, hook: str, rules: str, avoid: str, banned: str,
          log=print, words_target: int = 1150) -> tuple[str, dict]:
    """→ (draft «НАЗВАНИЕ/КАРТОЧКА + текст», маалымат). Ката болсо — Exception (чакыруучу мурунку жолго өтөт)."""
    from .gemini import parse_json

    scale = words_target / sum(BUDGET.values())
    budget = {k: max(25, round(v * scale)) for k, v in BUDGET.items()}
    plan = g.json(PLAN_PROMPT.format(role=role, topic=topic, style=style, hook=hook, keys=", ".join(KEYS),
                                     avoid=avoid), purpose="script_plan", temperature=0.9)
    if isinstance(plan, str):
        plan = parse_json(plan)
    if not isinstance(plan, dict) or not plan.get("sections"):
        raise ValueError("план бош")
    plan_txt = "\n".join(f"- {s.get('key')}: " + "; ".join(str(p) for p in (s.get("points") or []))
                         for s in plan["sections"] if isinstance(s, dict))
    plan_txt += f"\n- ИСТОРИЯ (единственная, в части story): {plan.get('story', '')}"
    budgets = "\n".join(f"- {k} ({NAMES[k]}): ~{budget[k]} слов" for k in KEYS)
    raw = g.text(WRITE_PROMPT.format(role=role, topic=topic, style=style, rules=rules, plan=plan_txt,
                                     budgets=budgets, hook=hook, banned=banned),
                 purpose="script_draft", temperature=0.9)
    parts = parse_sections(raw)
    fixes = 0
    for round_ in range(2):
        bad = off_budget(parts, budget)
        if not bad:
            break
        for k in bad:
            i = KEYS.index(k)
            n, target = _words(parts[k]), budget[k]
            extra = ("Убери повторы и второстепенное." if n > target else
                     "Добавь конкретики и один вопрос к зрителю, без «воды».")
            if k == "story":
                extra += " Это ОДНА история без диалогов и прямой речи, начинается с «Представь…» или «Например…»."
            new = g.text(SECTION_PROMPT.format(name=NAMES[k], target=target, n=n, extra=extra,
                                               before=" ".join(parts[KEYS[i - 1]].split()[-12:]) if i else "-",
                                               after=" ".join(parts[KEYS[i + 1]].split()[:12]) if i + 1 < len(KEYS)
                                               else "-", text=parts[k]),
                         purpose="script_section", temperature=0.6).strip()
            new = re.sub(r"^\s*#{2,4}\s*\w+\s*$", "", new, flags=re.M).strip()
            if new and abs(_words(new) - target) < abs(n - target):
                parts[k] = new
            fixes += 1
    body = "\n\n".join(parts[k] for k in KEYS)
    sizes = {k: _words(parts[k]) for k in KEYS}
    info = {"plan": plan, "budget": budget, "sizes": sizes, "section_fixes": fixes,
            "story_start_share": round(sum(sizes[k] for k in KEYS[:3]) / max(1, sum(sizes.values())), 3)}
    log(f"   🧱 Бөлүк-бөлүк сценарий: {sizes} (бюджет {budget}); окуя ~{info['story_start_share']:.0%}дан; "
        f"бөлүк оңдоо {fixes}")
    title = str(plan.get("title") or "").strip()
    card = str(plan.get("card") or "").strip()
    return f"НАЗВАНИЕ: {title}\nКАРТОЧКА: {card}\n\n{body}", info


def dump(info: dict) -> str:
    return json.dumps(info, ensure_ascii=False, indent=1)
