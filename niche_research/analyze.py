"""Чогултуу жана анализ. Өлчөнгөн маалымат менен баалоолор ачык ажыратылат."""
import math
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from statistics import median

from .api import ApiError, QuotaError

SHORT_MAX = 180        # ≤3 мин: «Shorts узундугу» (API Shorts экенин айтпайт)
BIG_SUBS = 100_000
SMALL_SUBS = 50_000
MIN_POOL = 10
MIN_DEMAND_VPD = 100   # мындан төмөн болсо «аз атаандаштык» мүмкүнчүлүк эмес
WEIGHTS = {"demand": .25, "competition": .25, "recent": .20, "opportunity": .20, "longterm": .10}

STOPWORDS = set("""
a an and are as at be but by can do for from had has have he her his how i if in into is it its just me my no not of
on or our out she so than that the their them then there these they this to up us was we were what when where which
who why will with you your vs ft official video videos new full episode part shorts short youtube subscribe
el la los las un una unos unas y o de del al en con por para que como qué cómo es son su sus lo le se no si mi tu más
pero sin sobre este esta estos estas video nuevo completo
и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только ее мне было вот от меня еще
нет о из ему теперь когда даже ну ли если уже или быть был него до вас это эти этот для про при что чтобы их мы
видео новый часть серия
o os as um uma e de da do das dos em no na para com que como por é mais seu sua
der die das und oder mit von zu im ist ein eine für auf den dem wie
le les des une et est pour avec dans sur qui que comment
жана менен үчүн бул ошол да де
""".split())


