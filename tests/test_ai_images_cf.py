"""AI-сүрөттөр — Cloudflare FLUX.1 schnell провайдери (колдонуучунун чечими 2026-11-28, TEST гана). Жалган API."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from pipeline import ai_images as ai
from pipeline import cf_budget as cb
from pipeline.cloudflare_ai import QuotaError
from pipeline.stages.s5_visuals import VisualsStage
from pipeline.storage import LocalStore
from tests.test_ai_images import FakeGem, png_bytes, stock_asset

CF = {"YTA_AI_IMAGE_PROVIDER": "cloudflare"}


def square(d: Path, name: str, vf: str) -> Path:
    p = d / name
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=1024x1024", "-vf", vf,
                    "-frames:v", "1", str(p)], check=True)
    return p


class FakeCF:
    """CloudflareGen'дин ордуна: сүрөт байттары, күнүмдүк журнал (чыныгы cf_budget.Budget)."""

    def __init__(self, data: bytes, used: float = 0.0, fail=None):
        self.data, self.fail, self.calls, self.saved = data, fail, 0, 0
        self.budget = cb.Budget({})
        if used:
            self.budget.record(True, used)
        self.est = cb.estimate_neurons(1024, 1024, ai.CF_STEPS)
        self.made = 0

    capacity = ai.CloudflareGen.capacity
    report = ai.CloudflareGen.report

    def generate(self, prompt):
        self.calls += 1
        if self.fail:
            raise self.fail
        self.budget.check(self.est)                 # чыныгы модулдагыдай: суроодон МУРУН
        self.budget.record(True, self.est)
        self.made += 1
        return self.data

    def save(self):
        self.saved += 1


