"""Ар ишке өз Google долбоору: кадр тандоо / TTS / калганы (2026-11-29)."""
import os
import unittest
from types import SimpleNamespace
from unittest import mock

from pipeline.gemini import Gemini
from tests.test_gemini_errors import DETAILS, FakeAPIError


class Client:
    def __init__(self, name, fail=False):
        self.name, self.calls, self.fail = name, [], fail
        self.models = self

    def generate_content(self, model, contents, config=None):
        self.calls.append(model)
        if self.fail:
            raise FakeAPIError(DETAILS)
        return SimpleNamespace(text="[4, 5]")


def make(**roles):
    main = Client("main")
    g = Gemini("k", text_models=["m1", "m2"], tts_models=["t1"], client=main, log=lambda s: None,
               sleep=lambda s: None, role_clients=roles)
    return g, main


class TestRoles(unittest.TestCase):
    def test_frame_uses_only_frame_project(self):
        fr = Client("frame")
        g, main = make(frame=fr)
        g.rate_frames([(b"x", "a"), (b"y", "b")])
        g.json("{}", purpose="visual_beats")
        g.json("{}", purpose="scenes")
        self.assertEqual(len(fr.calls), 2)
        self.assertEqual(len(main.calls), 1)               # сценарий/сахна — негизги ачкыч
        self.assertEqual(g.requests_by_role, {"frame": 2, "main": 1})
        self.assertEqual({u["project"] for u in g.usage}, {"frame", "main"})

    def test_no_fallback_to_main_on_quota(self):
        fr = Client("frame", fail=True)
        g, main = make(frame=fr)
        with self.assertRaises(Exception):
            g.rate_frames([(b"x", "a")])
        self.assertEqual(main.calls, [])                    # башка долбоорго ЖАШЫРЫН өтпөйт
        self.assertTrue(all(k.startswith("frame:") for k in g.skip_until))
        self.assertEqual(g.errors_log[0]["key_role"], "frame")

    def test_without_role_keys_old_behaviour(self):
        g, main = make()
        g.rate_frames([(b"x", "a"), (b"y", "b")])
        self.assertEqual(len(main.calls), 1)
        self.assertEqual(g.role("tts"), "main")

    def test_from_config_reads_designated_secrets(self):
        from pipeline import gemini
        cfg = SimpleNamespace(text_models=["m"], tts_models=["t"], embed_model="e")
        with mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "a", "MOTIVATION_FRAME_API_KEY": "",
                                          "MOTIVATION_TTS_API_KEY": "", "MOTIVATION_SCRIPT_API": ""}), \
                mock.patch.object(gemini, "Gemini") as G:
            gemini.from_config(cfg, log=lambda s: None)
            self.assertEqual(G.call_args.kwargs["role_keys"], {"frame": None, "tts": None, "script": None})
        with mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "a", "MOTIVATION_FRAME_API_KEY": "f",
                                          "MOTIVATION_TTS_API_KEY": "t", "MOTIVATION_SCRIPT_API": "s"}), \
                mock.patch.object(gemini, "Gemini") as G:
            gemini.from_config(cfg, log=lambda s: None)
            self.assertEqual(G.call_args.kwargs["role_keys"], {"frame": "f", "tts": "t", "script": "s"})

    def test_script_purposes_use_script_project(self):
        sc = Client("script")
        g, main = make(script=sc)
        g.json("{}", purpose="script_draft")
        g.json("{}", purpose="format_fix")
        g.json("{}", purpose="scenes")                     # s2 сахна — негизги ачкыч калат
        self.assertEqual(len(sc.calls), 2)
        self.assertEqual(len(main.calls), 1)


class TestPoultryKeys(unittest.TestCase):
    def test_tts_key(self):
        from poultry_ig_agent import llm
        with mock.patch.dict(os.environ, {"POULTRY_GEMINI_API_KEY": "g", "POULTRY_TTS_API_KEY": "t"}):
            self.assertEqual(llm.tts_api_key(), "t")
            self.assertEqual(llm.api_key(), "g")
        with mock.patch.dict(os.environ, {"POULTRY_GEMINI_API_KEY": "g", "POULTRY_TTS_API_KEY": ""}):
            self.assertEqual(llm.tts_api_key(), "g")


if __name__ == "__main__":
    unittest.main()
