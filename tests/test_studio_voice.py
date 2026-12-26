import re
import unittest

from pipeline import studio_voice
from pipeline.studio_voice import BASE, NEUTRAL, cut_head, level, parse_segments, speak, split_text, text_start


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


class Numbers(unittest.TestCase):
    def fold(self, t):
        from pipeline.asr import norm_word
        from pipeline.studio_voice import fold_numbers
        return " ".join(w for w, _ in fold_numbers([norm_word(x) for x in t.split()]))

    def test_words_and_digits_match(self):
        for a, b in [("One hundred and ninety-nine steps", "199 steps"), ("One hundred ninety nine steps", "199 steps"),
                     ("Day three thousand, six hundred and forty-nine.", "Day 3,649."), ("day two thousand the doctor", "day 2000 the doctor"),
                     ("forty-three people", "43 people")]:
            self.assertEqual(self.fold(a), self.fold(b))

    def test_separate_numbers_stay_separate(self):
        self.assertEqual(self.fold("One. Two. Three."), "1 2 3")
        self.assertEqual(self.fold("One hundred and eleven. One hundred and twelve."), "111 112")
        self.assertEqual(self.fold("One hundred and... Skip"), "100 and skip")

    def test_index_points_to_the_original_word(self):
        from pipeline.studio_voice import fold_numbers
        self.assertEqual(fold_numbers(["say", "one", "hundred", "and", "two", "steps"]), [("say", 0), ("102", 1), ("steps", 5)])


class SpokenDirection(unittest.TestCase):
    TEXT = "Then Juno saw them. Ten thousand trees."
    HEAD = "voice direction hushed awe then soft and emotional".split()
    BODY = "then juno saw them ten thousand trees".split()

    @staticmethod
    def timed(words):
        return [(w, i * 0.5, i * 0.5 + 0.3) for i, w in enumerate(words)]

    @staticmethod
    def pcm(n):
        import array
        return array.array("h", (9000 if (i % 500) < 300 else 0 for i in range(n * 500))).tobytes()

    def test_direction_read_aloud_is_cut_off(self):
        heard = self.HEAD + self.BODY
        pcm, _, rep = speak(lambda *a: (self.pcm(len(heard)), 1000), lambda p, r: self.timed(heard), self.TEXT, "x")
        self.assertEqual(rep["direction_words_cut"], len(self.HEAD))
        self.assertAlmostEqual(len(pcm) / 2 / 1000, len(self.BODY) * 0.5, delta=0.25)

    def test_clean_reading_is_untouched(self):
        raw = self.pcm(len(self.BODY))
        pcm, _, rep = speak(lambda *a: (raw, 1000), lambda p, r: self.timed(self.BODY), self.TEXT, "x")
        self.assertEqual((pcm, rep["direction_words_cut"], rep["attempts"]), (raw, 0, 1))

    def test_wrong_reading_is_retried_without_direction_then_fails(self):
        used = []

        def tts(t, st, v):
            used.append(v)
            return self.pcm(3), 1000

        with self.assertRaises(RuntimeError):
            speak(tts, lambda p, r: self.timed(["something", "else", "entirely"]), self.TEXT, "x")
        self.assertEqual(used, [0, 0, 2])

    def test_misheard_first_word_keeps_the_text(self):
        k, cover = text_start(self.BODY, self.HEAD + ["than"] + self.BODY[1:])
        self.assertIn(k, (len(self.HEAD), len(self.HEAD) + 1))
        self.assertGreater(cover, 0.8)

    def test_cut_lands_in_silence(self):
        import array
        a = array.array("h", cut_head(self.pcm(4), 1000, 0.8, 1.0))
        self.assertLess(sum(map(abs, a[:20])), 1)


class TestKeys(unittest.TestCase):
    def test_empty_and_duplicate_keys_skipped_poultry_ignored(self):
        env = {"MOTIVATION_TTS_API_KEY": "a", "GEMINI_API_KEY": "b", "GOOGLE_API_KEY": "b",
               "POULTRY_TTS_API_KEY": "c", "SH_TTS_API_KEY": " "}
        self.assertEqual([n for n, _ in studio_voice.voice_keys(env)], ["MOTIVATION_TTS_API_KEY", "GEMINI_API_KEY"])

    def test_quota_moves_to_next_key_and_stays_there(self):
        from pipeline.gemini import QuotaExhausted

        def fn(c):
            if c == "dead":
                raise QuotaExhausted("x")
            return c
        clients = [("A", "dead"), ("B", "live")]
        self.assertEqual(studio_voice.with_next_key(clients, fn), "live")
        self.assertEqual(clients, [("B", "live")])
        with self.assertRaises(QuotaExhausted):
            studio_voice.with_next_key([("A", "dead")], fn)


if __name__ == "__main__":
    unittest.main()
