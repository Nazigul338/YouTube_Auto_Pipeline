"""Кинематографиялык 30 сек тест — жардамчылар (Cloudflare/Remotion/Gemini чакырылбайт; FFmpeg чыныгы)."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pipeline import cf_budget as cb
from pipeline import cine_test as t
from pipeline import media


class TestCine(unittest.TestCase):
    def test_shot_frames_sum_exactly_900(self):
        for n in (3, 7, 8, 9, 10):
            f = t.shot_frames(n)
            self.assertEqual(sum(f) - (n - 1) * 15, 900, n)       # 897 кара кадр катасы кайталанбасын
            self.assertLessEqual(max(f) - min(f), 1)

    def test_story_shots_differ_and_avoid_hands(self):
        self.assertEqual(len(t.SHOTS), 9)
        self.assertEqual(len(t.TRANSITIONS), 8)
        for a, b in zip(t.SHOTS, t.SHOTS[1:]):
            self.assertFalse(a["camera"] == b["camera"] == "dolly-in")  # катар бирдей кыймыл жок
        people = [s for s in t.SHOTS if "woman" in s["prompt"] or "manager" in s["prompt"]]
        self.assertTrue(all("hands" in s["prompt"] or "behind" in s["prompt"] or "silhouette" in s["prompt"]
                            or "arms relaxed" in s["prompt"] for s in people))

    def test_acceptance_rules(self):
        q = {"ok": True}
        self.assertTrue(t.acceptable(q, {"available": False}))
        self.assertTrue(t.acceptable(q, {"available": True, "score": 4, "face_ok": True, "anatomy_ok": True}))
        self.assertFalse(t.acceptable(q, {"available": True, "score": 4, "anatomy_ok": False}))
        self.assertFalse(t.acceptable(q, {"available": True, "score": 4, "face_ok": False}))
        self.assertFalse(t.acceptable(q, {"available": True, "score": 2}))
        self.assertFalse(t.acceptable(q, {"available": True, "score": 5, "text_artifacts": True}))
        self.assertFalse(t.acceptable({"ok": False}, {"available": False}))

    def test_music_30s_and_loudness(self):
        with tempfile.TemporaryDirectory() as d:
            p = t.make_music(Path(d) / "m.wav")
            st = media.probe(p)["streams"][0]
            self.assertAlmostEqual(float(st["duration"]), 30.0, places=2)
            import re
            import subprocess
            out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "ebur128", "-f", "null", "-"],
                                 capture_output=True, text=True).stderr
            lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", out)[-1])
            self.assertLess(abs(lufs + 16), 1.5)

    def test_budget_blocks_before_any_request(self):
        with tempfile.TemporaryDirectory() as d:
            ledger = cb.LedgerStore(None, local=Path(d) / "l.json")
            b = cb.Budget({})
            b.record(True, 8500.0)                                # 18 сүрөткө орун жок
            ledger.save(b.to_json())
            fake = mock.Mock()
            fake.verify_token.return_value = {"ok": True, "status": "active"}
            with mock.patch.object(t.CloudflareAI, "from_env", return_value=fake), \
                    mock.patch.object(t.ci, "generate") as gen:
                rep = t.run(Path(d) / "o", log=lambda *_: None, ledger=ledger)
            gen.assert_not_called()
            self.assertTrue(rep["errors"][0].startswith("⛔"))


if __name__ == "__main__":
    unittest.main()
