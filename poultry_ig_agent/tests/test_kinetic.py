import os
import subprocess
import tempfile
import unittest

from PIL import Image

from poultry_ig_agent import kinetic, video

HAVE = subprocess.run(["which", "ffmpeg"], capture_output=True).returncode == 0


class Pure(unittest.TestCase):
    def test_word_times_cover_cue(self):
        wt = kinetic.word_times([(2.0, 5.0, "Бир эки үчүнчү төртүнчү")])
        a, b, ws = wt[0]
        self.assertEqual([w[0] for w in ws], ["Бир", "эки", "үчүнчү", "төртүнчү"])
        self.assertAlmostEqual(ws[0][1], 2.0); self.assertAlmostEqual(ws[-1][2], 5.0)
        self.assertTrue(all(ws[i][2] <= ws[i + 1][1] + 1e-9 for i in range(len(ws) - 1)))
        self.assertGreater(ws[3][2] - ws[3][1], ws[0][2] - ws[0][1])      # узун сөзгө көбүрөөк убакыт

    def test_dash_sticks_to_previous_word(self):
        ws = kinetic.word_times([(0.0, 2.0, "Бешинчи — тооктун жашы")])[0][2]
        self.assertEqual([w[0] for w in ws], ["Бешинчи —", "тооктун", "жашы"])

    def test_rechunk_limits_words_and_keeps_span(self):
        ch = kinetic.rechunk([(1.0, 5.0, "Тоют дан азыктарынан, жашыл тоюттан, минералдардан жана витаминдерден турушу керек")])
        self.assertTrue(all(len(c[2].split()) <= 4 for c in ch))
        self.assertAlmostEqual(ch[0][0], 1.0); self.assertAlmostEqual(ch[-1][1], 5.0)
        self.assertTrue(all(abs(ch[i][1] - ch[i + 1][0]) < 1e-9 for i in range(len(ch) - 1)))

    def test_long_word_shrinks_font_not_clipped(self):
        d = kinetic.ImageDraw.Draw(Image.new("RGB", (4, 4)))
        f, size, lines = kinetic.fit_text(["Комментарийге", "жазыңыз!"], d)
        self.assertTrue(all(ln[-1][2] + ln[-1][3] <= kinetic.TEXT_W for ln in lines))
        self.assertGreaterEqual(size, 56)

    def test_fit_frame_clamps_portrait_and_height(self):
        im, w, h = kinetic.fit_frame(Image.new("RGB", (500, 900)))          # өтө тик → 4:5'ке кесилет
        self.assertLessEqual(h, 860); self.assertAlmostEqual(w / h, 0.8, delta=0.03)
        im, w, h = kinetic.fit_frame(Image.new("RGB", (1672, 941)))         # 16:9 → туурасы 960
        self.assertEqual(w, 960); self.assertAlmostEqual(w / h, 1672 / 941, delta=0.02)

    def test_fit_text_max_three_lines(self):
        d = kinetic.ImageDraw.Draw(Image.new("RGB", (4, 4)))
        words = "минералдардан жана витаминдерден турушу керек, бекемдик".split()
        f, size, lines = kinetic.fit_text(words, d)
        self.assertLessEqual(len(lines), 3)
        self.assertTrue(all(ln[-1][2] + ln[-1][3] <= kinetic.TEXT_W + 1 for ln in lines))


@unittest.skipUnless(HAVE, "ffmpeg жок")
class Render(unittest.TestCase):
    def test_renders_video_with_audio(self):
        d = tempfile.mkdtemp()
        for n, c in (("a.png", (200, 80, 60)), ("b.png", (60, 120, 200))):
            Image.new("RGB", (1672, 941), c).save(os.path.join(d, n))
        wav = os.path.join(d, "v.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=2.0", "-ar", "24000", "-ac", "1", wav], check=True)
        shots = [{"file": os.path.join(d, "a.png"), "duration": 1.0, "onscreen": "1. Сынак", "seg": 0},
                 {"file": os.path.join(d, "b.png"), "duration": 1.0, "onscreen": "Экинчи", "seg": 1}]
        out = kinetic.render(shots, [(0.0, 1.0, "Биринчи сөз тобу"), (1.0, 2.0, "Экинчи топ")], wav, None, os.path.join(d, "o.mp4"), d)
        self.assertTrue(os.path.exists(out))
        info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "csv=p=0", out],
                              capture_output=True, text=True).stdout
        self.assertIn("video,1080,1920", info); self.assertIn("audio", info)
        self.assertAlmostEqual(video.duration(out), 2.0, delta=0.15)


if __name__ == "__main__":
    unittest.main()
