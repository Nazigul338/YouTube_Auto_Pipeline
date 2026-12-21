"""Hero сахналар: план валидациясы, кесиндиге бөлүү, кадр/лицензия алмаштыруу (рендерсиз, тармаксыз)."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from pipeline import hero

TEXT = "In winter, families stored cabbages in a cold cellar below the frost line."


def make_ctx(root):
    p = Path(root)
    (p / "script").mkdir(exist_ok=True)
    (p / "clips").mkdir(exist_ok=True)
    return SimpleNamespace(video_id="Video_X", path=lambda *a: p.joinpath(*a), store=None,
                           cfg=SimpleNamespace(niche_data={"hero": True}))


class Validate(unittest.TestCase):
    def test_good_and_defaults(self):
        v = hero.validate({"scene": 3, "bg": "cellar", "sprite": "map", "side": "right", "props": ["jar", "x", "ice"],
                           "caption": "cold cellar below the frost line"}, TEXT)
        self.assertEqual((v["bg"], v["sprite"], v["side"], v["props"]), ("cellar", "map", "right", ["jar", "ice"]))
        self.assertEqual(v["caption"], "cold cellar below the frost line")
        d = hero.validate({"scene": 4, "bg": "moon", "sprite": "fly", "side": "up", "props": "jar", "caption": "x"}, TEXT)
        self.assertEqual((d["bg"], d["sprite"], d["side"], d["props"], d["caption"]), ("winter", "stand", "left", [], ""))

    def test_caption_must_be_quote(self):
        self.assertTrue(hero.caption_ok("Cold Cellar!", TEXT))
        self.assertFalse(hero.caption_ok("warm fireplace stories", TEXT))        # ойдон чыгарылган
        self.assertFalse(hero.caption_ok("a b c d e f g h i", "a b c d e f g h i"))   # >8 сөз
        self.assertFalse(hero.caption_ok("", TEXT))


class Plan(unittest.TestCase):
    def test_missing_scenes_get_defaults_and_neighbours_differ(self):
        with tempfile.TemporaryDirectory() as t:
            ctx = make_ctx(t)
            g = SimpleNamespace(json=lambda *a, **k: {"scenes": [
                {"scene": 1, "bg": "cabin", "sprite": "stand", "side": "left", "props": [], "caption": ""},
                {"scene": 2, "bg": "cabin", "sprite": "stand", "side": "left", "props": [], "caption": ""}]})
            scenes = [{"id": i, "text": TEXT} for i in (1, 2, 3)]
            plan = hero.plan(ctx, g, scenes, log=lambda *_: None)
            self.assertEqual([p["scene"] for p in plan], [1, 2, 3])
            self.assertNotEqual((plan[0]["sprite"], plan[0]["side"]), (plan[1]["sprite"], plan[1]["side"]))
            self.assertTrue((Path(t) / "script" / "hero_plan.json").exists())

    def test_gemini_failure_still_plans(self):
        with tempfile.TemporaryDirectory() as t:
            def boom(*a, **k): raise RuntimeError("503")
            plan = hero.plan(make_ctx(t), SimpleNamespace(json=boom), [{"id": 1, "text": TEXT}], log=lambda *_: None)
            self.assertEqual(len(plan), 1)


class Apply(unittest.TestCase):
    def shots(self):
        return [{"i": i, "scene": 4 if i < 5 else 5, "dur": 3.0, "start": i * 3.0, "kind": "video", "asset": f"p:{i}",
                 "file": f"p{i}.mp4", "source": "pixabay", "ai_score": 3, "extend": True} for i in range(7)]

    def lic(self, shots):
        return [{"shot": s["i"], "type": "video", "source": "pixabay", "id": s["asset"], "author": "a",
                 "page_url": "x", "license": "Pixabay", "license_url": "u", "file": s["file"], "query": "q"} for s in shots]

    def test_chunks_unique_assets_licenses(self):
        with tempfile.TemporaryDirectory() as t:
            ctx = make_ctx(t)
            shots = self.shots()
            lic = self.lic(shots)
            calls = []

            def fake(comp, props, out, **kw):
                calls.append((comp, props, out.name))
                out.write_bytes(b"x")
                return out
            spec = {"scene": 4, "bg": "cellar", "sprite": "map", "side": "left", "props": ["jar"], "caption": "cold cellar"}
            rep = hero.apply(ctx, shots, lic, [spec], set(), log=lambda *_: None, render=fake)
            self.assertEqual(rep["shots_replaced"], 5)             # сахна 4: 5 кадр × 3 сек = 15 сек → 2 кесинди (12 + 3)
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0][1]["caption"], "cold cellar")
            self.assertEqual(calls[1][1]["caption"], "")           # жазуу биринчи кесиндиде гана
            self.assertEqual(len({s["asset"] for s in shots[:5]}), 5)
            self.assertTrue(all(s["source"] == "hero" and "ai_score" not in s for s in shots[:5]))
            self.assertEqual([s["offset"] for s in shots[:4]], [0.0, 3.0, 6.0, 9.0])
            self.assertEqual(shots[4]["offset"], 0.0)
            self.assertEqual(shots[5]["source"], "pixabay")
            self.assertEqual(lic[0]["author"], "own")
            self.assertEqual(lic[0]["page_url"], "")

    def test_skip_scene_and_render_failure(self):
        with tempfile.TemporaryDirectory() as t:
            ctx = make_ctx(t)
            shots = self.shots()
            lic = self.lic(shots)
            specs = [{"scene": 4, "bg": "winter", "sprite": "run", "side": "left", "props": [], "caption": ""},
                     {"scene": 5, "bg": "winter", "sprite": "run", "side": "left", "props": [], "caption": ""}]

            def boom(*a, **k): raise RuntimeError("no browser")
            rep = hero.apply(ctx, shots, lic, specs, {4}, log=lambda *_: None, render=boom)
            self.assertEqual(rep["shots_replaced"], 0)
            self.assertEqual(len(rep["skipped"]), 1)               # 4 өткөрүлдү (skip), 5 рендер катасы
            self.assertTrue(all(s["source"] == "pixabay" for s in shots))


class Wiring(unittest.TestCase):
    def test_niche_and_s8(self):
        root = Path(__file__).resolve().parent.parent
        self.assertIn("hero: true", (root / "pipeline/niches/survival_history.yaml").read_text(encoding="utf-8"))
        self.assertIn('("diagram", "hero")', (root / "pipeline/stages/s8_render.py").read_text(encoding="utf-8"))
        for s in hero.SPRITES:
            self.assertTrue((root / f"tools/remotion/public/hero/{s}.png").exists(), s)


if __name__ == "__main__":
    unittest.main()


class ShotGrammar(unittest.TestCase):
    SPEC = {"scene": 1, "bg": "winter", "sprite": "stand", "side": "left", "props": ["jar"], "caption": ""}

    def test_durations_in_range_and_cover_clip(self):
        for span in (2.0, 3.0, 5.0, 6.5, 9.0, 12.0):
            cuts = hero.plan_cuts(span, self.SPEC, f"v-{span}")
            self.assertAlmostEqual(sum(c["dur"] for c in cuts), span + hero.TAIL, places=1)
            for c in cuts[:-1]:
                self.assertTrue(hero.CUT_MIN - 0.01 <= c["dur"] <= hero.CUT_MAX + 0.01 or span < 3, (span, c))
            self.assertEqual(hero.check_cuts(cuts, span + hero.TAIL), [], (span, cuts))

    def test_no_repeat_across_many_seeds_and_scenes(self):
        prev = None
        for k in range(60):
            cuts = hero.plan_cuts(9.0, self.SPEC, f"Video_X-{k}-0", prev)
            seq = ([prev] if prev else []) + cuts
            for a, b in zip(seq, seq[1:]):
                self.assertNotEqual((a["shot"], a["side"]), (b["shot"], b["side"]))
                self.assertNotEqual(a["shot"], b["shot"])
            prev = cuts[-1]

    def test_variety_and_determinism(self):
        shots = set()
        for k in range(30):
            shots |= {c["shot"] for c in hero.plan_cuts(12.0, self.SPEC, f"s{k}")}
        self.assertTrue({"wide", "medium", "close", "silhouette", "insert"} <= shots)
        self.assertEqual(hero.plan_cuts(8.0, self.SPEC, "same"), hero.plan_cuts(8.0, self.SPEC, "same"))

    def test_insert_only_with_props(self):
        spec = dict(self.SPEC, props=[])
        for k in range(40):
            self.assertNotIn("insert", [c["shot"] for c in hero.plan_cuts(12.0, spec, f"n{k}")])

    def test_first_cut_is_establishing(self):
        for k in range(30):
            self.assertIn(hero.plan_cuts(8.0, self.SPEC, f"f{k}")[0]["shot"], ("wide", "medium"))

    def test_check_cuts_flags_problems(self):
        bad = [{"at": 0, "dur": 9.0, "shot": "wide", "side": "left", "move": "push", "sprite": "back"},
               {"at": 9.0, "dur": 3.0, "shot": "wide", "side": "left", "move": "pull", "sprite": "back"}]
        self.assertGreaterEqual(len(hero.check_cuts(bad, 12.0)), 2)

    def test_apply_passes_cuts_to_render(self):
        seen = {}
        def fake(comp, props, out, log=print):
            seen["props"] = props
            Path(out).write_bytes(b"x")
        with tempfile.TemporaryDirectory() as t:
            ctx = make_ctx(t)
            shots = [{"i": i, "scene": 4, "dur": 3.5, "start": i * 3.5, "kind": "video", "asset": f"p{i}", "file": "f.mp4",
                      "source": "pixabay"} for i in range(3)]
            lic = [{"shot": i} for i in range(3)]
            hero.apply(ctx, shots, lic, [dict(self.SPEC, scene=4)], set(), log=lambda *_: None, render=fake)
        cuts = seen["props"]["cuts"]
        self.assertGreaterEqual(len(cuts), 2)
        self.assertEqual(hero.check_cuts(cuts, seen["props"]["seconds"]), [])
