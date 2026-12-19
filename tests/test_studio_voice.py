import re
import unittest

from pipeline.studio_voice import split_text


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


if __name__ == "__main__":
    unittest.main()
