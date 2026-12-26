"""Ниша изилдөө: жалган API менен (тармаксыз)."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from niche_research import analyze, cli, report
from niche_research.api import ApiError, QuotaError, YouTube

KEY = "SECRET-KEY-123"
NOW = datetime.now(timezone.utc)
WORDS = ["roman empire", "lost city", "viking ships", "egypt pyramid", "maya calendar", "silk road"]


def video(n):
    age = 2 + (n * 7) % 85
    return {"id": f"v{n}",
            "snippet": {"title": f"{WORDS[n % 6].title()} secrets {n} | ancient history", "channelId": f"c{n % 9}",
                        "channelTitle": f"Channel {n % 9}", "tags": [WORDS[n % 6]],
                        "publishedAt": (NOW - timedelta(days=age)).strftime("%Y-%m-%dT%H:%M:%SZ")},
            "statistics": {"viewCount": str(1000 * (n + 1)), **({"likeCount": "10"} if n % 2 else {})},
            "contentDetails": {"duration": "PT9M5S" if n % 3 else "PT45S"}}


def channel(cid):
    n = int(cid[1:])
    stats = {"viewCount": "100000", "videoCount": "50", "subscriberCount": str(2000 * (n + 1) ** 3)}
    if n == 8:
        stats = {"viewCount": "5", "videoCount": "1", "hiddenSubscriberCount": True}
    return {"id": cid, "snippet": {"title": f"Channel {n}"}, "statistics": stats,
            "contentDetails": {"relatedPlaylists": {"uploads": "UU" + cid}}}


class Resp:
    def __init__(self, status, body):
        self.status_code, self.body = status, body

    def json(self):
        return self.body


def error(status, reason, message="boom"):
    return Resp(status, {"error": {"message": message, "errors": [{"reason": reason}]}})


class Fake:
    def __init__(self, search_limit=10 ** 6, queued=()):
        self.log, self.search_limit, self.searches, self.queued = [], search_limit, 0, list(queued)

    def get(self, url, params, timeout, headers):
        self.log.append((url, params, headers))
        if self.queued:
            return self.queued.pop(0)
        end = url.rsplit("/", 1)[1]
        if end == "search":
            self.searches += 1
            if self.searches > self.search_limit:
                return error(403, "quotaExceeded", f"quota for {KEY}")
            return Resp(200, {"items": [{"id": {"videoId": f"v{n}"}} for n in range(40)]})
        if end == "videos":
            return Resp(200, {"items": [video(int(i[1:])) for i in params["id"].split(",")]})
        if end == "channels":
            return Resp(200, {"items": [channel(i) for i in params["id"].split(",")]})
        return Resp(200, {"items": [{"contentDetails": {"videoId": f"v{n}"}} for n in range(8)]})


def client(fake, **kw):
    return YouTube(KEY, session=fake, sleep=lambda s: None, **kw)


class TestApi(unittest.TestCase):
    def test_key_only_in_header_and_redacted(self):
        fake = Fake(search_limit=0)
        with self.assertRaises(QuotaError) as ctx:
            client(fake).search_ids("x")
        url, params, headers = fake.log[0]
        self.assertEqual(headers["X-Goog-Api-Key"], KEY)
        self.assertNotIn(KEY, url + json.dumps(params) + str(ctx.exception))

    def test_cache_saves_quota_and_has_no_key(self):
        with tempfile.TemporaryDirectory() as d:
            fake = Fake()
            yt = client(fake, cache_dir=d)
            self.assertEqual(yt.search_ids("x"), yt.search_ids("x"))
            self.assertEqual((len(fake.log), yt.cache_hits), (1, 1))
            self.assertFalse(any(KEY in f.read_text() for f in Path(d).glob("*.json")))

    def test_retries_server_error(self):
        fake = Fake(queued=[error(503, "backendError")])
        self.assertTrue(client(fake).search_ids("x"))
        self.assertEqual(len(fake.log), 2)

    def test_bad_key_is_not_retried(self):
        fake = Fake(queued=[error(400, "keyInvalid")])
        with self.assertRaises(ApiError):
            client(fake).search_ids("x")
        self.assertEqual(len(fake.log), 1)

    def test_batches_of_50_and_missing_key(self):
        fake = Fake()
        client(fake).videos([f"v{n}" for n in range(120)])
        self.assertEqual(len(fake.log), 3)
        with self.assertRaises(ApiError):
            YouTube("")


class TestAnalyze(unittest.TestCase):
    def test_parsing(self):
        self.assertEqual(analyze.parse_duration("P1DT2H3M4S"), 93784)
        self.assertIsNone(analyze.parse_video(video(0), NOW)["likes"])          # жок сан 0 болуп ойлонулбайт
        self.assertIsNone(analyze.parse_channel(channel("c8"))["subscribers"])
        live = video(1)
        live["snippet"]["liveBroadcastContent"] = "live"
        self.assertIsNone(analyze.parse_video(live, NOW))

    def test_language_filter_and_marks(self):
        v = analyze.parse_video(video(1), NOW)
        self.assertTrue(analyze.language_ok(v, "en"))
        self.assertFalse(analyze.language_ok({**v, "audio_language": "hi"}, "en"))
        self.assertFalse(analyze.language_ok({**v, "title": "भारत कैसे बना"}, "en"))
        self.assertTrue(analyze.language_ok({**v, "title": "История Рима", "audio_language": "ru"}, "ru"))
        self.assertEqual(analyze.tokens("भारत कैसे"), ["भारत", "कैसे"])

    def test_full_research_and_report(self):
        yt = client(Fake())
        r = analyze.research(yt, "ancient history", "en", "US", now=NOW)
        self.assertLessEqual(yt.usage()["search_calls"], 6 + 15)        # 6 мезгил + 15ке чейин текшерүү
        self.assertTrue(all(1 <= s <= 10 for s, _ in r["scores"].values()))
        self.assertTrue(r["topics"] and r["competitors"] and r["repeated"])
        self.assertTrue(all(not k["opportunity"] or k["level"] == "аз" for k in r["keywords"]))
        self.assertLessEqual(len(r["topics"]), 20)
        self.assertLessEqual(len(r["competitors"]), 5)
        self.assertEqual([w["days"] for w in r["windows"]], [30, 60, 90])
        self.assertTrue(all(v["age_days"] <= 31 for v in r["windows"][0]["top"]))
        md = report.markdown([r], yt.usage())
        for text in ("Кыскача жыйынтык", "Тобокелдиктер", "Жыйынтык сунуш", "тарыхый өсүүнү КӨРСӨТПӨЙТ"):
            self.assertIn(text, md)

    def test_no_scores_without_data(self):
        r = analyze.research(client(Fake()), "ancient history", now=NOW + timedelta(days=200), verify=0)
        self.assertIsNone(r["overall"])
        self.assertIn("маалымат жетишсиз", report.markdown([r], client(Fake()).usage()))

    def test_long_format_filter(self):
        r = analyze.research(client(Fake()), "ancient history", video_format="long", verify=0, now=NOW)
        self.assertTrue(all(v["seconds"] > 180 for v in r["videos"]))

    def test_partial_report_when_search_quota_ends(self):
        r = analyze.research(client(Fake(search_limit=2)), "ancient history", now=NOW)
        self.assertTrue(r["notes"])
        self.assertEqual(r["keywords"], [])

    def test_html_and_csv_escape_hostile_titles(self):
        r = analyze.research(client(Fake()), "ancient history", now=NOW, verify=0)
        for v in r["videos"]:
            v["title"] = '=HYPERLINK("x") <script>alert(1)</script> [a](javascript:1) | b'
        with tempfile.TemporaryDirectory() as d:
            report.write([r], client(Fake()).usage(), d)
            self.assertNotIn("<script>", Path(d, "report.html").read_text(encoding="utf-8"))
            self.assertNotIn('href="javascript', Path(d, "report.html").read_text(encoding="utf-8"))
            self.assertIn("'=HYPERLINK", Path(d, "videos.csv").read_text(encoding="utf-8-sig"))


class TestCli(unittest.TestCase):
    def test_queries(self):
        self.assertEqual(cli.parse_queries("en: a b ; es: c\nd", "ru"), [("en", "a b"), ("es", "c"), ("ru", "d")])

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            code = cli.main(["en: ancient history ; es: historia", "--out", d], youtube=client(Fake()))
            self.assertEqual(code, 0)
            for name in ("report.md", "report.html", "data.json", "videos.csv", "channels.csv"):
                self.assertTrue(Path(d, name).exists(), name)
