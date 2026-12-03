"""s1 adjust_length: модель жалпы нускамага жооп бербесе, 2-аракеттен баштап чыныгы натыйжа айтылып кыскартылат."""
import re
import unittest

from pipeline.stages import s1_script as s1


class StubbornGem:
    """1-аракетте текстти өзгөртпөйт; нускамада «убрать ещё минимум D слов» болгондо гана D'ге кыскартат."""

    def __init__(self):
        self.prompts = []

    def text(self, prompt, purpose="", temperature=0.5, **kw):
        self.prompts.append(prompt)
        body = prompt.split("ТЕКСТ:\n", 1)[1]
        words = body.split()
        m = re.search(r"УБРАТЬ ещё минимум (\d+) слов", prompt)
        if m:
            return " ".join(words[: len(words) - int(m.group(1)) - 5])
        return body


class TestAdjustLength(unittest.TestCase):
    def test_feedback_makes_shortening_work(self):
        text = " ".join(f"слово{i}" for i in range(1297))
        g = StubbornGem()
        out = s1.adjust_length(g, text, 1100, 1200, lambda m: None)
        self.assertTrue(1100 <= len(out.split()) <= 1200, len(out.split()))
        self.assertNotIn("УБРАТЬ", g.prompts[0])               # 1-аракеттин нускамасы мурункудай
        self.assertIn("УБРАТЬ ещё минимум", g.prompts[1])

    def test_in_range_untouched(self):
        text = " ".join("a" for _ in range(1150))
        g = StubbornGem()
        self.assertEqual(s1.adjust_length(g, text, 1100, 1200, lambda m: None), text)
        self.assertEqual(g.prompts, [])

    def test_still_fails_when_model_never_helps(self):
        class Never:
            def text(self, prompt, **kw):
                return prompt.split("ТЕКСТ:\n", 1)[1]
        text = " ".join("a" for _ in range(1400))
        with self.assertRaises(Exception):
            s1.adjust_length(Never(), text, 1100, 1200, lambda m: None)


    def test_near_range_stops_after_bad_answer(self):
        class OverCut:
            calls = 0
            def text(self, prompt, **kw):
                OverCut.calls += 1
                return " ".join(prompt.split("ТЕКСТ:\n", 1)[1].split()[:800])
        text = " ".join("a" for _ in range(1208))                # чектен 8 гана ашык
        out = s1.adjust_length(OverCut(), text, 1100, 1200, lambda m: None)
        self.assertEqual(len(out.split()), 1208)                  # ±60 ичинде — кабыл алынат
        self.assertEqual(OverCut.calls, 2)                        # 5 эмес, 2 гана суроо


if __name__ == "__main__":
    unittest.main()
