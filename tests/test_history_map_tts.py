"""pipeline.history_map_tts — тармаксыз тесттер (жалган жооп, чыныгы API колдонулбайт)."""
import base64
import io
import json
import os
import struct
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from pipeline import history_map_tts as h


def _resp(pcm: bytes):
    body = {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;rate=24000",
                                                                  "data": base64.b64encode(pcm).decode()}}]}}]}
    return io.BytesIO(json.dumps(body).encode())


class _Ctx:
    def __init__(self, f): self.f = f
    def __enter__(self): return self.f
    def __exit__(self, *a): return False


class HistoryMapTTSTest(unittest.TestCase):
    def test_body_has_voice_and_style(self):
        b = h.build_body("Hola", "Charon", "Lee claro")
        self.assertEqual(b["generationConfig"]["responseModalities"], ["AUDIO"])
        self.assertEqual(b["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"], "Charon")
        self.assertTrue(b["contents"][0]["parts"][0]["text"].endswith("Hola"))

    def test_wav_header(self):
        pcm = b"\x00\x01" * 2400
        w = h.pcm_to_wav(pcm)
        self.assertEqual(w[:4], b"RIFF")
        self.assertEqual(struct.unpack("<I", w[24:28])[0], 24000)
        self.assertEqual(len(w), 44 + len(pcm))

    def test_scrub_hides_key(self):
        self.assertNotIn("SECRET123", h.scrub("bad key SECRET123 here", "SECRET123"))

    def test_fallback_to_second_model_on_429(self):
        pcm = b"\x00\x00" * 100
        err = urllib.error.HTTPError("u", 429, "quota", {}, io.BytesIO(b'{"error":"quota KEYX"}'))
        calls = []

        def fake(req, timeout=0):
            calls.append(req.full_url)
            if len(calls) == 1:
                raise err
            self.assertEqual(req.get_header("X-goog-api-key"), "KEYX")
            return _Ctx(_resp(pcm))

        with mock.patch("urllib.request.urlopen", fake):
            out, model = h.synth("Hola", "Orus", "", "KEYX", ["m1", "m2"])
        self.assertEqual(out, pcm)
        self.assertEqual(model, "m2")
        self.assertEqual(len(calls), 2)

    def test_error_message_never_contains_key(self):
        err = urllib.error.HTTPError("u", 400, "bad", {}, io.BytesIO(b'{"error":"invalid KEYX"}'))
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(RuntimeError) as cm:
                h.synth("Hola", "Orus", "", "KEYX", ["m1"])
        self.assertNotIn("KEYX", str(cm.exception))

    def test_main_writes_files_and_report(self):
        pcm = b"\x00\x00" * 24000
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.dict(os.environ, {"HISTORY_MAP_GEMINI_API_KEY": "K", "TEXT": "Hola", "VOICES": "Charon",
                                             "OUT_DIR": d, "MODELS": "m1"}), \
                mock.patch("urllib.request.urlopen", lambda req, timeout=0: _Ctx(_resp(pcm))), \
                mock.patch("shutil.which", return_value=None):
            self.assertEqual(h.main(), 0)
            rep = json.loads((Path(d) / "report.json").read_text())
            self.assertTrue(rep["voices"]["Charon"]["ok"])
            self.assertAlmostEqual(rep["voices"]["Charon"]["seconds"], 1.0)
            self.assertTrue((Path(d) / "Charon.wav").exists())

    def test_default_model_is_stable_and_style_empty(self):
        self.assertNotIn("preview", h.DEFAULT_MODELS[0])
        self.assertEqual(h.DEFAULT_STYLE, "")

    def test_main_fails_without_key(self):
        with mock.patch.dict(os.environ, {"HISTORY_MAP_GEMINI_API_KEY": "", "TEXT": "Hola"}):
            self.assertEqual(h.main(), 1)


if __name__ == "__main__":
    unittest.main()
