"""Отчёт: Markdown (телефондо Actions бетинен окулат), HTML, CSV, JSON."""
import csv
import html
import json
import re
from pathlib import Path

NAMES = {"demand": "Аудитория суроо-талабы", "competition": "Атаандаштык (жогору = аз)",
         "recent": "Акыркы видеолордун натыйжасы", "opportunity": "Контент мүмкүнчүлүгү",
         "longterm": "Узак мөөнөттүү потенциал"}

LIMITS = [
    "Баллдар, «мүмкүнчүлүк», темалар жана сунуштар — ушул системанын БААЛООСУ; YouTube'дун расмий көрсөткүчү эмес.",
    "Көрүү/күн = азыркы көрүү ÷ жарыяланган күндөн берки күндөр. Бул өмүрлүк орточо; тарыхый өсүүнү КӨРСӨТПӨЙТ.",
    "Маалымат — издөө натыйжаларынан алынган тандоо, бүт YouTube эмес. Издөө натыйжасы убакытка жана өлкөгө жараша өзгөрөт.",
    "Тил жөндөөсү (relevanceLanguage) натыйжаны кыйшайтат, бирок башка тилдеги видеолорду толук чыпкалабайт.",
    "Жазылуучулар саны YouTube тарабынан тегеректелген; айрым каналдар аны жашырат.",
    "Киреше, RPM/CPM, кармоо (retention), CTR API'де жок — «пайдалуулук» бул отчётто өлчөнбөйт.",
    "2025-жылдан Shorts көрүүлөрү башкача эсептелет — Shorts менен узун видеону түз салыштырбаңыз.",
    "YouTube API эрежелери туунду көрсөткүчтөрдү чектейт жана маалыматты узак сактоого тыюу салат: "
    "бул — жеке изилдөө куралы; отчётту жарыялабаңыз/сатпаңыз, 30 күндөн кийин жаңылаңыз.",
]


def cell(text):
    return re.sub(r"\s+", " ", str(text)).replace("|", "∣").replace("<", "‹").replace(">", "›")


def link(title, url, width=80):
    title = cell(title)
    title = title if len(title) <= width else title[:width - 1] + "…"
    return f"[{title.replace('[', '(').replace(']', ')')}]({url})"


def num(x):
    return "жашырылган" if x is None else f"{x:,.0f}".replace(",", " ")


def shown(score):
    return "—" if score is None else score


def hms(seconds):
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"


def table(head, rows):
    if not rows:
        return "_Маалымат жетишсиз._\n"
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def recommendation(results):
    best = max(results, key=lambda r: r["overall"] or 0)
    score = best["overall"] or 0
    verdict = ("⚪ Баалоого маалымат жетишсиз" if best["overall"] is None else
               "✅ Сынап көрүүгө татыйт" if score >= 6.5 else
               "🟡 Шарттуу: тар багыт тандап сынаңыз" if score >= 5 else "🔴 Бул түрүндө сунушталбайт")
    fmt = [f for f in best["formats"] if f["videos"] >= 5]
    if len(fmt) == 1:
        fmt = {**fmt[0], "note": " — башка узундуктарда салыштырууга видео жетишсиз"}
    else:
        fmt = max(fmt, key=lambda f: f["median_vpd"]) if fmt else None
    return best, verdict, fmt


