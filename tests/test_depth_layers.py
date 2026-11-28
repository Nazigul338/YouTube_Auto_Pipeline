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
            self.assertIn("layered", info)
            bg = cv2.imread(str(Path(d) / "l" / info["files"]["bg"]))
            self.assertEqual(bg.shape, (1080, 1920, 3))

    def test_object_split_keeps_whole_subject(self):
        # run #46169045671: пайыз боюнча бөлүү бетти жыртты; объект бүт бойдон бир катмарда болушу керек
        import numpy as np

        from pipeline import depth_layers as dl

        h, w = 540, 960
        depth = np.full((h, w), 0.1, np.float32)
        depth[:, :300] = 0.35                                     # сол тарапта «ортоңку» фон (сахна 6)
        yy, xx = np.mgrid[0:h, 0:w]
        person = ((xx - 480) / 160) ** 2 + ((yy - 300) / 260) ** 2 < 1
        person |= (yy > 380) & (abs(xx - 480) < 260)              # ийиндер кадрдын ылдыйына тийет
        depth[person] = 0.75 + 0.2 * (yy[person] / h)             # бет ичинде жай өзгөрүү (мурун/кулак)
        depth[0:20, 440:520] = 0.8                                # баш кадрдын жогорусуна тийет
        rgb = np.zeros((h, w, 3), np.uint8)
        p = dl.split_objects(rgb, depth)
        near = p["near"][..., 3] > 128
        self.assertTrue(p["layered"])
        self.assertGreater((near & person).sum() / person.sum(), 0.95)   # адамдын ≥95% бир катмарда
        self.assertLess((near & ~person).sum() / (~person).sum(), 0.03)  # фон кирген жок
        self.assertEqual(int(p["mid"][..., 3].max()), 0)

    def test_plan_has_unique_camera_per_neighbour(self):
        from pipeline.depth_cine_test import PLAN

        self.assertEqual(len(PLAN), 9)
        self.assertTrue(all(a["path"] != b["path"] for a, b in zip(PLAN, PLAN[1:])))
        self.assertTrue(all(p["atmo"] for p in PLAN))


if __name__ == "__main__":
    unittest.main()
