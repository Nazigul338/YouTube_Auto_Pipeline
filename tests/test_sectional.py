"""Сценарийди бөлүк-бөлүк жаздыруу (sectional.py) — жалган Gemini."""
import unittest

from pipeline import sectional as sc


def body(n, tag="w"):
    return " ".join(f"{tag}{i}" for i in range(n))


class Gem:
    def __init__(self, sizes, section_fix=None):
        self.sizes, self.section_fix, self.calls = sizes, section_fix, []

    def json(self, prompt, purpose="", temperature=0.7, **kw):
        self.calls.append(purpose)
        return {"title": "Почему мы откладываем", "card": "ЗАВТРА НЕ НАСТУПИТ",
                "story": "Представь Анну...", "sections": [{"key": k, "points": ["мысль?"]} for k in sc.KEYS]}

    def text(self, prompt, purpose="", temperature=0.9, **kw):
        self.calls.append(purpose)
        if purpose == "script_section":
            return body(self.section_fix, "f")
        return "\n".join(f"### {k}\n{body(self.sizes[k], k)}" for k in sc.KEYS)


class TestSectional(unittest.TestCase):
    def kw(self):
        return dict(role="r", topic="t", style="s", hook="h", rules="- x", avoid="-", banned="-", log=lambda m: None)

    def test_budgets_respected_and_story_in_middle(self):
        g = Gem(dict(sc.BUDGET))
        d, info = sc.draft(g, **self.kw())
        self.assertTrue(d.startswith("НАЗВАНИЕ: Почему мы откладываем\nКАРТОЧКА: ЗАВТРА НЕ НАСТУПИТ"))
        self.assertEqual(g.calls, ["script_plan", "script_draft"])          # 2 гана суроо
        self.assertTrue(0.25 <= info["story_start_share"] <= 0.65)
        self.assertNotIn("###", d)

    def test_only_off_budget_section_rewritten(self):
        sizes = dict(sc.BUDGET, story=400)                                    # окуя өтө узун
        g = Gem(sizes, section_fix=190)
        d, info = sc.draft(g, **self.kw())
        self.assertEqual(g.calls.count("script_section"), 1)
        self.assertEqual(info["sizes"]["story"], 190)

    def test_missing_section_raises(self):
        class Bad(Gem):
            def text(self, prompt, purpose="", **kw):
                return "### hook\nтекст"
        with self.assertRaises(ValueError):
            sc.draft(Bad(dict(sc.BUDGET)), **self.kw())

    def test_parse_ignores_unknown_headers(self):
        raw = "\n".join(f"### {k}\nтекст {k}" for k in sc.KEYS) + "\n### notes\nещё"
        parts = sc.parse_sections(raw)
        self.assertEqual(list(parts), sc.KEYS)


if __name__ == "__main__":
    unittest.main()
