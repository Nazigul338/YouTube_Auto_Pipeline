"""Толук кадрлык анимация кыстармалары: чек-лист, календарь, билдирүүлөр, график, «Жазылуу».

Шаблондор `templates/hyperframes/inserts/` ичинде. Ар бири 1920×1080 тунук ProRes 4444 катмар болуп рендерленет.
Бардык тексттер жана сандар чакыруучудан келет — шаблондо мисал маалымат жок.
Булагы: sautbekosmonbekov-ux/claude-phone-montaj (08/19/21/24/28), автордун уруксаты менен ылайыкташтырылган.

Сынак үлгүсү: `python -m pipeline.hfinserts OUTDIR`
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

from . import hfcards

TEMPLATES = hfcards.REPO / "templates" / "hyperframes" / "inserts"
MIN_DUR = 2.5


def _text(v, limit: int) -> str:
    s = str(v or "").strip()
    if not s or len(s) > limit:
        raise ValueError(f"текст бош же {limit} белгиден узун: {s!r}")
    return s


def clean(kind: str, data: dict) -> dict:
    """Маалыматты текшерет (кадрга батпаган же жетишпеген нерсе — ValueError)."""
    if kind == "checklist":
        items = [_text(x, 38) for x in data.get("items") or []]
        if not 2 <= len(items) <= 4:
            raise ValueError("чек-листте 2–4 пункт болушу керек")
        return {"title": _text(data.get("title"), 34), "items": items}
    if kind == "calendar":
        to = int(data.get("to") or 0)
        if not 2 <= to <= 365:
            raise ValueError("to: 2…365")
        caption = str(data.get("caption") or "").strip()
        return {"label": _text(data.get("label"), 16), "to": to, "caption": _text(caption, 80) if caption else ""}
    if kind == "notifications":
        items = [[_text(a, 20), _text(b, 34)] for a, b in data.get("items") or []]
        if not 2 <= len(items) <= 4:
            raise ValueError("2–4 билдирүү болушу керек")
        return {"items": items}
    if kind == "linechart":
        pts = [[_text(a, 10), float(b)] for a, b in data.get("points") or []]
        if not 3 <= len(pts) <= 7:
            raise ValueError("графикте 3–7 чекит болушу керек")
        pts = [[a, int(b) if b == int(b) else b] for a, b in pts]
        # булаксыз график коюлбайт: фактыларды ойлоп табууга болбойт
        return {"title": _text(data.get("title"), 40), "source": _text(data.get("source"), 90), "points": pts}
    if kind == "subscribe":
        return {"cta": _text(data.get("cta") or "Подписаться", 20), "done": _text(data.get("done") or "Вы подписаны", 20)}
    raise ValueError(f"белгисиз кыстарма: {kind}")


def build_html(kind: str, data: dict, dur: float, accent: str = "#f2c14e", vertical: bool = False) -> str:
    data = clean(kind, data)
    if dur < MIN_DUR:
        raise ValueError(f"узактык {MIN_DUR} секунддан кыска")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        accent = "#f2c14e"
    # `<` коддолот: тексттин ичиндеги </script> барактын кодун буза албайт
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    parts = {"__CSS__": (TEMPLATES / f"{kind}.css").read_text(encoding="utf-8"),
             "__JS__": (TEMPLATES / f"{kind}.js").read_text(encoding="utf-8"),
             "__DUR__": f"{dur:.3f}",
             "__W__": "1080" if vertical else "1920", "__H__": "1920" if vertical else "1080",
             # вертикалдуу (Shorts): ошол эле макет кичирейтилип ортого коюлат
             "__FIT__": "translate(-180px, 555px) scale(0.75)" if vertical else "none", "__ACCENT__": accent, "__DATA__": payload}
    base = (TEMPLATES / "base.html").read_text(encoding="utf-8")
    return re.sub("|".join(parts), lambda m: parts[m.group(0)], base)


def render(kind: str, data: dict, dur: float, workdir: Path, accent: str = "#f2c14e",
           vertical: bool = False) -> tuple[Path | None, str]:
    """(mov же None, түшүндүрмө)."""
    page = build_html(kind, data, dur, accent, vertical)
    ok, why = hfcards.available()
    if not ok:
        return None, why
    proj = Path(workdir).resolve()
    (proj / "assets").mkdir(parents=True, exist_ok=True)
    for name, rel in hfcards.ASSETS.items():
        shutil.copy2(hfcards.tools_dir() / "node_modules" / rel, proj / "assets" / name)
    (proj / "index.html").write_text(page, encoding="utf-8")
    (proj / "hyperframes.json").write_text(json.dumps({"paths": {"assets": "assets"}}), encoding="utf-8")
    return hfcards.render_project(proj, dur, "insert.mov", size=(1080, 1920) if vertical else (1920, 1080))


# Сынак үчүн гана (чыныгы видеого кирбейт)
SAMPLES = {
    "checklist": {"title": "Три шага на сегодня", "items": ["Убери телефон на 30 минут", "Запиши одну задачу", "Начни с двух минут"]},
    "calendar": {"label": "ДЕНЬ", "to": 21, "caption": "Маленький шаг каждый день"},
    "notifications": {"items": [["Чат", "Ты где?"], ["Лента", "Новое видео для тебя"], ["Почта", "Срочно ответь"]]},
    "linechart": {"title": "Пример графика (тестовые числа)", "source": "Тест: числа вымышленные",
                  "points": [["Пн", 2], ["Вт", 5], ["Ср", 4], ["Чт", 8], ["Пт", 11]]},
    "subscribe": {},
}

if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "hf_inserts_sample")
    failed = 0
    for kind, data in SAMPLES.items():
        path, why = render(kind, data, 5.0, out / kind)
        print(kind, path or "ЖОК", why)
        failed += path is None
    sys.exit(1 if failed else 0)
