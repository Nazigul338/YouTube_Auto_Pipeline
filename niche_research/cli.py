"""Буйрук сабы: python -m niche_research "en: ancient history ; es: historia antigua"."""
import argparse
import os
import re
import sys

from . import analyze, report
from .api import ApiError, QuotaError, YouTube

MAX_NICHES = 4


def parse_queries(text, default_language=None):
    """«en: a ; es: b ; c» → [(тил, суроо)]."""
    out = []
    for part in re.split(r"[;\n]+", text):
        m = re.match(r"\s*([a-z]{2})\s*:\s*(.+)", part)
        language, query = (m[1], m[2]) if m else (default_language, part)
        if query.strip():
            out.append((language, query.strip()[:100]))
    return out


def main(argv=None, youtube=None):
    env = os.environ.get
    p = argparse.ArgumentParser(prog="niche_research", description="YouTube ниша изилдөө")
    p.add_argument("queries", nargs="?", default=env("NICHE_QUERY", ""), help="ниша(лар), `;` менен ажыратылат")
    p.add_argument("--language", default=env("NICHE_LANGUAGE", ""), help="en, es, ru …")
    p.add_argument("--region", default=env("NICHE_REGION", ""), help="US, ES, RU …")
    p.add_argument("--format", default=env("NICHE_FORMAT", "any"), choices=["any", "long", "short"])
    p.add_argument("--verify", type=int, default=15, help="текшерилчү ачкыч сөз саны (ар бири 1 издөө)")
    p.add_argument("--out", default="niche_reports")
    p.add_argument("--cache", default=".niche_cache")
    args = p.parse_args(argv)

    queries = parse_queries(args.queries, args.language.strip().lower() or None)
    if not queries:
        p.error("ниша жазыңыз")
    if len(queries) > MAX_NICHES:
        p.error(f"бир жолу эң көп {MAX_NICHES} ниша (квотаны үнөмдөө үчүн)")
    region = args.region.strip().upper() or None
    if region and not re.fullmatch(r"[A-Z]{2}", region):
        p.error("өлкө коду 2 тамга болушу керек (US, ES, RU)")

    results, failed = [], []
    try:
        yt = youtube or YouTube(env("YOUTUBE_API_KEY"), cache_dir=args.cache, max_searches=90)
        for language, query in queries:
            print(f"🔎 {language or '—'}: {query}", flush=True)
            try:
                results.append(analyze.research(yt, query, language, region, args.format,
                                                verify=max(0, min(args.verify, 20))))
            except QuotaError as e:
                failed.append(f"{query}: {e}")
                break
    except ApiError as e:
        failed.append(str(e))
    for f in failed:
        print(f"❌ {f}", file=sys.stderr)
    if not results:
        return 1

    for language, query in queries[len(results):]:
        results[0]["notes"].append(f"«{query}» изилденген жок (квота).")
    usage = yt.usage()
    md = report.write(results, usage, args.out)
    if env("GITHUB_STEP_SUMMARY"):
        with open(env("GITHUB_STEP_SUMMARY"), "a", encoding="utf-8") as f:
            f.write(md[:900_000])
    for r in results:
        print(f"✅ «{r['query']}» {r['overall']}/10 · видео {len(r['videos'])} (релеванттуу {r['pool_size']}) · "
              f"канал {len(r['channels'])} · тема {len(r['topics'])} · ачкыч сөз {len(r['keywords'])} "
              f"(аз: {sum(k['level'] == 'аз' for k in r['keywords'])}) · атаандаш {len(r['competitors'])}")
        print("   баллдар: " + ", ".join(f"{k}={v[0]}" for k, v in r["scores"].items()))
        for n in r["notes"]:
            print(f"   ⚠️ {n}")
    print(f"📊 Квота: издөө {usage['search_calls']}, башка {usage['other_units']}, кэш {usage['cache_hits']}")
    print(f"📄 Отчёт: {args.out}/report.html")
    return 0
