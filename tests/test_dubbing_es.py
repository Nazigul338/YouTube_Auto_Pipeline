"""EN → ES дубляж: бирдик тесттери + жалган API менен толук жол (чыныгы FFmpeg)."""
import json
import tempfile
import unittest
from pathlib import Path

from dubbing_es import asr, media, subs, sync
from dubbing_es.asr import Unit, Word
from dubbing_es.config import DubConfig
from dubbing_es.pipeline import Services, dub
from dubbing_es.translate import ClaudeTranslator

LINES = [(1.0, 3.6, "Hello and welcome back to the channel."),
         (4.4, 7.4, "Today I will tell you a story about courage."),
         (8.6, 10.6, "Thank you for watching!")]
ES = {1: "Hola y bienvenidos de nuevo al canal.",
      2: "Hoy les voy a contar una historia sobre el valor.",
      3: "¡Gracias por vernos!"}


def words_for(lines):
    out = []
    for s, e, text in lines:
        ws = text.split()
        step = (e - s) / len(ws)
        out += [Word(w, s + i * step, s + (i + 1) * step - 0.05) for i, w in enumerate(ws)]
    return out


class FakeTranslator:
    name, model = "fake", "fake"

    def __init__(self, table=ES, short=None):
        self.table, self.short, self.usage, self.calls = table, short or {}, {}, 0

    def translate(self, units, chunk, cps, log):
        self.calls += 1
        return {u.id: self.table[u.id] for u in units}

    def shorten(self, unit, slot, cps):
        return self.short.get(unit.id, unit.es[: int(slot * cps)])


class FakeTTS:
    """Символ/14.5 сек узундуктагы тон (ар фраза өз жыштыгында) — mp3."""
    name, voice_id, voice_name = "fake", "v", "Fake"

    def __init__(self, cps=14.5):
        self.cps, self.chars_used, self.calls = cps, 0, 0

    def speak(self, text, out, prev="", nxt="", speed=1.0):
        out.parent.mkdir(parents=True, exist_ok=True)
        meta = out.with_suffix(".json")
        if out.exists() and meta.exists() and json.loads(meta.read_text())["text"] == text:
            return out
        d = max(0.4, len(text) / self.cps)
        media.ff("-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=0.2", "-f", "lavfi",
                 "-i", f"sine=f={300 + len(text) % 200}:r=44100:d={d:.3f}", "-filter_complex",
                 "[0][1][0]concat=n=3:v=0:a=1", "-c:a", "libmp3lame", str(out))
        meta.write_text(json.dumps({"text": text}))
        self.chars_used += len(text)
        self.calls += 1
        return out

    def credits(self):
        return 100, 10000


