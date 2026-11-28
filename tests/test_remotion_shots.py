"""remotion_shots: Cloudflare кадрлары → Remotion DepthShot (СЫНАК режими гана)."""
import os
import unittest
from unittest import mock

from pipeline import remotion_shots as rs
from pipeline import storage


class Store:
    def __init__(self, name):
        self.root_name = name


class TestRemotionShots(unittest.TestCase):
    def test_neighbour_paths_differ(self):
        prev = None
        for i in range(40):
            p = rs.pick_path(i, "Video_006", prev)
            self.assertIn(p, rs.PATHS)
            self.assertNotEqual(p, prev)
            prev = p

    def test_atmo(self):
        self.assertIn("rain", rs.pick_atmo("A wet street in the rain at night"))
        self.assertIn("fog", rs.pick_atmo("Morning fog over a lake"))
        a = rs.pick_atmo("A desk under a warm lamp")
        self.assertNotIn("beam", a)              # лампа — прожектор нуру эмес
        self.assertIn("flicker", a)
        self.assertEqual(rs.pick_atmo(""), ["dust", "haze"])
        self.assertLessEqual(len(rs.pick_atmo("rain fog spotlight candle night dust")), 3)

    def test_active_only_test_root(self):
        with mock.patch.dict(os.environ, {"YTA_REMOTION_SHOTS": "1", "YTA_REMOTION": "1"}):
            self.assertTrue(rs.active(Store("YouTube_Auto_TEST")))
            self.assertFalse(rs.active(Store("YouTube_Auto")))
        with mock.patch.dict(os.environ, {"YTA_REMOTION_SHOTS": "", "YTA_REMOTION": "1"}):
            self.assertFalse(rs.active(Store("YouTube_Auto_TEST")))

    def test_ai_assets_not_heavy(self):
        self.assertFalse(storage.heavy("ai_assets/shot_011_remotion.mp4"))
        self.assertTrue(storage.heavy("render/shot_011.mp4"))

    def test_no_targets(self):
        logs = []
        out = rs.prepare(None, [{"i": 1, "source": "pixabay"}], [(None, "x/shot_001.mp4", "video", 0, 3, "", 0)],
                         "/tmp", log=logs.append)
        self.assertEqual(out, {})
        self.assertTrue(logs)


if __name__ == "__main__":
    unittest.main()
