"""Ачкыч изоляциясы (2026-11-29): ар workflow/этап өз секретин гана алат; production жалгыз бекитилген жерлерде."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WF = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / ".github" / "workflows").glob("*.yml")}
PAIR = re.compile(r"^\s*([A-Z0-9_]+):\s*\$\{\{\s*secrets\.([A-Z0-9_]+)\s*\}\}", re.M)
TEST_WF = {"gemini_key_check.yml", "gemini_keys_integration_test.yml", "full_integration_60s.yml",
           "video006_cf_remotion.yml"}
POULTRY_TTS = {"poultry_build_video.yml", "poultry_ig.yml", "poultry_ig_video.yml", "poultry_own_script.yml",
               "poultry_voice_qa.yml", "poultry_gemini_voice_probe.yml"}


def pairs(name):
    return [(a, b) for a, b in PAIR.findall(WF[name])]


class TestWorkflowSecrets(unittest.TestCase):
    def test_env_name_equals_secret_name_for_gemini_keys(self):
        for n in WF:
            for env, sec in pairs(n):
                if "GEMINI" in sec or "TTS_API" in sec or "FRAME_API" in sec or "SCRIPT_API" in sec or sec == "GOOGLE_API_KEY":
                    if n in TEST_WF and env.startswith("K_"):
                        continue
                    if (n, env, sec) == ("stickman_video.yml", "TTS_API_KEY", "MOTIVATION_TTS_API_KEY"):
                        continue   # колдонуучу бекиткен (2026-12-24): stickman/run.py TTS_API_KEY окуйт
                    self.assertEqual(env, sec, f"{n}: {env} ← {sec}")

    def test_make_video_wiring(self):
        names = {a for a, _ in pairs("make_video.yml")}
        self.assertTrue({"GOOGLE_API_KEY", "MOTIVATION_FRAME_API_KEY", "MOTIVATION_TTS_API_KEY"} <= names)
        self.assertFalse({n for n in names if n.startswith("POULTRY_")})

    def test_motivation_keys_only_where_approved(self):
        for n in WF:
            if n in TEST_WF or n == "make_video.yml":
                continue
            used = {s for _, s in pairs(n)}
            if n in ("stickman_tts.yml", "stickman_video.yml"):   # колдонуучу бекиткен (2026-12-20, 2026-12-24): Stickman үндөрү ТТС ачкычын гана алат
                self.assertEqual(used & {"MOTIVATION_FRAME_API_KEY", "MOTIVATION_SCRIPT_API"}, set(), n)
                continue
            self.assertFalse(used & {"MOTIVATION_FRAME_API_KEY", "MOTIVATION_TTS_API_KEY", "MOTIVATION_SCRIPT_API"}, n)

    def test_poultry_tts_key_only_in_approved_poultry_workflows(self):
        for n in WF:
            has = "POULTRY_TTS_API_KEY" in {s for _, s in pairs(n)}
            if n in POULTRY_TTS:
                self.assertTrue(has, n)
                self.assertIn("POULTRY_GEMINI_API_KEY", {s for _, s in pairs(n)}, n)
            elif n not in TEST_WF:
                self.assertFalse(has, n)

    def test_poultry_workflows_never_get_motivation_or_main_key(self):
        for n in WF:
            if n.startswith("poultry_"):
                used = {s for _, s in pairs(n)}
                self.assertFalse(used & {"GOOGLE_API_KEY", "MOTIVATION_FRAME_API_KEY", "MOTIVATION_TTS_API_KEY",
                                         "MOTIVATION_SCRIPT_API"}, n)

    def test_code_reads_only_own_project_keys(self):
        def files(pattern):
            return sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob("*.py")
                          if "node_modules" not in p.parts and "tests" not in p.parts and re.search(pattern, p.read_text(encoding="utf-8")))
        self.assertEqual([f for f in files(r"MOTIVATION_(FRAME|TTS)_API_KEY|MOTIVATION_SCRIPT_API") if "key_integration_test" not in f and "full_integration_test" not in f],
                         ["pipeline/gemini.py"])
        poultry = [f for f in files(r"POULTRY_(GEMINI|TTS)_API_KEY") if "key_integration_test" not in f and "tts_probe" not in f]
        self.assertTrue(all(f.startswith("poultry_ig_agent/") for f in poultry), poultry)
        self.assertEqual(files(r"GOOGLE_API_KEY.*\n.*poultry|poultry_ig_agent.*GOOGLE_API_KEY"), [])

    def test_models_unchanged(self):
        from pipeline.config import Config
        self.assertEqual(Config.__dataclass_fields__["text_models"].default,
                         ("gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite"))
        self.assertEqual(Config.__dataclass_fields__["tts_models"].default[0], "gemini-3.8-flash-tts")


if __name__ == "__main__":
    unittest.main()