def parse_duration(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def _int(value):
    return int(value) if value is not None else None


def parse_video(item, now):
    sn, st = item["snippet"], item.get("statistics", {})
    seconds = parse_duration(item.get("contentDetails", {}).get("duration"))
    views = _int(st.get("viewCount"))
    if views is None or not seconds or sn.get("liveBroadcastContent", "none") != "none":
        return None
    published = datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
    age = max((now - published).total_seconds() / 86400, 1.0)
    return {
        "id": item["id"], "url": f"https://www.youtube.com/watch?v={item['id']}", "title": sn.get("title", ""),
        "channel_id": sn["channelId"], "channel": sn.get("channelTitle", ""), "published": published.date().isoformat(),
        "age_days": round(age, 1), "views": views, "likes": _int(st.get("likeCount")),
        "comments": _int(st.get("commentCount")), "seconds": seconds, "views_per_day": round(views / age, 1),
        "tags": sn.get("tags", []), "audio_language": sn.get("defaultAudioLanguage") or sn.get("defaultLanguage"),
    }


def parse_channel(item):
    st = item.get("statistics", {})
    hidden = st.get("hiddenSubscriberCount", False)
    return {
        "id": item["id"], "url": f"https://www.youtube.com/channel/{item['id']}",
        "name": item["snippet"].get("title", ""), "country": item["snippet"].get("country"),
        "subscribers": None if hidden else _int(st.get("subscriberCount")),
        "total_views": _int(st.get("viewCount")), "video_count": _int(st.get("videoCount")),
        "uploads": item.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads"),
    }


def tokens(text):
    """Сөздөр. Диакритика белгилери (мис. хинди матралары) сөздү үзбөйт."""
    clean = "".join(c if c in "'’" or unicodedata.category(c)[0] in "LMN" else " " for c in text.lower())
    return [w for w in (p.strip("'’") for p in clean.split()) if w]


SCRIPTS = {**dict.fromkeys("en es pt de fr it nl pl tr id vi sv ro".split(), "LATIN"),
           **dict.fromkeys("ru uk ky kk bg sr be".split(), "CYRILLIC"),
           "hi": "DEVANAGARI", "ar": "ARABIC", "ur": "ARABIC", "fa": "ARABIC"}


def language_ok(video, language):
    """Жүктөөчүнүн тил белгиси жана аталыштын алфавити суралган тилге каршы келбеши керек."""
    if not language:
        return True
    audio = (video["audio_language"] or "").lower()
    if audio and audio != "zxx" and not audio.startswith(language):
        return False
    script = SCRIPTS.get(language)
    letters = [c for c in video["title"] if unicodedata.category(c)[0] == "L"]
    if not script or not letters:
        return True
    hits = sum(unicodedata.name(c, "").startswith((script, "MATHEMATICAL")) for c in letters)
    return hits / len(letters) >= (.85 if script == "LATIN" else .6)


def phrases(video, sizes=(2, 3)):
    """Аталыш жана тегдердеги сөз айкаштары (четинде стоп-сөз жок)."""
    out = set()
    for text in [video["title"], *video["tags"]]:
        for piece in re.split(r"[|:;,.!?()\[\]{}#\"«»–—/\\]+", text):
            words = tokens(piece)
            for n in sizes:
                for i in range(len(words) - n + 1):
                    gram = words[i:i + n]
                    if gram[0] in STOPWORDS or gram[-1] in STOPWORDS or all(w.isdigit() for w in gram):
                        continue
                    out.add(" ".join(gram))
    return out


def med(values):
    values = [v for v in values if v is not None]
    return median(values) if values else 0


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def log_score(value, full):
    """1..10, логарифм шкала: 1 → 1 балл, `full` → 10 балл."""
    return round(1 + 9 * clamp(math.log10(max(value, 1)) / math.log10(full)), 1)


def subs_of(video, channels):
    return channels.get(video["channel_id"], {}).get("subscribers")


def is_big(video, channels):
    s = subs_of(video, channels)
    return s is not None and s >= BIG_SUBS


def is_small(video, channels):
    s = subs_of(video, channels)
    return s is not None and s < SMALL_SUBS


def scores(pool90, pool30, old, channels):
    """Беш балл (1..10). Ар биринде формула жана киргизилген сандар кайтарылат."""
    out = {}
    d = med([v["views_per_day"] for v in pool90])
    out["demand"] = (log_score(d, 100_000),
                     f"Релеванттуу издөөдөгү {len(pool90)} видеонун медиана көрүүсү/күн = {d:,.0f}. "
                     "Лог шкала: 1 → 1 балл, 100 000+ → 10.")
    total = len(pool90) or 1
    big = sum(is_big(v, channels) for v in pool90) / total
    top5 = sum(n for _, n in Counter(v["channel_id"] for v in pool90).most_common(5)) / total
    out["competition"] = (round(1 + 9 * clamp(1 - (.7 * big + .3 * top5)), 1),
                          f"Жогору балл = атаандаштык АЗ. 100k+ каналдардын үлүшү {big:.0%} (салмагы 0.7), "
                          f"эң көп чыккан 5 каналдын үлүшү {top5:.0%} (0.3). Балл = 1 + 9 × (1 − аралашма).")
    r = med([v["views_per_day"] for v in pool30])
    out["recent"] = (log_score(r, 100_000),
                     f"Акыркы 30 күндөгү {len(pool30)} релеванттуу видеонун медиана көрүүсү/күн = {r:,.0f}. "
                     "Лог шкала: 100 000+ → 10.")
    mid = med([v["views_per_day"] for v in pool90])
    breakout = [v for v in pool90 if is_small(v, channels) and v["views_per_day"] >= mid]
    share = len(breakout) / total
    out["opportunity"] = (round(1 + 9 * clamp(share / .3), 1),
                          f"50k'дан аз жазылуучусу бар каналдын видеосу жалпы медианадан өткөн учурлар: "
                          f"{len(breakout)}/{len(pool90)} = {share:.0%}. 30%+ → 10.")
    o = med([v["views_per_day"] for v in old])
    diversity = len({v["channel_id"] for v in pool90}) / total
    long_score = .6 * log_score(o, 10_000) + .4 * (1 + 9 * clamp(diversity))
    out["longterm"] = (round(long_score, 1),
                       f"(БААЛОО) 0.6 × эски видеолор (1 жылдан улуу, {len(old)} даана; орточо өмүрлүк "
                       f"көрүү/күн медианасы {o:,.0f}; 10 000+ → 10) + 0.4 × канал ар түрдүүлүгү {diversity:.0%}.")
    overall = round(sum(out[k][0] * w for k, w in WEIGHTS.items()), 1)
    return out, overall


def phrase_stats(videos, query, min_videos=3, min_channels=3):
    """Бир нече каналдын видеосунда кайталанган айкаштар."""
    query_words = set(tokens(query))
    by_phrase = defaultdict(list)
    for v in videos:
        for p in phrases(v):
            by_phrase[p].append(v)
    base = med([v["views_per_day"] for v in videos]) or 1
    rows = []
    for p, vs in by_phrase.items():
        channels = {v["channel_id"] for v in vs}
        if len(vs) < min_videos or len(channels) < min_channels or set(p.split()) <= query_words:
            continue
        m = med([v["views_per_day"] for v in vs])
        recent = [v for v in vs if v["age_days"] <= 30]
        rows.append({"phrase": p, "videos": len(vs), "channels": len(channels), "median_vpd": m,
                     "lift": round(m / base, 2), "recent": len(recent),
                     "recent_channels": len({v["channel_id"] for v in recent})})
    rows.sort(key=lambda r: (-r["lift"] * math.log(r["videos"]), r["phrase"]))
    return rows


def dedupe_phrases(rows, limit):
    """Бири-биринин ичине кирген айкаштарды алып салат."""
    chosen = []
    for r in rows:
        words = set(r["phrase"].split())
        if any(len(words & set(c["phrase"].split())) / min(len(words), len(c["phrase"].split())) > .5
               for c in chosen):
            continue
        chosen.append(r)
        if len(chosen) == limit:
            break
    return chosen


def emerging(videos, rows):
    recent_total = sum(v["age_days"] <= 30 for v in videos) or 1
    older_total = sum(v["age_days"] > 30 for v in videos) or 1
    out = []
    for r in rows:
        if r["recent"] < 3 or r["recent_channels"] < 2:
            continue
        now_share = r["recent"] / recent_total
        before = (r["videos"] - r["recent"]) / older_total
        if now_share >= 1.5 * before:
            out.append({**r, "share_recent": now_share, "share_before": before})
    out.sort(key=lambda r: (-r["share_recent"], r["phrase"]))
    return dedupe_phrases(out, 10)


def topic_ideas(videos, channels, stats, limit=20):
    """Темалар: чыныгы ийгиликтүү видеого таянган багыттар (аталышты көчүрүү үчүн эмес)."""
    def strength(v):
        s = subs_of(v, channels)
        outlier = v["views"] / max(s, 1000) if s is not None else 1
        return v["views_per_day"] * (1 + min(outlier, 10))

    known = {r["phrase"] for r in stats}
    picked, per_channel = [], Counter()
    for v in sorted(videos, key=strength, reverse=True):
        words = {w for w in tokens(v["title"]) if w not in STOPWORDS}
        if not words or per_channel[v["channel_id"]] >= 2:
            continue
        if any(len(words & p["_words"]) / len(words | p["_words"]) > .4 for p in picked):
            continue
        s = subs_of(v, channels)
        picked.append({"_words": words, "video": v, "subscribers": s,
                       "ratio": round(v["views"] / s, 1) if s else None,
                       "angle": sorted(phrases(v) & known, key=len)[:3]})
        per_channel[v["channel_id"]] += 1
        if len(picked) == limit:
            break
    return [{k: x for k, x in p.items() if k != "_words"} for p in picked]


def candidate_keywords(videos, channels, query, limit):
    """Текшерилчү айкаштар: кеминде 2 канал колдонгон чыныгы аталыш/тег сөздөрү, көрүүсү жогорулары.

    Өтө жалпы (видеолордун 10%дан көбүндө), санды камтыган жана канал аттары чыгарылат.
    """
    names = [set(tokens(c["name"])) for c in channels.values()]
    rows = [r for r in phrase_stats(videos, query, min_videos=2, min_channels=2)
            if r["videos"] <= max(3, len(videos) * .1)
            and not any(ch.isdigit() for ch in r["phrase"])
            and not any(set(r["phrase"].split()) <= n for n in names)]
    rows.sort(key=lambda r: (-r["median_vpd"], r["phrase"]))
    return [r["phrase"] for r in dedupe_phrases(rows, limit)]


def keyword_check(yt, phrase, params, now, language=None):
    """Айкашты өзүнчө издеп, атаандаштыгын ӨЛЧӨЙТ (1 search + videos + channels)."""
    ids = yt.search_ids(phrase, order="relevance", **params)
    videos = [v for v in (parse_video(i, now) for i in yt.videos(ids)) if v and language_ok(v, language)]
    if not videos:
        return None
    channels = {c["id"]: c for c in map(parse_channel, yt.channels([v["channel_id"] for v in videos]))}
    words = set(tokens(phrase))
    match = sum(words <= set(tokens(v["title"])) for v in videos)
    big = sum(is_big(v, channels) for v in videos) / len(videos)
    vpd = med([v["views_per_day"] for v in videos])
    if len(videos) < 10:
        level = "маалымат аз"
    else:
        share = match / len(videos)
        level = "аз" if big < .2 and share < .3 else "орточо" if big < .4 and share < .6 else "жогору"
    return {"phrase": phrase, "opportunity": level == "аз" and vpd >= MIN_DEMAND_VPD, "results": len(videos), "title_matches": match, "big_share": big,
            "median_vpd": vpd, "level": level,
            "rank": math.log10(vpd + 1) * (1 - big) * (1 - match / len(videos) * .8)}


def pick_competitors(yt, pool, channels, now, language=None, check=12, limit=5):
    """Изилдөөгө татыктуу каналдар: жүктөөлөр тизмесинен акыркы 10 видеосу өлчөнөт."""
    hits = Counter(v["channel_id"] for v in pool)
    reach = defaultdict(float)
    for v in pool:
        reach[v["channel_id"]] += v["views_per_day"]
    candidates = [c for c in channels.values()
                  if c["id"] in hits and c["uploads"] and c["subscribers"] is not None
                  and 1_000 <= c["subscribers"] <= 1_000_000]
    candidates.sort(key=lambda c: (-reach[c["id"]] / math.sqrt(c["subscribers"]), c["id"]))
    out = []
    for c in candidates[:check]:
        try:
            ids = yt.playlist_video_ids(c["uploads"])
            recent = [v for v in (parse_video(i, now) for i in yt.videos(ids)) if v and language_ok(v, language)]
        except QuotaError:
            raise
        except ApiError:
            continue
        if len(recent) < 3:                  # 1–2 видео менен канал жөнүндө тыянак чыгарылбайт
            continue
        m = med([v["views_per_day"] for v in recent])
        out.append({**c, "recent_videos": len(recent), "recent_median_views": med([v["views"] for v in recent]),
                    "recent_median_vpd": m, "latest_upload": max(v["published"] for v in recent),
                    "hits_in_sample": hits[c["id"]], "value": m / math.sqrt(c["subscribers"])})
    active = (now - timedelta(days=45)).date().isoformat()
    out = [c for c in out if c["latest_upload"] >= active]
    out.sort(key=lambda c: -c["value"])
    return out[:limit]


def format_table(pool):
    buckets = [("≤3 мин (Shorts узундугу)", 0, SHORT_MAX), ("3–8 мин", SHORT_MAX, 480),
               ("8–20 мин", 480, 1200), ("20+ мин", 1200, 10 ** 9)]
    rows = []
    for name, lo, hi in buckets:
        vs = [v for v in pool if lo < v["seconds"] <= hi]
        rows.append({"format": name, "videos": len(vs), "median_vpd": med([v["views_per_day"] for v in vs])})
    return rows


def research(yt, query, language=None, region=None, video_format="any", verify=15, now=None):
    """Бир нишаны толук изилдөө."""
    now = now or datetime.now(timezone.utc)
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)   # кэш бир күн бою иштесин

    def stamp(days):
        return (day - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")

    base = {"relevanceLanguage": language, "regionCode": region}
    notes, ids = [], {}
    searches = [("rel30", "relevance", {"publishedAfter": stamp(30)}),
                ("rel90", "relevance", {"publishedAfter": stamp(90)}),
                ("top30", "viewCount", {"publishedAfter": stamp(30)}),
                ("top60", "viewCount", {"publishedAfter": stamp(60)}),
                ("top90", "viewCount", {"publishedAfter": stamp(90)}),
                ("old", "relevance", {"publishedBefore": stamp(365)})]
    for name, order, window in searches:
        try:
            ids[name] = yt.search_ids(query, order=order, **window, **base)
        except QuotaError as e:
            notes.append(f"Издөө «{name}» аткарылган жок: {e}")
            ids[name] = []
    all_ids = [i for group in ids.values() for i in group]
    if not all_ids:
        raise (QuotaError if notes else ApiError)(f"«{query}» боюнча маалымат алынган жок. " + " ".join(notes))

    def keep(v):
        if video_format == "long":
            return v["seconds"] > SHORT_MAX
        if video_format == "short":
            return v["seconds"] <= SHORT_MAX
        return True

    parsed = [v for v in (parse_video(i, now) for i in yt.videos(all_ids)) if v and keep(v)]
    videos = {v["id"]: v for v in parsed if language_ok(v, language)}
    if len(parsed) > len(videos):
        notes.append(f"Башка тилдеги {len(parsed) - len(videos)} видео чыгарылды (тил белгиси/алфавит боюнча).")
    channels = {c["id"]: c for c in map(parse_channel, yt.channels([v["channel_id"] for v in videos.values()]))}

    def group(*names, max_age=None):
        seen = dict.fromkeys(i for n in names for i in ids[n])
        return [videos[i] for i in seen if i in videos and (max_age is None or videos[i]["age_days"] <= max_age)]

    pool90 = group("rel30", "rel90", max_age=91)
    pool30 = group("rel30", "rel90", max_age=31)
    old = group("old")
    recent_all = group("rel30", "rel90", "top30", "top60", "top90", max_age=91)
    if len(pool90) < 25:
        notes.append(f"Тандоо кичине ({len(pool90)} релеванттуу видео) — баллдардын ишенимдүүлүгү ТӨМӨН.")

    score, overall = scores(pool90, pool30, old, channels)
    if len(pool90) < MIN_POOL:           # маалымат жок жерде балл коюлбайт
        score = {k: (None, f"Маалымат жетишсиз ({len(pool90)} релеванттуу видео, кеминде {MIN_POOL} керек).")
                 for k in WEIGHTS}
        overall = None
    stats = phrase_stats(recent_all, query)
    windows = []
    for days in (30, 60, 90):
        vs = [v for v in recent_all if v["age_days"] <= days + 1]
        windows.append({"days": days, "videos": len(vs), "median_views": med([v["views"] for v in vs]),
                        "median_vpd": med([v["views_per_day"] for v in vs]),
                        "median_likes": med([v["likes"] for v in vs]),
                        "median_comments": med([v["comments"] for v in vs]),
                        "top": sorted(vs, key=lambda v: -v["views"])[:10]})

    keywords = []
    competitors = []
    try:
        competitors = pick_competitors(yt, recent_all, channels, now, language)
        for phrase in candidate_keywords(recent_all, channels, query, verify):
            row = keyword_check(yt, phrase, {"publishedAfter": stamp(90), **base}, now, language)
            if row:
                keywords.append(row)
    except QuotaError as e:
        notes.append(f"Ачкыч сөз/атаандаш текшерүүсү толук эмес: {e}")
    keywords.sort(key=lambda k: (not k["opportunity"], ["аз", "орточо", "жогору", "маалымат аз"].index(k["level"]), -k["rank"]))

    return {
        "query": query, "language": language, "region": region, "video_format": video_format,
        "generated": now.strftime("%Y-%m-%d %H:%M UTC"), "scores": score, "overall": overall,
        "videos": sorted(videos.values(), key=lambda v: -v["views"]), "channels": channels,
        "pool_size": len(pool90), "windows": windows, "competitors": competitors,
        "repeated": dedupe_phrases(stats, 15), "emerging": emerging(recent_all, stats),
        "keywords": keywords[:10], "topics": topic_ideas(recent_all, channels, stats),
        "formats": format_table(pool90), "notes": notes,
    }
