"""30 сек Cloudflare + Remotion тестинин жардамчылары (чыныгы FFmpeg; Cloudflare/Remotion чакырылбайт)."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pipeline import cf_budget as cb
from pipeline import cf_remotion_test as t
from pipeline import media


def img(d: Path, name: str, src: str, vf: str = "null") -> Path:
    p = d / name
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", src, "-vf", vf, "-frames:v", "1", str(p)],
                   check=True)
    return p


class TestHelpers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_audio_exactly_30s(self):
        p = t.make_audio(self.d / "a.wav")
        st = media.probe(p)["streams"][0]
        self.assertAlmostEqual(float(st["duration"]), 30.0, places=2)
        self.assertEqual(int(st["sample_rate"]), 48000)

    def test_quality_flags(self):
        good = img(self.d, "g.png", "testsrc2=s=1920x1080")
        self.assertTrue(t.quality(good)["ok"])
        dark = img(self.d, "k.png", "color=c=0x080808:s=1920x1080")
        self.assertIn("өтө караңгы", t.quality(dark)["problems"])
        bars = img(self.d, "b.png", "testsrc2=s=1920x1080",
                   "drawbox=y=0:h=160:w=1920:c=black:t=fill,drawbox=y=920:h=160:w=1920:c=black:t=fill")
        self.assertIn("кара тилке калды", t.quality(bars)["problems"])
        one_edge = img(self.d, "o.png", "testsrc2=s=1920x1080", "drawbox=y=880:h=200:w=1920:c=black:t=fill")
        self.assertNotIn("кара тилке калды", t.quality(one_edge)["problems"])   # караңгы үстөл — мазмун

    def test_daily_limit_blocks_batch_before_any_request(self):
        ledger = cb.LedgerStore(None, local=self.d / "l.json")
        b = cb.Budget({})
        b.record(True, 8900.0)                                   # чекке чейин 1 сүрөт гана
        ledger.save(b.to_json())
        fake = mock.Mock()
        fake.verify_token.return_value = {"ok": True}
        with mock.patch.object(t.CloudflareAI, "from_env", return_value=fake), \
                mock.patch.object(t.ci, "generate") as gen:
            rep = t.run(self.d / "out", log=lambda *_: None, ledger=ledger, count=4)
        gen.assert_not_called()
        self.assertFalse(rep["ok"])
        self.assertTrue(rep["errors"][0].startswith("⛔"))


if __name__ == "__main__":
    unittest.main()
