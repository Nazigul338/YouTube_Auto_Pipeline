import io
import json
import unittest
import urllib.error
from pathlib import Path

from pipeline import elevenlabs_tts as el

ROOT = Path(__file__).resolve().parent.parent


class Resp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


class T(unittest.TestCase):
    def test_provider_default_gemini(self):
        self.assertEqual(el.provider({}), "gemini")
        self.assertEqual(el.provider({"tts_provider": "ElevenLabs"}), "elevenlabs")

    def test_settings_need_voice(self):
        with self.assertRaises(el.ElevenLabsError):
            el.settings({"tts_provider": "elevenlabs"})
        self.assertEqual(el.settings({"elevenlabs_voice_id": "v"}), ("v", "eleven_multilingual_v2"))

    def test_no_key(self):
        import os
        os.environ.pop(el.KEY_ENV, None)
        with self.assertRaises(el.ElevenLabsError) as c:
            el.synth("hi", "v", "m")
        self.assertIn(el.KEY_ENV, str(c.exception))

    def test_synth_request(self):
        seen = {}
        def op(req, timeout=0):
            seen["url"], seen["h"], seen["b"] = req.full_url, dict(req.header_items()), json.loads(req.data)
            return Resp(b"\0" * 48000)
        pcm, rate = el.synth("Hello", "VID", "mod", previous_text="p", key="k", opener=op)
        self.assertEqual((len(pcm), rate), (48000, 24000))
        self.assertIn("/VID?output_format=pcm_24000", seen["url"])
        self.assertEqual(seen["h"]["Xi-api-key"], "k")
        self.assertEqual(seen["b"]["model_id"], "mod")
        self.assertEqual(seen["b"]["previous_text"], "p")

    def test_auth_error_not_retried(self):
        n = []
        def op(req, timeout=0):
            n.append(1)
            raise urllib.error.HTTPError("u", 401, "x", {}, io.BytesIO(b"bad key"))
        with self.assertRaises(el.ElevenLabsError) as c:
            el.synth("Hello", "V", "m", key="k", opener=op)
        self.assertEqual(len(n), 1)
        self.assertIn("401", str(c.exception))

    def test_niche_and_workflow(self):
        import yaml
        d = yaml.safe_load((ROOT / "pipeline/niches/survival_history.yaml").read_text(encoding="utf-8"))
        self.assertEqual(d["tts_provider"], "gemini")   # ElevenLabs — запас
        self.assertTrue(d["elevenlabs_voice_id"])
        wf = (ROOT / ".github/workflows/make_video_sh.yml").read_text(encoding="utf-8")
        self.assertIn("SH_ELEVENLABS_API_KEY: ${{ secrets.SH_ELEVENLABS_API_KEY }}", wf)

    def test_key_not_in_other_workflows(self):
        for p in (ROOT / ".github/workflows").glob("*.yml"):
            if p.name != "make_video_sh.yml":
                self.assertNotIn("SH_ELEVENLABS_API_KEY", p.read_text(encoding="utf-8"), p.name)


class SHKey(unittest.TestCase):
    def test_sh_tts_key_wired(self):
        wf = (ROOT / ".github/workflows/make_video_sh.yml").read_text(encoding="utf-8")
        self.assertIn("SH_TTS_API_KEY: ${{ secrets.SH_TTS_API_KEY }}", wf)
        self.assertIn('get_secret("SH_TTS_API_KEY")', (ROOT / "pipeline/gemini.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