def markdown(results, usage):
    best, verdict, fmt = recommendation(results)
    out = ["# 🔎 YouTube ниша изилдөө отчёту", f"_{results[0]['generated']} · расмий YouTube Data API v3_", "",
           "## 1. Кыскача жыйынтык",
           f"**{verdict}: «{cell(best['query'])}» — {shown(best['overall'])}/10** (баалоо).", ""]
    out.append(table(["Ниша", "Тил", "Жалпы", *NAMES.values()],
                     [[cell(r["query"]), r["language"] or "—", f"**{shown(r['overall'])}**",
                       *[shown(r["scores"][k][0]) for k in NAMES]]
                      for r in sorted(results, key=lambda r: -(r["overall"] or 0))]))
    for i, r in enumerate(results, 1):
        out += [f"## {i + 1}. «{cell(r['query'])}»",
                f"Тил: {r['language'] or 'чектелген эмес'} · Өлкө: {r['region'] or 'чектелген эмес'} · "
                f"Формат чыпкасы: {r['video_format']} · Тандоо: {len(r['videos'])} видео"]
        out += [f"> ⚠️ {cell(n)}" for n in r["notes"]]
        out += ["", "### Балл кантип эсептелди",
                table(["Көрсөткүч", "Балл", "Эсеп"], [[NAMES[k], shown(r["scores"][k][0]), r["scores"][k][1]] for k in NAMES]),
                "Жалпы = 0.25×суроо-талап + 0.25×атаандаштык + 0.20×акыркы натыйжа + 0.20×мүмкүнчүлүк + 0.10×узак мөөнөт.",
                "", "### 30 / 60 / 90 күн (өлчөнгөн, медиана)",
                table(["Мезгил", "Видео", "Көрүү", "Көрүү/күн", "Лайк", "Комментарий"],
                      [[f"≤{w['days']} күн", w["videos"], num(w["median_views"]), num(w["median_vpd"]),
                        num(w["median_likes"]), num(w["median_comments"])] for w in r["windows"]]),
                "_Жаңы видеолордун көрүү/күн көрсөткүчү адатта жогору болот; мезгилдердин айырмасы өсүү дегенди билдирбейт._"]
        for w in r["windows"]:
            out += ["", f"<details><summary>Эң көп көрүлгөн 10 видео — акыркы {w['days']} күн</summary>", "",
                    table(["Видео", "Канал", "Дата", "Узундук", "Көрүү", "Көрүү/күн", "Лайк", "Коммент"],
                          [[link(v["title"], v["url"]), cell(v["channel"]), v["published"], hms(v["seconds"]),
                            num(v["views"]), num(v["views_per_day"]), num(v["likes"]), num(v["comments"])]
                           for v in w["top"]]), "</details>"]
        out += ["", "### Атаандаштар: изилдөөгө татыктуу 5 канал",
                table(["Канал", "Жазылуучу", "Жалпы көрүү", "Видео саны", "Акыркы видеолордун медианасы",
                       "Медиана көрүү/күн", "Акыркы жүктөө"],
                      [[link(c["name"], c["url"], 40), num(c["subscribers"]), num(c["total_views"]),
                        num(c["video_count"]), f"{num(c['recent_median_views'])} ({c['recent_videos']} видео)",
                        num(c["recent_median_vpd"]), c["latest_upload"]] for c in r["competitors"]]),
                "_Тандоо: 1k–1M жазылуучу, акыркы 45 күндө жүктөгөн, өлчөмүнө салыштырмалуу көрүүсү жогору._",
                "", "### Тренддер: кайталанган ийгиликтүү айкаштар",
                table(["Айкаш", "Видео", "Канал", "Медиана көрүү/күн", "Тандоо медианасынан"],
                      [[cell(p["phrase"]), p["videos"], p["channels"], num(p["median_vpd"]), f"{p['lift']}×"]
                       for p in r["repeated"]]),
                "### Жаңыдан чыгып жаткан сигналдар (тандоо ичинде, баалоо)",
                table(["Айкаш", "Акыркы 30 күндөгү үлүш", "31–90 күндөгү үлүш"],
                      [[cell(p["phrase"]), f"{p['share_recent']:.1%}", f"{p['share_before']:.1%}"]
                       for p in r["emerging"]]),
                "### Ачкыч сөз мүмкүнчүлүктөрү (ар бири өзүнчө издөө менен өлчөндү)",
                f"Чыныгы мүмкүнчүлүк (атаандаштык аз ЖАНА медиана ≥100 көрүү/күн): "
                f"**{sum(k['opportunity'] for k in r['keywords'])}** / {len(r['keywords'])} текшерилген. «аз» = 100k+ канал <20% жана натыйжалардын <30% аталышында гана айкаш бар. Медиана көрүү/күн төмөн болсо, суроо-талап да аз.", "",
                table(["Ачкыч сөз", "Мүмкүнчүлүк", "Атаандаштык", "100k+ каналдар", "Аталышта дал келүү", "Медиана көрүү/күн"],
                      [[cell(k["phrase"]), "✅" if k["opportunity"] else "—", k["level"], f"{k['big_share']:.0%}",
                        f"{k['title_matches']}/{k['results']}", num(k["median_vpd"])] for k in r["keywords"]]),
                f"### Видео темаларынын багыттары ({len(r['topics'])})",
                "_Ар бири чыныгы ийгиликтүү видеого таянат. Аталышты же сюжетти КӨЧҮРБӨҢҮЗ — өз бурчуңузду жазыңыз._", "",
                table(["№", "Далил видео (суроо-талап бар)", "Негизги айкаштар", "Көрүү/күн", "Жазылуучу",
                       "Көрүү÷жазылуучу"],
                      [[n, link(t["video"]["title"], t["video"]["url"]), cell(", ".join(t["angle"]) or "—"),
                        num(t["video"]["views_per_day"]), num(t["subscribers"]), t["ratio"] or "—"]
                       for n, t in enumerate(r["topics"], 1)]),
                "### Узундук боюнча (релеванттуу тандоо)",
                table(["Формат", "Видео", "Медиана көрүү/күн"],
                      [[f["format"], f["videos"], num(f["median_vpd"])] for f in r["formats"]])]
    out += ["", "## Жыйынтык сунуш (баалоо)",
            f"- **Ниша:** «{cell(best['query'])}» — {shown(best['overall'])}/10. {verdict}.",
            f"- **Формат:** {fmt['format'] + ' (медиана ' + num(fmt['median_vpd']) + ' көрүү/күн)' + fmt.get('note', '') if fmt else 'маалымат жетишсиз'}.",
            f"- **Тил:** {best['language'] or 'көрсөтүлгөн эмес'}"
            + ("." if len({r['language'] for r in results}) > 1 else
               " — тилдерди салыштыруу үчүн бир нече тилде издеңиз (мис. `en: ... ; es: ... ; ru: ...`)."),
            "- **Кийинки кадам:** далил видеолорду көрүп, 3–5 сынак видеого өз бурчуңузду тандаңыз; 2–3 жумадан кийин кайра өлчөңүз.",
            "", "## Тобокелдиктер жана чектөөлөр"] + [f"- {x}" for x in LIMITS]
    out += ["", f"_API сарпы: {usage['search_calls']} издөө чакыруусу + {usage['other_units']} башка бирдик; "
                f"кэштен {usage['cache_hits']}. Эски эсеп боюнча ≈ {usage['old_model_units']} бирдик._", ""]
    return "\n".join(out)


