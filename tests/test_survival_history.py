"""Survival History (EN) ниши: конфиг жүктөлөт, doc/en режими, workflow ниши туура (тармаксыз)."""

import unittest
from pathlib import Path

from pipeline import lang
from pipeline.config import load_config

ROOT = Path(__file__).resolve().parent.parent


class SurvivalHistoryNiche(unittest.TestCase):
    def test_config(self):
        cfg = load_config("survival_history")
        self.assertTrue(lang.is_en(cfg))
        self.assertTrue(lang.is_doc(cfg))
        nd = cfg.niche_data
        self.assertTrue(nd["script_rules"] and nd["narrative_styles"])
        self.assertGreaterEqual(cfg.words_min, 1100)

    def test_no_copied_reference_branding(self):
        text = (ROOT / "pipeline/niches/survival_history.yaml").read_text(encoding="utf-8").lower()
        for banned in ("bucket hat", "stick figure", "stickman", "shelter log's"):
            self.assertNotIn(banned, text)

    def test_workflow_uses_own_niche_and_folder(self):
        wf = (ROOT / ".github/workflows/make_video_sh.yml").read_text(encoding="utf-8")
        self.assertIn("VIDEO_NICHE: survival_history", wf)
        self.assertIn("YouTube_Auto_SH", wf)
        self.assertNotIn("VIDEO_NICHE: tech_history", wf)

    def test_other_niches_unchanged(self):
        self.assertEqual(load_config("tech_history").niche_data["structure"], "doc")
        self.assertFalse(lang.is_en(load_config("motivation")))


if __name__ == "__main__":
    unittest.main()


class PromptExtra(unittest.TestCase):
    def test_extra_only_for_niche_with_it(self):
        from pipeline import doc_script
        base = "RULES\n\nRESPONSE FORMAT:\nTITLE:"
        self.assertEqual(doc_script.apply_extra(base, load_config("tech_history").niche_data), base)
        out = doc_script.apply_extra(base, load_config("survival_history").niche_data)
        self.assertIn("STORY BEAT", out)
        self.assertEqual(out.count("RESPONSE FORMAT:"), 1)
