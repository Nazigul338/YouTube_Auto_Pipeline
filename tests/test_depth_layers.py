"""Тереңдик катмарлары (модельсиз: fallback; OpenCV болбосо өткөрүлөт)."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

HAVE = importlib.util.find_spec("cv2") is not None


@unittest.skipUnless(HAVE, "opencv жок (CI'де depth workflow'до гана орнотулат)")
class TestDepthLayers(unittest.TestCase):
    def test_split_three_plates_with_alpha(self):
        import cv2
        import numpy as np

        from pipeline import depth_layers as dl

        with tempfile.TemporaryDirectory() as d:
            img = np.zeros((1080, 1920, 3), np.uint8)
            img[:] = (40, 60, 90)
            cv2.circle(img, (960, 640), 220, (200, 180, 160), -1)        # «жакын объект»
            src = Path(d) / "a.jpg"
            cv2.imwrite(str(src), img)
            info = dl.make_layers(src, Path(d) / "l", "s1", dl.DepthModel(None))
            self.assertEqual(info["depth_model"], "fallback (эвристика)")
            near = cv2.imread(str(Path(d) / "l" / info["files"]["near"]), cv2.IMREAD_UNCHANGED)
            self.assertEqual(near.shape, (1080, 1920, 4))                 # RGBA
            self.assertGreater(near[..., 3].max(), 200)
            self.assertEqual(near[0, 0, 3], 0)                            # бурч — тунук
            self.assertTrue(0.1 < info["coverage"]["near"] < 0.3)
            bg = cv2.imread(str(Path(d) / "l" / info["files"]["bg"]))
            self.assertEqual(bg.shape, (1080, 1920, 3))

    def test_plan_has_unique_camera_per_neighbour(self):
        from pipeline.depth_cine_test import PLAN

        self.assertEqual(len(PLAN), 9)
        self.assertTrue(all(a["path"] != b["path"] for a, b in zip(PLAN, PLAN[1:])))
        self.assertTrue(all(p["atmo"] for p in PLAN))


if __name__ == "__main__":
    unittest.main()
