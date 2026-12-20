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


class HookBlockAndFixExtra(unittest.TestCase):
    def test_hook_block_replaces_only_for_survival(self):
        from pipeline import doc_script
        base = ("A\n\nHOOK — THE FIRST 3 SECONDS:\n- old rule\n\nRETENTION (every 20–40 seconds) x\n\n"
                "RESPONSE FORMAT:\nT")
        same = doc_script.apply_extra(base, load_config("tech_history").niche_data, "paradox")
        self.assertEqual(same, base)
        out = doc_script.apply_extra(base, load_config("survival_history").niche_data, "a stakes hook")
        self.assertNotIn("- old rule", out)
        self.assertIn("a stakes hook", out)
        self.assertNotIn("{hook}", out)
        self.assertIn("RETENTION (every", out)

    def test_real_prompt_contains_markers(self):
        from pipeline import doc_script
        self.assertIn("HOOK — THE FIRST 3 SECONDS:", doc_script.SCRIPT_PROMPT)
        self.assertIn("RETENTION (every", doc_script.SCRIPT_PROMPT)

    def test_improve_extra_reaches_fix_prompt_only_when_given(self):
        from pipeline import retention
        prompts = []

        class G:
            def json(self, *a, **k):
                return {"hook_score": 5, "hook_reason": "x", "hook_on_topic": True, "intro_drag": False,
                        "promise": "p", "promise_delivered": True, "delivered_quote": "", "false_promises": [],
                        "repetitions": [], "sag_points": [], "reengagement": [], "ending_score": 4,
                        "ending_lesson": "l", "retention_strategy": "s"}

            def text(self, prompt, **k):
                prompts.append(prompt)
                return "short"

        text = "word " * 400
        retention.improve(G(), text, "T", "stakes", lambda *_: None, lang="en", extra="CUSTOM {x} RULE")
        self.assertTrue(any("CUSTOM {x} RULE" in p for p in prompts))
        prompts.clear()
        retention.improve(G(), text, "T", "stakes", lambda *_: None, lang="en")
        self.assertFalse(any("NICHE RULES" in p for p in prompts))


class FactRounds(unittest.TestCase):
    def test_rounds_per_niche(self):
        from pipeline import doc_script
        self.assertEqual(load_config("survival_history").niche_data["fact_rounds"], 5)
        self.assertNotIn("fact_rounds", load_config("tech_history").niche_data)
        self.assertEqual(doc_script.FACT_ROUNDS, 3)
