import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from poultry_ig_agent import video
from poultry_ig_agent.tools import reel_with_voice as r

HERE = os.path.dirname(os.path.dirname(__file__))
SRC = os.path.join(HERE, "reels_user", "tookkana_jyt")


class FakeTTS:
    voice, style, last_model = "Charon", "warm", "fake"

    def synth(self, text, out_path):  # жасалма диктор: 3 секунд тон
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=220:d=3", "-ar", "24000",
                        "-ac", "1", out_path], check=True)


class ReelWithVoiceTest(unittest.TestCase):
    def test_durations_sum_and_proportion(self):
        d = r.scene_durations(["aaaa", "bb", "cccccc"], 12.0)
        self.assertAlmostEqual(sum(d), 12.0 + r.LEAD + r.TAIL, 6)
        self.assertGreater(d[2], d[1])

    def test_all_configs_valid(self):
        root = os.path.join(HERE, "reels_user")
        dirs = [d for d in os.listdir(root) if os.path.exists(os.path.join(root, d, "reel.json"))]
        self.assertTrue(dirs)
        for d in dirs:
            with open(os.path.join(root, d, "reel.json"), encoding="utf-8") as fh:
                cfg = json.load(fh)
            self.assertTrue(os.path.exists(os.path.join(root, d, cfg["collage"])), d)
            for s in cfg["scenes"]:
                self.assertIn(str(s["photo"]), cfg["crops"], d)
                self.assertTrue(s["line"].strip() and s["title"].strip(), d)
                self.assertGreaterEqual(s.get("z0", 1.0), 1.0)
                self.assertLessEqual(max(s.get("z0", 1.0), s.get("z1", 1.18)), 2.0)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg жок")
    def test_end_to_end_fake_tts(self):
        with tempfile.TemporaryDirectory() as td:
            shutil.copy(os.path.join(SRC, "collage.jpg"), td)
            cfg = json.load(open(os.path.join(SRC, "reel.json"), encoding="utf-8"))
            cfg["scenes"] = cfg["scenes"][:2]
            json.dump(cfg, open(os.path.join(td, "reel.json"), "w", encoding="utf-8"), ensure_ascii=False)
            out = os.path.join(td, "out")
            with mock.patch.object(video, "tts_from_settings", return_value=FakeTTS()), \
                    mock.patch("sys.argv", ["x", "--dir", td, "--outdir", out]):
                r.main()
            mp4 = os.path.join(out, cfg["name"] + ".mp4")
            self.assertTrue(os.path.exists(mp4))
            self.assertAlmostEqual(video.duration(mp4), 3 + r.LEAD + r.TAIL, delta=0.3)
            probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
                                    "-of", "csv=p=0", mp4], capture_output=True, text=True).stdout
            self.assertIn("1080,1920", probe)
            self.assertIn("audio", probe)


if __name__ == "__main__":
    unittest.main()