def make_input(d: Path, total=12.0):
    """Видео + «сүйлөө» (тон) + музыка; vocals/background өзүнчө файлдар (жалган Demucs үчүн)."""
    parts = "+".join(f"between(t,{s},{e})*0.3*sin(2*PI*180*t)" for s, e, _ in LINES)
    media.ff("-f", "lavfi", "-i", f"aevalsrc='{parts}':s=44100:d={total}", "-ac", "2", str(d / "voc.wav"))
    media.ff("-f", "lavfi", "-i", f"sine=f=440:r=44100:d={total}", "-af", "volume=0.05", "-ac", "2", str(d / "bg.wav"))
    media.ff("-f", "lavfi", "-i", f"testsrc2=s=320x240:r=25:d={total}", "-i", str(d / "voc.wav"), "-i", str(d / "bg.wav"),
             "-filter_complex", "[1:a][2:a]amix=inputs=2:normalize=0[a]", "-map", "0:v", "-map", "[a]",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-t", str(total), str(d / "in.mp4"))
    return d / "in.mp4"


def services(d: Path, cfg, translator=None, tts=None, residual=0):
    state = {}

    def separator(audio, out_dir, log):
        return d / "voc.wav", d / "bg.wav"

    def transcriber(path, model, lang, vad=True):
        if lang == "es":
            units = json.loads((d / "out" / "work" / "units.json").read_text())
            return [Word(w, 0, 0) for u in units for w in u["es"].split()]
        if Path(path).name == "bg.wav":
            return [Word("leak", 0, 0, 0.9)] * residual
        return words_for(LINES)

    return Services(cfg, translator or FakeTranslator(), tts or FakeTTS(), separator, transcriber), state


class TestUnits(unittest.TestCase):
    def test_build_units_splits_on_pause_and_sentence(self):
        u = asr.build_units(words_for(LINES))
        self.assertEqual([x.en for x in u], [t for _, _, t in LINES])
        self.assertAlmostEqual(u[0].start, 1.0)

    def test_long_unit_is_split(self):
        ws = [Word(f"w{i},", i * 0.5, i * 0.5 + 0.45) for i in range(40)]
        self.assertTrue(all(x.dur <= 14.5 for x in asr.build_units(ws)))


class TestSync(unittest.TestCase):
    def setUp(self):
        self.cfg = DubConfig()
        self.units = [Unit(i + 1, s, e, t) for i, (s, e, t) in enumerate(LINES)]

    def test_no_overlap_and_tempo_limits(self):
        durs = {1: 4.5, 2: 2.0, 3: 1.0}           # 1-фраза орунга сыйбайт
        pl = sync.place(self.units, durs, 12.0, self.cfg)
        for a, b in zip(pl, pl[1:]):
            self.assertLessEqual(a.end + self.cfg.gap - 1e-6, b.start)
        self.assertTrue(pl[0].overflow)
        self.assertLessEqual(max(p.tempo for p in pl), self.cfg.hard_tempo)

    def test_fits_without_tempo(self):
        pl = sync.place(self.units, {1: 2.0, 2: 2.0, 3: 1.0}, 12.0, self.cfg)
        self.assertTrue(all(p.tempo == 1.0 and not p.overflow for p in pl))
        self.assertAlmostEqual(pl[0].start, 1.0 - self.cfg.lead)

    def test_last_unit_stays_inside_video(self):
        pl = sync.place(self.units, {1: 2.0, 2: 2.0, 3: 3.0}, 11.0, self.cfg)
        self.assertLessEqual(pl[-1].end, 11.0)

    def test_atempo_chain(self):
        self.assertEqual(sync.atempo_chain(1.1), "atempo=1.10000")
        self.assertIn("atempo=2.0", sync.atempo_chain(3.0))


class TestSubs(unittest.TestCase):
    def test_srt_format_and_split(self):
        long = "Esta es una frase bastante larga, con varias partes, que no cabe en un solo subtítulo de dos líneas."
        srt = subs.build_srt([(0.5, 2.0, "Hola."), (2.5, 8.0, long)])
        self.assertIn("1\n00:00:00,500 --> 00:00:02,000\nHola.", srt)
        cues = [c for c in srt.strip().split("\n\n")]
        self.assertGreaterEqual(len(cues), 3)
        for c in cues:
            for line in c.split("\n")[2:]:
                self.assertLessEqual(len(line), 46)

    def test_ts(self):
        self.assertEqual(subs.ts(3725.4567), "01:02:05,457")


class FakeMsg:
    def __init__(self, text):
        self.content = [type("B", (), {"type": "text", "text": text})()]
        self.stop_reason, self.usage = "end_turn", None


class FakeClient:
    def __init__(self, replies):
        self.replies, self.sent = list(replies), []
        self.beta = type("Beta", (), {})()
        self.beta.messages = self

    def create(self, **kw):
        self.sent.append(kw)
        return FakeMsg(self.replies.pop(0))


class TestTranslator(unittest.TestCase):
    def test_retries_missing_ids(self):
        units = [Unit(i + 1, s, e, t) for i, (s, e, t) in enumerate(LINES)]
        c = FakeClient(['{"segments":[{"id":1,"es":"Hola."},{"id":2,"es":"Hoy."}]}',
                        'ок: {"segments":[{"id":3,"es":"¡Gracias!"}]}'])
        out = ClaudeTranslator(client=c).translate(units, log=lambda m: None)
        self.assertEqual(out, {1: "Hola.", 2: "Hoy.", 3: "¡Gracias!"})
        self.assertEqual(c.sent[0]["model"], "claude-opus-5-5")
        self.assertIn("FULL ENGLISH TRANSCRIPT", c.sent[0]["system"][1]["text"])
        self.assertIn('"id": 3', c.sent[1]["messages"][0]["content"])

    def test_missing_key_is_clear_error(self):
        import os
        from dubbing_es.media import DubError
        old = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            with self.assertRaises(DubError):
                ClaudeTranslator()
        finally:
            if old:
                os.environ["ANTHROPIC_API_KEY"] = old


class TestEndToEnd(unittest.TestCase):
    def test_full_dub_with_fakes(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            video = make_input(d)
            cfg = DubConfig()
            sv, _ = services(d, cfg)
            rep = dub(video, d / "out", cfg, sv, log=lambda m: None)
            self.assertEqual(rep["status"], "READY", rep.get("error"))
            for f in ("final_spanish.mp4", "spanish_subtitles.srt", "spanish_transcript.txt", "dubbing_report.txt"):
                self.assertTrue((d / "out" / f).exists(), f)
            info = media.stream_info(d / "out" / "final_spanish.mp4")
            self.assertEqual((info["video"]["codec"], info["audio"]["codec"]), ("h264", "aac"))
            self.assertLess(abs(info["video"]["duration"] - info["audio"]["duration"]), 0.1)
            self.assertIn("¡Gracias por vernos!", (d / "out" / "spanish_transcript.txt").read_text())
            report = (d / "out" / "dubbing_report.txt").read_text()
            self.assertIn("ДАЯР (READY)", report)
            self.assertNotIn("[FAIL]", report)
            # кайра иштетүү: котормо жана TTS кэштен (кредит кайра коротулбайт)
            tr, tts = FakeTranslator(), FakeTTS()
            sv2, _ = services(d, cfg, tr, tts)
            self.assertEqual(dub(video, d / "out", cfg, sv2, log=lambda m: None)["status"], "READY")
            self.assertEqual((tr.calls, tts.calls), (0, 0))

    def test_overflow_is_shortened_not_dropped(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            video = make_input(d)
            cfg = DubConfig()
            long_es = {**ES, 1: "Hola a todos y bienvenidos una vez más a este canal tan especial para nosotros."}
            tr = FakeTranslator(long_es, short={1: "Hola y bienvenidos otra vez al canal."})
            sv, _ = services(d, cfg, tr)
            rep = dub(video, d / "out", cfg, sv, log=lambda m: None)
            self.assertEqual(rep["status"], "READY", rep.get("error"))
            self.assertEqual(rep["shortened"][0]["id"], 1)

    def test_residual_english_blocks_export(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            video = make_input(d)
            cfg = DubConfig()
            sv, _ = services(d, cfg, residual=10)
            rep = dub(video, d / "out", cfg, sv, log=lambda m: None)
            self.assertEqual(rep["status"], "FAILED")
            self.assertFalse((d / "out" / "final_spanish.mp4").exists())
            self.assertIn("ДАЯР ЭМЕС", (d / "out" / "dubbing_report.txt").read_text())

    def test_not_enough_credits_stops_before_tts(self):
        class Poor(FakeTTS):
            def credits(self):
                return 9990, 10000
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            video = make_input(d)
            cfg = DubConfig()
            tts = Poor()
            sv, _ = services(d, cfg, tts=tts)
            rep = dub(video, d / "out", cfg, sv, log=lambda m: None)
            self.assertIn("кредити жетишсиз", rep["error"])
            self.assertEqual(tts.calls, 0)


if __name__ == "__main__":
    unittest.main()
