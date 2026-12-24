"""Rules for selected 3D scenes in map films (tools/history_map/scripts/check_scenes3d.py)."""
import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "tools" / "history_map"
spec = importlib.util.spec_from_file_location("check_scenes3d", ROOT / "scripts" / "check_scenes3d.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def story(*scenes, dur=33.0):
    base = dict(scene="magellan", shot="departure", why="scale a route line cannot show")
    return {"title": "x", "durationSec": dur, "scenes3d": [{**base, "id": f"s{i}", **s} for i, s in enumerate(scenes)]}


class Scenes3DRules(unittest.TestCase):
    good = story(dict(t0=7, t1=11.5), dict(t0=24, t1=28, shot="return"))

    def bad(self, st, used=None):
        return " | ".join(mod.check(st, used or {})[1])

    def test_good_story_passes(self):
        self.assertEqual(self.bad(self.good), "")

    def test_no_3d_is_allowed(self):
        self.assertEqual(self.bad({"title": "x", "durationSec": 30}), "")

    def test_length_limits(self):
        self.assertIn("allowed 3–8", self.bad(story(dict(t0=7, t1=9))))
        self.assertIn("allowed 3–8", self.bad(story(dict(t0=7, t1=16), dur=60.0)))

    def test_map_stays_main(self):
        self.assertIn("limit 30%", self.bad(story(dict(t0=5, t1=12), dict(t0=16, t1=23))))

    def test_starts_and_ends_on_map_and_returns_between(self):
        self.assertIn("open on the map", self.bad(story(dict(t0=0, t1=4))))
        self.assertIn("end on the map", self.bad(story(dict(t0=28, t1=32.5))))
        self.assertIn("less than 2 s of map", self.bad(story(dict(t0=7, t1=11), dict(t0=12, t1=16))))

    def test_reason_and_module_required(self):
        self.assertIn("no reason", self.bad(story(dict(t0=7, t1=11, why=""))))
        self.assertIn("is missing", self.bad(story(dict(t0=7, t1=11, scene="nope"))))

    def test_shot_is_never_reused(self):
        used = {"magellan/return": "Video 21"}
        self.assertIn("already used", self.bad(copy.deepcopy(self.good), used))

    def test_test_project_follows_rules(self):
        st = json.loads((ROOT / "projects" / "test_magallanes" / "story.json").read_text())
        share, bad = mod.check(st, {})
        self.assertEqual(bad, [])
        self.assertLessEqual(share, 0.30)


if __name__ == "__main__":
    unittest.main()
