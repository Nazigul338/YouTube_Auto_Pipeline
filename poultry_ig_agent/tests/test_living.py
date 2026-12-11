import os
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from poultry_ig_agent import living, video

HAVE = subprocess.run(["which", "ffmpeg"], capture_output=True).returncode == 0


class Pure(unittest.TestCase):
    def test_load_layers_shapes_and_fallback_depth(self):
        d = tempfile.mkdtemp(); p = os.path.join(d, "a.png")
        Image.new("RGB", (230, 340), (120, 90, 60)).save(p)
        rgb, depth = living.load_layers(p)
        self.assertEqual(rgb.shape[1], living.W)
        self.assertGreaterEqual(rgb.shape[0], living.PH + 100)
        self.assertEqual(depth.shape, rgb.shape[:2])
        self.assertTrue(0 <= depth.min() and depth.max() <= 1)

    def test_load_layers_uses_depth_file(self):
        d = tempfile.mkdtemp(); p = os.path.join(d, "a.png")
        Image.new("RGB", (230, 340), (120, 90, 60)).save(p)
        Image.new("L", (230, 340), 255).save(os.path.join(d, "a_depth.png"))
        _, depth = living.load_layers(p)
        self.assertGreater(float(depth.mean()), 0.95)

    def test_render_photo_moves_with_time_and_depth(self):
        d = tempfile.mkdtemp(); p = os.path.join(d, "a.png")
        im = np.zeros((340, 230, 3), np.uint8); im[:, 100:130] = 255
        Image.fromarray(im).save(p)
        ys, xs = np.mgrid[0:340, 0:230]
        Image.fromarray((xs / 229 * 255).astype("uint8")).save(os.path.join(d, "a_depth.png"))
        rgb, depth = living.load_layers(p)
        a = living.render_photo(rgb, depth, 0.0, 4.0, 0)
        b = living.render_photo(rgb, depth, 2.0, 4.0, 0)
        self.assertEqual(a.shape, (living.PH, living.W, 3))
        self.assertGreater(float(np.abs(a - b).mean()), 0.5)          # кадр кыймылдайт
        self.assertTrue(0 <= a.min() and a.max() <= 255)

    def test_ease_back_overshoots_then_settles(self):
        self.assertGreater(max(living.ease_back(x / 20) for x in range(21)), 1.0)
        self.assertAlmostEqual(living.ease_back(1.0), 1.0)


@unittest.skipUnless(HAVE, "ffmpeg жок")
class Render(unittest.TestCase):
    def test_renders_with_audio(self):
        d = tempfile.mkdtemp()
        Image.new("RGB", (230, 340), (200, 150, 90)).save(os.path.join(d, "a.png"))
        wav = os.path.join(d, "v.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=1.2", "-ar", "24000", "-ac", "1", wav], check=True)
        shots = [{"file": os.path.join(d, "a.png"), "duration": 1.2, "onscreen": "Сынак", "num": 1, "advice": "Бир эки үч төрт."}]
        out = living.render(shots, [(0.0, 1.2, "Бир эки үч төрт.")], wav, None, os.path.join(d, "o.mp4"), d)
        info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "csv=p=0", out],
                              capture_output=True, text=True).stdout
        self.assertIn("video,1080,1920", info); self.assertIn("audio", info)
        self.assertAlmostEqual(video.duration(out), 1.2, delta=0.2)


if __name__ == "__main__":
    unittest.main()


class RemotionProps(unittest.TestCase):
    def test_advice_times_takes_last_words_of_spoken_cues(self):
        from poultry_ig_agent import remotion_reel as rr
        cues = [(0.0, 2.0, "Үчүнчү — жарык өтө күчтүү."), (2.1, 4.0, "Жарыкты азайтыңыз, уя жарым көлөкөдө турсун.")]
        wt = rr.advice_times(0.0, 4.0, "Жарыкты азайтыңыз, уя жарым көлөкөдө турсун.".split(), cues)
        self.assertEqual(len(wt), 6)
        self.assertGreaterEqual(wt[0][0], 2.1 - 1e-6)                   # кеңеш ушул абзацтын 2-сүйлөмүнөн башталат
        self.assertTrue(all(wt[i][1] <= wt[i + 1][0] + 1e-6 for i in range(5)))
        self.assertAlmostEqual(wt[-1][1], 4.0, delta=0.01)