class TestProviderRules(unittest.TestCase):
    def test_models_and_cap(self):
        with mock.patch.dict(os.environ, {**CF, "YTA_AI_IMAGE_MAX": "500"}):
            self.assertEqual(ai.models(), [ai.CF_MODEL])          # акы төлөнүүчү Leonardo эч качан
            b = ai.Budget.from_env()
            self.assertEqual(b.max_images, 72)                    # 72 — чек, андан ашпайт
            self.assertTrue(b.can(ai.CF_MODEL))
        with mock.patch.dict(os.environ, {**CF, "YTA_AI_IMAGE_MAX": "10"}):
            self.assertEqual(ai.Budget.from_env().max_images, 10)
        self.assertEqual(ai.price(ai.CF_MODEL), 0.0)
        self.assertTrue(ai.is_ai("cloudflare") and ai.is_ai("gemini") and not ai.is_ai("pixabay"))

    def test_only_missing_footage_slots(self):
        shots = [{"i": k, "scene": 1 + k // 3} for k in range(6)]
        scores = {0: 3, 1: 4, 2: 1, 3: 3, 4: 4, 5: 4}            # 0 жана 3 — сахнанын биринчиси, баасы 3
        self.assertEqual(ai.select_slots(shots, scores, 10), [0, 2])  # Gemini режими: 3-баалуу биринчи кадр да
        self.assertEqual(ai.select_slots(shots, scores, 10, only_missing=True), [2])

    def test_prompt_rules_avoid_hands_and_text(self):
        self.assertIn("hands or fingers", ai.PROMPT_RULES)
        self.assertIn("readable writing", ai.PROMPT_RULES)

    def test_asset_license_is_flux(self):
        a = ai.make_asset("k1", ai.CF_MODEL, "p")
        self.assertEqual(a.source, "cloudflare")
        self.assertIn("FLUX.1 [schnell]", a.license)


class TestSmartCrop(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_plain_image_center(self):
        p = square(self.d, "plain.png", "null")
        self.assertEqual(ai.crop_y(p, 1024, 1024), (1024 - 576) // 2)

    def test_letterbox_bars_and_detail_kept(self):
        # моделдин кара тилкелери (жогору/ылдый 128 px) + деталдар ылдыйкы бөлүктө
        p = square(self.d, "bars.png", "drawgrid=w=16:h=16:t=2:c=white@1,"
                                       "drawbox=y=0:h=520:w=1024:c=gray:t=fill,"
                                       "drawbox=y=0:h=128:w=1024:c=black:t=fill,"
                                       "drawbox=y=896:h=128:w=1024:c=black:t=fill")
        y = ai.crop_y(p, 1024, 1024)
        self.assertGreaterEqual(y, 128 - 8)                       # кара тилке кирбейт
        self.assertLessEqual(y + 576, 896 + 8)
        self.assertGreater(y, (1024 - 576) // 2 - 8)              # деталдарга карай жылды (борбордон төмөн/тең)

    def test_to_frame_outputs_1080p(self):
        raw = square(self.d, "r.png", "null")
        out = ai.to_frame(raw, self.d / "o.jpg")
        from pipeline import media
        st = media.probe(out)["streams"][0]
        self.assertEqual((st["width"], st["height"]), (1920, 1080))


class TestCallCloudflare(unittest.TestCase):
    def test_daily_limit_stops_before_request(self):
        b = ai.Budget(max_images=72, max_usd=0.0)
        b.cf = FakeCF(b"x", used=8990.0)
        self.assertIsNone(ai.call_cloudflare(ai.CF_MODEL, "p", b))
        self.assertIn("коопсуз чеги", b.stopped)
        self.assertEqual(b.cf.made, 0)

    def test_free_quota_stops(self):
        b = ai.Budget(max_images=72, max_usd=0.0)
        b.cf = FakeCF(b"x", fail=QuotaError("3036"))
        self.assertIsNone(ai.call_cloudflare(ai.CF_MODEL, "p", b))
        self.assertIn("акы төлөнүүчү режимге өтүлбөйт", b.stopped)

    def test_no_keys(self):
        b = ai.Budget()
        self.assertIsNone(ai.call_cloudflare(ai.CF_MODEL, "p", b))
        self.assertIn("ачкычтары жок", b.stopped)


class TestStageCloudflare(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        (self.d / "proj" / "clips").mkdir(parents=True)
        self.clip = self.d / "c.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:duration=6",
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(self.clip)], check=True)
        self.shots = [{"i": k, "scene": 1 + k // 3, "dur": 3.0} for k in range(6)]
        self.scenes = {1: {"text": "Страх мешает нам двигаться"}, 2: {"text": "Сделай первый шаг сегодня"}}
        self.results = [(k, stock_asset(k), self.clip, 6.0, "fresh", 0.5) for k in range(6)]
        self.store = LocalStore(self.d / "drive")
        self.data = square(self.d, "sq.png", "null").read_bytes()

    def tearDown(self):
        self.tmp.cleanup()

    def run_stage(self, cf, scores, rates):
        gem = FakeGem(png_bytes(self.d), scores=list(rates))
        ctx = SimpleNamespace(log=lambda m: None, services={"gemini": gem, "cloudflare_gen": cf}, store=self.store,
                              registry={}, video_id="Video_011", path=lambda *p: self.d.joinpath("proj", *p))
        with mock.patch.dict(os.environ, CF):
            return VisualsStage().add_ai_images(ctx, self.results, self.shots, self.scenes,
                                                {"scores": dict(scores), "avg": 3.0})

    def test_flux_only_for_missing_footage_and_rated(self):
        cf = FakeCF(self.data)
        out, info = self.run_stage(cf, {0: 3, 1: 1, 2: 4, 3: 4, 4: 2, 5: 4}, [4, 2])
        src = {r[0]: r[1].source for r in out}
        self.assertEqual(src[1], "cloudflare")                    # 1/5 сток → FLUX 4/5 → коюлду
        self.assertEqual(src[4], "pixabay")                       # FLUX 2/5 ≤ 2 → сток калат
        self.assertEqual(src[0], "pixabay")                       # баасы 3 — AI суралбайт (видео бар)
        self.assertEqual(cf.calls, 2)
        self.assertEqual(cf.saved, 1)                             # журнал сакталды
        self.assertEqual(info["provider"], "cloudflare")
        self.assertEqual(info["cloudflare"]["images"], 2)

    def test_capacity_limits_batch(self):
        cf = FakeCF(self.data, used=9000 - 1.5 * cb.estimate_neurons())   # чекке чейин 1 сүрөт гана
        out, info = self.run_stage(cf, {0: 1, 1: 4, 2: 1, 3: 4, 4: 1, 5: 4}, [4])
        self.assertEqual(cf.calls, 1)
        self.assertEqual(len(info["slots"]), 1)

    def test_unrated_flux_is_not_used(self):
        cf = FakeCF(self.data)
        with mock.patch.object(VisualsStage, "_rate", return_value={}):
            out, info = self.run_stage(cf, {0: 4, 1: 1, 2: 4, 3: 4, 4: 4, 5: 4}, [])
        self.assertTrue(all(r[1].source == "pixabay" for r in out))


if __name__ == "__main__":
    unittest.main()
