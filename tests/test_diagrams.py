"""Диаграммалар (Remotion + Keeper): сан тастыктоо, Gemini жоопторун чыпкалоо, кадр алмаштыруу (рендерсиз, тармаксыз)."""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from pipeline import diagrams as dg
from pipeline.config import load_config

SCRIPT = ("Below the frost line, roughly three to five feet down, the earth stays between 7 and 21 degrees. "
          "In 1795 France offered 12,000 francs. In 1804 Appert opened a factory. By 1806 the navy used it. "
          "Louis Pasteur explained it in 1864.")


def good_timeline(scene=5):
    return {"scene": scene, "template": "timeline", "pose": "surprise", "side": "left", "title": "From jar to can",
            "labels": [], "numbers": [], "events": [{"year": "1795", "label": "Prize offered"},
                                                    {"year": "1804", "label": "First factory"},
                                                    {"year": "1864", "label": "Pasteur"}]}


class Validate(unittest.TestCase):
    ids = {1, 2, 3, 4, 5, 6, 7, 8}

    def test_good(self):
        v, why = dg.validate(good_timeline(), self.ids, SCRIPT)
        self.assertEqual(why, "ok")
        self.assertEqual(v["template"], "timeline")

    def test_invented_year_rejected(self):
        s = good_timeline()
        s["events"][1]["year"] = "1810"
        v, why = dg.validate(s, self.ids, SCRIPT)
        self.assertIsNone(v)
        self.assertIn("1810", why)

    def test_invented_number_rejected(self):
        s = {"scene": 4, "template": "cellar", "pose": "point", "side": "right", "title": "Below the frost line",
             "labels": ["Frost line", "Root cellar", "Stable cool"], "numbers": ["3–5 ft", "9–30 °C"], "events": []}
        v, why = dg.validate(s, self.ids, SCRIPT)
        self.assertIsNone(v)
        self.assertIn("«9»", why)                      # 9 сценарийде жок
        s["numbers"] = ["3–5 ft", "7–21 °C"]           # «three to five feet» сөз менен, 7 жана 21 цифра менен — баары бар
        v, _ = dg.validate(s, self.ids, SCRIPT)
        self.assertIsNotNone(v)
        s["numbers"] = ["3–5 ft", "7–30 °C"]
        self.assertIsNone(dg.validate(s, self.ids, SCRIPT)[0])

    def test_number_words_and_thousands(self):
        self.assertTrue(dg.number_supported("95", "ninety-five percent humidity"))
        self.assertTrue(dg.number_supported("90", "ninety to ninety-five percent"))
        self.assertTrue(dg.number_supported("12000", "a prize of 12,000 francs"))
        self.assertFalse(dg.number_supported("40", "a prize of 12,000 francs"))

    def test_hook_scene_and_unknown_scene_rejected(self):
        for sid in (1, 2, 99):
            v, _ = dg.validate(good_timeline(sid), self.ids, SCRIPT)
            self.assertIsNone(v)

    def test_long_label_and_bad_template(self):
        s = good_timeline()
        s["title"] = "this title is far too long to be shown on a screen"
        self.assertIsNone(dg.validate(s, self.ids, SCRIPT)[0])
        s = good_timeline()
        s["template"] = "pie_chart"
        self.assertIsNone(dg.validate(s, self.ids, SCRIPT)[0])

    def test_unknown_pose_becomes_point(self):
        s = good_timeline()
        s["pose"] = "dance"
        self.assertEqual(dg.validate(s, self.ids, SCRIPT)[0]["pose"], "point")


class FakeG:
    def __init__(self, diagrams):
        self.diagrams = diagrams
        self.calls = 0

    def json(self, prompt, **kw):
        self.calls += 1
        return {"diagrams": self.diagrams}


def make_ctx(tmp):
    cfg = load_config("survival_history")
    return SimpleNamespace(cfg=cfg, store=None, video_id="Video_T", registry={},
                           path=lambda *p: Path(tmp, *p))


class Plan(unittest.TestCase):
    def test_filters_neighbours_and_bad_and_caches(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "script").mkdir()
            ctx = make_ctx(t)
            scenes = [{"id": i, "text": f"scene {i}"} for i in range(1, 9)]
            bad = good_timeline(6)
            bad["events"][0]["year"] = "1111"
            g = FakeG([good_timeline(4), good_timeline(5), bad, good_timeline(7)])
            out = dg.plan(ctx, g, scenes, SCRIPT, log=lambda *_: None)
            self.assertEqual([x["scene"] for x in out], [4, 7])      # 5 — 4-ке кошуна, 6 — ойдон дата
            out2 = dg.plan(ctx, g, scenes, SCRIPT, log=lambda *_: None)
            self.assertEqual(out2, out)
            self.assertEqual(g.calls, 1)                              # кэштен