def to_html(md):
    """Ушул отчёттун Markdown'ун гана HTML'ге айландырат (баары escape кылынат)."""
    def inline(s):
        s = html.escape(s, quote=True)
        s = re.sub(r"\[([^\]]*)\]\((https://www\.youtube\.com/[\w?=/-]+)\)", r'<a href="\2">\1</a>', s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
        return re.sub(r"^_(.*)_$", r"<i>\1</i>", s)

    body, lines, i = [], md.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            head = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            rest = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[2:])
            body.append(f'<div class="t"><table><tr>{head}</tr>{rest}</table></div>')
            continue
        m = re.match(r"(#{1,3}) (.*)", line)
        d = re.match(r"<details><summary>(.*)</summary>$", line)
        if m:
            body.append(f"<h{len(m[1])}>{inline(m[2])}</h{len(m[1])}>")
        elif d:
            body.append(f"<details><summary>{inline(d[1])}</summary>")
        elif line == "</details>":
            body.append(line)
        elif line.startswith("- "):
            body.append(f"<p>• {inline(line[2:])}</p>")
        elif line.startswith("> "):
            body.append(f'<p class="w">{inline(line[2:])}</p>')
        elif line:
            body.append(f"<p>{inline(line)}</p>")
        i += 1
    css = ("body{font-family:system-ui,sans-serif;line-height:1.5;margin:0 auto;max-width:960px;padding:12px}"
           ".t{overflow-x:auto}table{border-collapse:collapse;font-size:14px;min-width:100%}"
           "td,th{border:1px solid #8886;padding:6px 8px;text-align:left;vertical-align:top;min-width:64px}"
           "th{background:#8882}.w{border-left:4px solid #e8a100;padding-left:8px}"
           "summary{cursor:pointer;padding:8px 0}:root{color-scheme:light dark}")
    return ('<!doctype html><html lang="ky"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>YouTube ниша отчёту</title><style>{css}</style></head><body>{''.join(body)}</body></html>")


def _safe(value):
    """CSV формула инъекциясынан коргоо."""
    return "'" + value if isinstance(value, str) and value[:1] in "=+-@\t\r" else value


def write(results, usage, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    md = markdown(results, usage)
    (out / "report.md").write_text(md, encoding="utf-8")
    (out / "report.html").write_text(to_html(md), encoding="utf-8")
    (out / "data.json").write_text(json.dumps({"results": results, "usage": usage}, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
    video_cols = ["niche", "title", "url", "channel", "published", "seconds", "views", "likes", "comments",
                  "views_per_day"]
    channel_cols = ["niche", "name", "url", "subscribers", "total_views", "video_count", "country"]
    for name, cols, rows in (
            ("videos.csv", video_cols, [{**v, "niche": r["query"]} for r in results for v in r["videos"]]),
            ("channels.csv", channel_cols,
             [{**c, "niche": r["query"]} for r in results for c in r["channels"].values()])):
        with open(out / name, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, cols, extrasaction="ignore")
            w.writeheader()
            w.writerows({k: _safe(row.get(k)) for k in cols} for row in rows)
    return md
