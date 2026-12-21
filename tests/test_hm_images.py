import io, json, os, tempfile, unittest
from PIL import Image
from pipeline import hm_images as hi


def _img(w=1024, h=1024):
    im = Image.new("RGB", (w, h), (200, 190, 160)); b = io.BytesIO(); im.save(b, "JPEG"); return b.getvalue()


class HmImages(unittest.TestCase):
    def test_sizes_and_png(self):
        for asp, size in hi.SIZES.items():
            with tempfile.TemporaryDirectory() as d:
                r = hi.process_image(_img(), asp, os.path.join(d, "a.png"))
                im = Image.open(r["path"]); self.assertEqual(im.format, "PNG"); self.assertEqual(im.size, size)

    def test_trim_removes_margin(self):
        im = Image.new("RGB", (1000, 1000), (255, 0, 0)); im.paste((0, 0, 255), (70, 70, 930, 930))
        b = io.BytesIO(); im.save(b, "PNG")
        with tempfile.TemporaryDirectory() as d:
            hi.process_image(b.getvalue(), "16:9", os.path.join(d, "a.png"))
            px = Image.open(os.path.join(d, "a.png")).getpixel((0, 0))
            self.assertEqual(px[0] < 40 and px[2] > 200, True)      # red border gone

    def test_prompt(self):
        p = hi.build_prompt("Fleet at Cartagena.", "9:16")
        self.assertIn("no text", p); self.assertIn("vertical", p); self.assertLessEqual(len(p), 2048)
        with self.assertRaises(ValueError): hi.build_prompt("x", "4:3")
        with self.assertRaises(ValueError): hi.build_prompt("  ", "9:16")

    def test_plan(self):
        beats = [{"start": i * 4.0, "end": i * 4.0 + 4.0, "note": f"Scene {i}", "bigText": [{"text": "1741"}] if i % 2 else None} for i in range(12)]
        pl = hi.plan_from_story({"durationSec": 48.0, "beats": beats}, max_images=4)
        self.assertLessEqual(pl["count"], 4)
        ts = [x["t0"] for x in pl["images"]]
        self.assertTrue(all(t >= 4.0 for t in ts)); self.assertTrue(all(b - a >= 6.0 for a, b in zip(ts, ts[1:])))
        self.assertTrue(all(x["t1"] <= 48.0 - 2.0 + 0.01 or x["t1"] - x["t0"] <= 4.0 for x in pl["images"]))


if __name__ == "__main__":
    unittest.main()
