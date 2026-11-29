import unittest

from pipeline import full_integration_test as f


class TestPlan(unittest.TestCase):
    def test_script_and_segments(self):
        self.assertEqual(len(f.SEGMENTS), 15)
        self.assertEqual(len(f.TRANSITIONS), 14)
        self.assertTrue(110 <= len(f.SCRIPT.split()) <= 135)
        cams = [s[1] for s in f.SEGMENTS]
        self.assertTrue(all(a != b for a, b in zip(cams, cams[1:])))

    def test_cuts_respect_limits_and_total(self):
        for cands in ([0] + [i * 3.4 + 0.7 for i in range(1, 15)],      # диктор эрте бүтөт
                      [0] + [i * 4.1 for i in range(1, 15)],            # акыркы сахна узун болуп калмак
                      [0] + [i * 3.0 for i in range(1, 15)]):
            cuts = f.plan_cuts(cands)
            d = [b - a for a, b in zip(cuts, cuts[1:] + [60.0])]
            self.assertEqual(len(d), 15)
            self.assertAlmostEqual(sum(d), 60.0, places=6)
            self.assertTrue(all(3.0 - 1e-6 <= x <= 5.0 + 1e-6 for x in d), d)

    def test_frames_sum_exact(self):
        cuts = f.plan_cuts([0] + [i * 3.9 + 0.5 for i in range(1, 15)])
        c = f.cut_frames(cuts)
        lens = f.shot_lengths(c)
        self.assertEqual(c[0], 0)
        self.assertEqual(c[-1], 1800)
        self.assertEqual(sum(lens) - 14 * 15, 1800)

    def test_ass(self):
        cues = [{"start": 0.5, "end": 2.0, "idx": [0, 1]}]
        txt = f.ass_text(cues, ["Привет,", "мир."], "DejaVu Sans", 0.7)
        self.assertIn("Dialogue: 0,0:00:01.20,0:00:02.70,Sub", txt)
        self.assertIn("Привет, мир.", txt)


if __name__ == "__main__":
    unittest.main()
