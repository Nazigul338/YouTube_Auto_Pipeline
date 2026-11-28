"""429 жообунун толук, коопсуз мазмуну (TTS квота диагностикасы, 2026-11-28)."""

import unittest

from pipeline.gemini import Gemini, error_details

KEY = "AIzaSyTEST_SECRET_KEY_1234567890"


class FakeAPIError(Exception):
    def __init__(self, details):
        self.code, self.details = 429, details
        self.status = details["error"]["status"]
        self.message = details["error"]["message"]
        super().__init__(f"429 RESOURCE_EXHAUSTED. {details}")


DETAILS = {"error": {
    "code": 429, "status": "RESOURCE_EXHAUSTED",
    "message": "You exceeded your current quota. Quota exceeded for metric: "
               "generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 10, "
               "model: gemini-3.8-flash-tts consumer projects/123456789012 key=" + KEY,
    "details": [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{
            "quotaMetric": "generativelanguage.googleapis.com/generate_content_free_tier_requests",
            "quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier",
            "quotaDimensions": {"location": "global", "model": "gemini-3.8-flash-tts"},
            "quotaValue": "10"}]},
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "41s"}]}}


class TestErrorDetails(unittest.TestCase):
    def test_full_details_without_secrets(self):
        d = error_details(FakeAPIError(DETAILS), (KEY,))
        self.assertEqual(d["http"], 429)
        self.assertEqual(d["status"], "RESOURCE_EXHAUSTED")
        v = d["violations"][0]
        self.assertEqual(v["quotaId"], "GenerateRequestsPerDayPerProjectPerModel-FreeTier")
        self.assertEqual(v["quotaValue"], "10")
        self.assertEqual(v["quotaDimensions"]["model"], "gemini-3.8-flash-tts")
        self.assertEqual(d["retry_delay"], "41s")
        self.assertEqual(d["project"], "…9012")                 # акыркы 4 цифра гана
        blob = str(d)
        self.assertNotIn(KEY, blob)
        self.assertNotIn("123456789012", blob)

    def test_logged_by_call_and_quota_raised(self):
        from types import SimpleNamespace

        logs = []
        g = Gemini(KEY, text_models=["t"], tts_models=["gemini-3.8-flash-tts"], log=logs.append,
                   sleep=lambda s: None, client=SimpleNamespace())

        def fn(model):
            raise FakeAPIError(DETAILS)
        from pipeline.errors import QuotaExhausted
        with self.assertRaises(QuotaExhausted):
            g._call(["gemini-3.8-flash-tts"], fn, "tts")
        self.assertEqual(g.errors_log[0]["violations"][0]["quotaValue"], "10")
        self.assertTrue(any("🔎 429" in x and "лимит 10" in x for x in logs))
        self.assertFalse(any(KEY in x for x in logs))


if __name__ == "__main__":
    unittest.main()
