import re
import unittest

from pipeline.studio_voice import BASE, NEUTRAL, level, parse_segments, split_text


class SplitTextTest(unittest.TestCase):
    def test_no_words_lost(self):
        t = "One two three. Four five six! Seven eight nine? " * 40
        parts = split_text(t, 120)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p) <= 120 for p in parts))
        self.assertEqual(re.sub(r"\s+", " ", " ".join(parts)), re.sub(r"\s+", " ", t).strip())

    def test_long_sentence_split(self):
        t = ("word, " * 100).strip()
        parts = split_text(t, 80)
        self.assertEqual(" ".join(parts).replace(" ", ""), t.replace(" ", ""))



class Emotions(unittest.TestCase):
    def test_tags_never_reach_the_spoken_text(self):
        segs = parse_segments("Intro.\n[Curious] One  two.\n[Serious, whispering] Three.\n[Shocked]\n")
        self.assertEqual([t for _, t in segs], ["Intro.", "One two.", "Three."])
        self.assertEqual(segs[0][0], NEUTRAL)
        self.assertTrue(segs[1][0].startswith(BASE) and segs[1][0] != segs[2][0])

    def test_long_direction_is_a_tag_too(self):
        tag = "Mystery, " + "hushed awe, then soft and emotional, " * 4 + "nearly breaking"
        segs = parse_segments(f"[{tag}]\nThen she saw them.")
        self.assertEqual([t for _, t in segs], ["Then she saw them."])
        self.assertIn("nearly breaking", segs[0][0])

    def test_plain_text_is_unchanged(self):
        self.assertEqual(parse_segments("A b.\nC d."), [(NEUTRAL, "A b. C d.")])

    def test_level_matches_loudness_without_clipping(self):
        import array
        import math

        def tone(amp):
            return array.array("h", (int(amp * math.sin(i / 9)) for i in range(24000))).tobytes()

        a, b = (max(array.array("h", level(tone(x)))) for x in (3000, 15000))
        self.assertLess(abs(a - b), 60)
        self.assertLess(max(a, b), 32000)


if __name__ == "__main__":
    unittest.main()