class Apply(unittest.TestCase):
    def test_replaces_shots_with_slices_and_licenses(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "clips").mkdir()
            ctx = make_ctx(t)
            shots = [{"i": i, "scene": 4 if i < 3 else 5, "dur": 3.0, "start": i * 3.0, "kind": "video", "asset": f"p:{i}",
                      "file": f"p{i}.mp4", "source": "pixabay", "ai_score": 3, "extend": True} for i in range(6)]
            lic = [{"shot": s["i"], "type": "video", "source": "pixabay", "id": s["asset"], "author": "a",
                    "page_url": "x", "license": "Pixabay", "license_url": "u", "file": s["file"], "query": "q"} for s in shots]
            rendered = []

            def fake_render(comp, props, out, **kw):
                rendered.append((comp, props, out.name))
                out.write_bytes(b"x" * 10)
                return out

            spec = {"scene": 4, "template": "timeline", "pose": "point", "side": "right", "title": "T", "labels": [],
                    "numbers": [], "events": [{"year": "1795", "label": "A"}, {"year": "1804", "label": "B"}]}
            rep = dg.apply(ctx, shots, lic, [spec], dg.PALETTES[0], log=lambda *_: None, render=fake_render)
            self.assertEqual(rep["shots_replaced"], 3)
            self.assertEqual(len(rendered), 1)
            comp, props, name = rendered[0]
            self.assertEqual(comp, "Diagram")
            self.assertAlmostEqual(props["seconds"], 9.0 + dg.TAIL, places=2)
            self.assertEqual(props["guide"], {"pose": "point", "side": "right"})
            self.assertNotIn("name", props["palette"])
            s0, s1, s2 = shots[:3]
            self.assertEqual([s["offset"] for s in (s0, s1, s2)], [0.0, 3.0, 6.0])
            self.assertEqual(len({s["asset"] for s in (s0, s1, s2)}), 3)        # уникалдуу asset
            self.assertTrue(all(s["source"] == "diagram" and s["file"] == name and "ai_score" not in s
                                and "extend" not in s for s in (s0, s1, s2)))
            self.assertEqual(shots[3]["source"], "pixabay")                      # башка сахна тийилген жок
            self.assertEqual(lic[0]["source"], "diagram")
            self.assertTrue(lic[0]["license"] and lic[0]["page_url"] == "")
            self.assertEqual(lic[3]["source"], "pixabay")

    def test_render_failure_keeps_stock(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "clips").mkdir()
            ctx = make_ctx(t)
            shots = [{"i": i, "scene": 4, "dur": 3.0, "start": i * 3.0, "kind": "video", "asset": f"p:{i}",
                      "file": f"p{i}.mp4", "source": "pixabay"} for i in range(2)]
            lic = [{"shot": i, "source": "pixabay", "license": "P", "page_url": "x", "file": f"p{i}.mp4"} for i in range(2)]

            def boom(*a, **k):
                raise RuntimeError("no browser")

            spec = {"scene": 4, "template": "osmosis", "pose": "idle", "side": "left", "title": "T",
                    "labels": ["Salt", "Thirst"], "numbers": [], "events": []}
            rep = dg.apply(ctx, shots, lic, [spec], dg.PALETTES[0], log=lambda *_: None, render=boom)
            self.assertEqual(rep["shots_replaced"], 0)
            self.assertEqual(rep["skipped"][0]["scene"], 4)
            self.assertTrue(all(s["source"] == "pixabay" for s in shots))

    def test_too_short_scene_skipped(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "clips").mkdir()
            ctx = make_ctx(t)
            shots = [{"i": 0, "scene": 4, "dur": 3.0, "source": "pixabay"}]
            rep = dg.apply(ctx, shots, [{"shot": 0}], [good_timeline(4)], dg.PALETTES[0], log=lambda *_: None,
                           render=lambda *a, **k: None)
            self.assertEqual(rep["shots_replaced"], 0)
            self.assertIn("кыска", rep["skipped"][0]["why"])


class Misc(unittest.TestCase):
    def test_palette_varies_by_history(self):
        reg = {"videos": {"Video_A": {"diagram_palette": "parchment"}}}
        self.assertNotEqual(dg.pick_palette("Video_B", reg)["name"], "parchment")

    def test_enabled_requires_niche_flag_and_remotion(self):
        ctx = make_ctx("/tmp")
        self.assertFalse(dg.enabled(ctx))                           # YTA_REMOTION өчүк
        ctx2 = SimpleNamespace(cfg=load_config("tech_history"), store=None)
        self.assertFalse(dg.enabled(ctx2))


class RemotionRoots(unittest.TestCase):
    def test_sh_test_allowed_prod_not(self):
        import os
        from pipeline import remotion_render as rr
        class S:  # noqa
            def __init__(self, n): self.root_name = n
        os.environ["YTA_REMOTION"] = "1"
        try:
            self.assertTrue(rr.active(S("YouTube_Auto_SH_TEST")))
            self.assertFalse(rr.active(S("YouTube_Auto_SH")))
            self.assertFalse(rr.REMOTION_PRODUCTION_APPROVED)
        finally:
            os.environ.pop("YTA_REMOTION", None)


if __name__ == "__main__":
    unittest.main()
