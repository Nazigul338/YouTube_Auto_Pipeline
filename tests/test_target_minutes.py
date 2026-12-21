import os
import unittest
from pathlib import Path

from pipeline.config import load_config

ROOT = Path(__file__).resolve().parent.parent


class T(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("YTA_TARGET_MINUTES", None)

    def test_default_unchanged(self):
        c = load_config("survival_history")
        self.assertEqual((c.words_min, c.words_max, c.min_duration_sec), (1260, 1340, 490))

    def test_two_minutes(self):
        os.environ["YTA_TARGET_MINUTES"] = "2"
        c = load_config("survival_history")
        self.assertTrue(250 <= c.words_min < c.words_max <= 340, (c.words_min, c.words_max))
        self.assertEqual(c.min_duration_sec, 110)

    def test_bad_values(self):
        for v in ("abc", "0", "40"):
            os.environ["YTA_TARGET_MINUTES"] = v
            with self.assertRaises(ValueError):
                load_config("survival_history")

    def test_workflow_input(self):
        wf = (ROOT / ".github/workflows/make_video_sh.yml").read_text(encoding="utf-8")
        self.assertIn("YTA_TARGET_MINUTES: ${{ inputs.target_minutes }}", wf)


if __name__ == "__main__":
    unittest.main()
