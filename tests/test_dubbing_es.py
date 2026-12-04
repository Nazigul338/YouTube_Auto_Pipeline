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
        self.delivery = {u.id: "warm, sincere" for u in units}
        return {u.id: self.table[u.id] for u in units}

    def shorten(self, unit, slot, cps):
        return self.short.get(unit.id, unit.es[: int(slot * cps)])


class FakeTTS:
    """Символ/14.5 сек узундуктагы тон (ар фраза өз жыштыгында); блоктор/кэш GeminiTTS сыяктуу."""
    name, voice_id, voice_name = "fake", "v", "Fake"

    def __init__(self, cps=14.5):
        self.cps, self.chars_used, self.calls, self.requests = cps, 0, 0, 0
        self.align_stats = [{"block": "r0b0", "lines": 3, "coverage": 1.0}]

    def cached(self, work, u):
        meta = work / "tts" / f"{u.id:04d}.json"
        return meta.exists() and json.loads(meta.read_text())["text"] == u.es

    def estimate_requests(self, work, units):
        return 1 if any(not self.cached(work, u) for u in units) else 0

    def render(self, units, work, delivery=None, qa_model="small"):
        wavs, durs = {}, {}
        todo = [u for u in units if not self.cached(work, u)]
        if todo:
            self.requests += 1
        for u in units:
            wav = work / "tts" / f"{u.id:04d}.wav"
            if u in todo:
                wav.parent.mkdir(parents=True, exist_ok=True)
                d = max(0.4, len(u.es) / self.cps)
                media.ff("-f", "lavfi", "-i", f"sine=f={300 + len(u.es) % 200}:r=44100:d={d:.3f}", str(wav))
                (work / "tts" / f"{u.id:04d}.json").write_text(json.dumps({"text": u.es}))
                self.chars_used += len(u.es)
                self.calls += 1
            wavs[u.id], durs[u.id] = wav, media.duration(wav)
        return wavs, durs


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
            units = {u["id"]: u for u in json.loads((d / "out" / "work" / "units.json").read_text())}
            pl = json.loads((d / "out" / "work" / "placements.json").read_text())
            return [Word(w, p["start"] + 0.1, p["start"] + 0.2) for p in pl for w in units[p["id"]]["es"].split()]
        if Path(path).name == "bg.wav":
            return [Word("leak", 0, 0, 0.9)] * residual
        return words_for(LINES)

    return Services(cfg, translator or FakeTranslator(), tts or FakeTTS(), separator, transcriber, vision=None), state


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
            self.assertIn("АУДИО ӨЛЧӨӨЛӨРҮ", report)
            self.assertIn("[warm, sincere]", report)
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
            long_es = {**ES, 1: "Hola a todos y bienvenidos una vez más a este canal tan especial hoy."}
            tr = FakeTranslator(long_es, short={1: "Hola a todos, bienvenidos otra vez a este canal especial."})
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



class FakeGem:
    """GeminiFree ордуна: TTS — блоктогу ар сапты өзүнчө тон + 0.5 сек тыныштык кылып кайтарат."""

    def __init__(self, drop=()):
        self.calls, self.drop, self.prompts = 0, set(drop), []

    def tts(self, prompt, voice, models):
        import numpy as np
        self.calls += 1
        self.prompts.append(prompt)
        lines = prompt.split("SCRIPT:\n", 1)[1].split("\n")
        rate, parts, self.timeline = 24000, [], []
        t = 0.3
        parts.append(np.zeros(int(0.3 * rate)))
        for ln in lines:
            if ln in self.drop:
                continue
            d = len(ln) / 14.0
            x = np.arange(int(d * rate)) / rate
            parts.append(0.3 * np.sin(2 * np.pi * 200 * x))
            parts.append(np.zeros(int(0.5 * rate)))
            self.timeline.append((ln, t, t + d))
            t += d + 0.5
        pcm = (np.concatenate(parts) * 32767).astype("<i2").tobytes()
        return pcm, rate


class TestGeminiTTS(unittest.TestCase):
    def _asr(self, gem):
        def asr(path, model, lang, vad=True):
            out = []
            for ln, s, e in gem.timeline:
                ws = ln.split()
                step = (e - s) / len(ws)
                out += [Word(w, s + i * step, s + (i + 1) * step) for i, w in enumerate(ws)]
            return out
        return asr

    def units(self):
        us = [Unit(i + 1, s, e, t) for i, (s, e, t) in enumerate(LINES)]
        for u in us:
            u.es = ES[u.id]
        return us

    def test_one_request_per_block_and_cuts_every_line(self):
        from dubbing_es.gemini_tts import GeminiTTS
        with tempfile.TemporaryDirectory() as t:
            gem = FakeGem()
            tts = GeminiTTS(gem=gem, log=lambda m: None)
            tts.asr = self._asr(gem)
            us = self.units()
            wavs, durs = tts.render(us, Path(t), {1: "warm, smiling"})
            self.assertEqual(gem.calls, 1)
            self.assertIn("line 1: warm, smiling", gem.prompts[0])
            self.assertIn("SCRIPT:\nHola y bienvenidos", gem.prompts[0])
            for u in us:
                self.assertAlmostEqual(durs[u.id], len(u.es) / 14.0, delta=0.15)
            self.assertEqual(tts.estimate_requests(Path(t), us), 0)      # баары кэште
            tts.render(us, Path(t))
            self.assertEqual(gem.calls, 1)

    def test_skipped_line_is_reread_alone(self):
        from dubbing_es.gemini_tts import GeminiTTS
        with tempfile.TemporaryDirectory() as t:
            gem = FakeGem(drop={ES[2]})
            tts = GeminiTTS(gem=gem, log=lambda m: None)
            tts.asr = self._asr(gem)
            orig = gem.tts

            def tts_once(prompt, voice, models):       # экинчи жолу окуйт
                r = orig(prompt, voice, models)
                gem.drop = set()
                return r
            gem.tts = tts_once
            tts.render(self.units(), Path(t))
            self.assertEqual(gem.calls, 2)
            self.assertEqual(gem.prompts[1].split("SCRIPT:\n")[1], ES[2])

    def test_paid_model_is_refused(self):
        from dubbing_es.gemini_tts import GeminiTTS
        from dubbing_es.media import DubError
        with self.assertRaises(DubError):
            GeminiTTS(model="gemini-2.5-pro-preview-tts", gem=FakeGem())


class Err429(Exception):
    code = 429

    def __init__(self, qid):
        super().__init__(f"429 RESOURCE_EXHAUSTED {{'quotaId': '{qid}'}}")


class TestGeminiFree(unittest.TestCase):
    def test_daily_quota_stops_without_paid_fallback(self):
        from dubbing_es.gemini_free import GeminiFree, QuotaExhausted
        g = GeminiFree(client=object(), sleep=lambda s: None, log=lambda m: None)
        tried = []

        def fn(model):
            tried.append(model)
            raise Err429("GenerateRequestsPerDayPerProjectPerModel-FreeTier")
        with self.assertRaises(QuotaExhausted):
            g._call(["gemini-3.8-flash-tts"], fn, "TTS")
        self.assertEqual(tried, ["gemini-3.8-flash-tts"])
        self.assertTrue(g.free_tier_seen)

    def test_minute_limit_waits_then_succeeds(self):
        from dubbing_es.gemini_free import GeminiFree
        waits = []
        g = GeminiFree(client=object(), sleep=waits.append, log=lambda m: None)
        n = []

        def fn(model):
            n.append(1)
            if len(n) == 1:
                raise Err429("GenerateRequestsPerMinutePerProjectPerModel-FreeTier")
            return "ok"
        self.assertEqual(g._call(["gemini-3.8-flash"], fn, "текст"), "ok")
        self.assertEqual(len(waits), 1)

    def test_non_whitelisted_model_never_called(self):
        from dubbing_es.gemini_free import GeminiFree
        from dubbing_es.media import DubError
        g = GeminiFree(client=object(), sleep=lambda s: None, log=lambda m: None)
        with self.assertRaises(DubError):
            g._call(["gemini-3.8-pro"], lambda m: self.fail("чакырылбашы керек"), "текст")


class Err503(Exception):
    code = 503


class TestGeminiFreeFallback(unittest.TestCase):
    def test_503_moves_to_next_free_text_model_quickly(self):
        from dubbing_es.gemini_free import GeminiFree
        g = GeminiFree(client=object(), sleep=lambda s: None, log=lambda m: None)
        tried = []

        def fn(model):
            tried.append(model)
            if model == "gemini-3.8-flash":
                raise Err503("unavailable")
            return "ok"
        self.assertEqual(g._call(["gemini-3.8-flash", "gemini-3.5-flash"], fn, "текст"), "ok")
        self.assertEqual(tried, ["gemini-3.8-flash", "gemini-3.8-flash", "gemini-3.5-flash"])


class TestRobustness(unittest.TestCase):
    def test_cache_upload_includes_gemini_wavs(self):
        from dubbing_es.ci import CACHE_FILES
        for rel in ("units.json", "tts/0001.wav", "tts/0001.json"):
            self.assertTrue(CACHE_FILES.match(rel), rel)
        self.assertFalse(CACHE_FILES.match("tts/block_r0b0.wav"))

    def test_all_transient_retries_chain_once_then_clear_error(self):
        from dubbing_es.gemini_free import GeminiFree
        from dubbing_es.media import DubError
        waits = []
        g = GeminiFree(client=object(), sleep=waits.append, log=lambda m: None)
        n = []

        def fn(model):
            n.append(model)
            if len(n) <= 2:
                raise Err503("x")
            return "ok"
        self.assertEqual(g._call(["gemini-3.8-flash"], fn, "текст"), "ok")   # 1 модель: 5 аракетке чейин
        g2 = GeminiFree(client=object(), sleep=waits.append, log=lambda m: None)
        with self.assertRaises(DubError) as cm:
            g2._call(["gemini-3.8-flash", "gemini-3.5-flash"], lambda m: (_ for _ in ()).throw(Err503("x")), "текст")
        self.assertIn("503/504", str(cm.exception))
        self.assertEqual([w for w in waits if w >= 60], [120, 240, 360])

    def test_shorten_many_one_request(self):
        from dubbing_es.translate import GeminiTranslator

        class G:
            requests, calls = {}, 0

            def json(self, prompt, system):
                G.calls += 1
                return {"segments": [{"id": 1, "es": "Corto."}, {"id": 2, "es": "Breve."}]}
        tr = GeminiTranslator(G())
        us = [Unit(1, 0, 1, "a", "largo largo"), Unit(2, 1, 2, "b", "muy largo")]
        self.assertEqual(tr.shorten_many([(us[0], 1.0, 14), (us[1], 1.0, 14)]), {1: "Corto.", 2: "Breve."})
        self.assertEqual(G.calls, 1)

    def test_shorten_unavailable_keeps_translation_and_continues(self):
        from dubbing_es.media import DubError

        class Busy(FakeTranslator):
            def shorten_many(self, items):
                raise DubError("Gemini текст: сервер жүктөлгөн (503/504)")
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            video = make_input(d)
            cfg = DubConfig()
            long_es = {**ES, 1: "Hola a todos y bienvenidos una vez más a este canal tan especial para nosotros."}
            sv, _ = services(d, cfg, Busy(long_es))
            rep = dub(video, d / "out", cfg, sv, log=lambda m: None)
            self.assertIn("checks", rep)                       # токтогон жок, QA чечти
            self.assertTrue(any("кыскартуу жасалган жок" in w for w in rep["warnings"]))


class TestCutsAndGuards(unittest.TestCase):
    def test_suspiciously_long_cut_is_dropped(self):
        from dubbing_es.gemini_tts import drop_suspicious
        us = [Unit(i, 0, 1, "x", "a" * 30) for i in range(1, 6)]
        cuts = {1: (0, 2), 2: (2, 4), 3: (4, 6), 4: (6, 14), 5: (14, 16)}   # 4-фразага коңшунун үнү кирген
        self.assertEqual(sorted(drop_suspicious(us, cuts)), [1, 2, 3, 5])

    def test_over_shortening_rejected(self):
        class Cutter(FakeTranslator):
            def shorten_many(self, items):
                return {u.id: "Hola." for u, _, _ in items}
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            video = make_input(d)
            cfg = DubConfig()
            long_es = {**ES, 1: "Hola a todos y bienvenidos una vez más a este canal tan especial para nosotros."}
            sv, _ = services(d, cfg, Cutter(long_es))
            rep = dub(video, d / "out", cfg, sv, log=lambda m: None)
            self.assertEqual(rep["shortened"], [])
            self.assertTrue(any("ашыкча" in w for w in rep["warnings"]))

    def test_overrides_replace_cached_translation(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            video = make_input(d)
            cfg = DubConfig()
            sv, _ = services(d, cfg)
            rep = dub(video, d / "out", cfg, sv, log=lambda m: None, overrides={"es": {"3": "¡Muchas gracias por vernos!"}})
            self.assertEqual(rep["status"], "READY", rep.get("error"))
            self.assertIn("¡Muchas gracias por vernos!", (d / "out" / "spanish_transcript.txt").read_text())

    def test_duplicate_speech_fails_qa(self):
        from dubbing_es import qa
        units = [Unit(1, 0, 1, "hello there", "hola amigos")]
        pl = [sync.Placement(1, 0, 1, 1.0, 1.0, 0, False)]
        info = {"video": {"codec": "h264", "duration": 5.0}, "audio": {"codec": "aac", "duration": 5.0}}
        cs = qa.check_all(DubConfig(), units, pl, info, 5.0, "hola amigos hola amigos", 0, 2, (1.0, 1.0))
        self.assertEqual(next(c for c in cs if "Кайталанган" in c.name).status, qa.FAIL)


class FakeVision:
    """Gemini көрүүнүн ордуна: ар кадрда ылдыйда субтитр, 3–7 сек аралыгында оң жакта сары белги."""

    def __init__(self):
        self.calls, self.prompts = 0, []

    def vision_json(self, prompt, images, models=None):
        self.calls += 1
        self.prompts.append(prompt)
        if "Spanish-dubbed" in prompt:
            return {"english_found": False, "examples": []}
        return {"frames": [{"i": i, "subtitle": [800, 250, 870, 750],
                            "cards": [{"text": "40 Hours", "box": [120, 720, 220, 880], "bg": "#F5C518",
                                       "fg": "#1A1A1A"}]} for i in range(len(images))]}

    def json(self, prompt, system):
        return {"es": ["40 horas"]}


class TestBurnedText(unittest.TestCase):
    def test_layout_and_events(self):
        from dubbing_es import overlays as ov
        res = {"t": [0.75, 2.25, 3.75, 5.25], "subtitle": [[800, 250, 870, 750]] * 4,
               "cards": [[], [{"text": "30 Tons", "box": [100, 700, 200, 860], "bg": "#F5C518", "fg": "#000000"}],
                         [{"text": "30 tons", "box": [102, 700, 198, 862], "bg": "#F5C518", "fg": "#000000"}], []]}
        self.assertEqual(ov.res_step(res), 1.5)                       # эски кэш (1.5 сек) туура таанылат
        ev = ov.card_events(res)
        self.assertEqual(len(ev), 1)
        self.assertAlmostEqual(ev[0]["start"], 1.5)
        self.assertAlmostEqual(ev[0]["end"], 4.5)
        band = ov.subtitle_band(res)
        self.assertLess(band[0], 800)
        self.assertGreater(band[2], 870)
        ev[0]["es"] = "Treinta toneladas en total"
        lay = ov.layout_cards(ev, 1920, 1080)[0]
        self.assertGreaterEqual(lay["px"][3] - lay["px"][1], int(len(ev[0]["es"]) * lay["fs"] * 0.62))
        self.assertLessEqual(lay["px"][3], 1920)

    def test_burned_text_replaced_end_to_end(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            make_input(d)
            # англисче субтитр жана сары белги сүрөткө «күйгүзүлгөн» видео
            media.ff("-i", str(d / "in.mp4"), "-vf",
                     "drawbox=x=230:y=29:w=51:h=24:color=0xF5C518@1:t=fill:enable='between(t,3,7)',"
                     "drawtext=text='Hello world':fontcolor=white:fontsize=16:x=(w-tw)/2:y=196",
                     "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "copy", str(d / "burned.mp4"))
            cfg = DubConfig()
            sv, _ = services(d, cfg)
            vis = FakeVision()
            sv._vision = vis
            rep = dub(d / "burned.mp4", d / "out", cfg, sv, log=lambda m: None)
            self.assertEqual(rep["status"], "READY", rep.get("error"))
            self.assertEqual(rep["overlays"]["cards"], [("40 Hours", "40 horas")])
            self.assertTrue(any("Gemini көрүү" in c.name and c.status == "PASS" for c in rep["checks"]))
            ass = (d / "out" / "work" / "spanish_burn.ass").read_text()
            self.assertIn("Hola y bienvenidos", ass)
            self.assertIn("40 horas", ass)
            info = media.stream_info(d / "out" / "final_spanish.mp4")
            self.assertEqual(info["video"]["codec"], "h264")
            self.assertLess(abs(info["video"]["duration"] - info["audio"]["duration"]), 0.1)
            # субтитр тилкеси өзгөрдү (бүдөмүк + испанча), белги ордунда бокс бар
            def frame(path, t):
                import subprocess
                raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(path), "-frames:v", "1",
                                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
                return np.frombuffer(raw, np.uint8).reshape(240, 320, 3).astype(int)
            a, b = frame(d / "burned.mp4", 2.0), frame(d / "out" / "final_spanish.mp4", 2.0)
            self.assertGreater(np.abs(a[190:215] - b[190:215]).mean(), 5)
            box = frame(d / "out" / "final_spanish.mp4", 5.0)[26:30, 228:240]          # белгинин бурчу (тексттен тышкары)
            self.assertTrue(np.allclose(box.reshape(-1, 3).mean(0), [245, 197, 24], atol=60))


class TestFrameGaps(unittest.TestCase):
    def test_timestamp_hole_is_filled_so_subtitles_keep_changing(self):
        from dubbing_es import overlays as ov
        from dubbing_es.frames import gaps
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            # 2–6 сек аралыгында кадр жок видео (убакыт белгиси «тешик»)
            media.ff("-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=8", "-vf", "select='not(between(t,2,6))'",
                     "-fps_mode", "passthrough", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(d / "hole.mp4"))
            gp, n = gaps(d / "hole.mp4")
            self.assertTrue(gp and gp[0][1] - gp[0][0] > 3)
            ass = d / "s.ass"
            ass.write_text(ov.build_ass(320, 240, None, [(2.5, 3.5, "Uno"), (4.5, 5.5, "Dos")], []))
            g = ov.filter_graph(320, 240, None, [], [], ass, "25")
            media.ff("-i", str(d / "hole.mp4"), "-filter_complex", g, "-map", "[v]", "-c:v", "libx264", str(d / "o.mp4"))
            gp2, n2 = gaps(d / "o.mp4")
            self.assertEqual(gp2, [])
            self.assertGreaterEqual(n2, 195)


class TestLanguageGuard(unittest.TestCase):
    def test_non_english_audio_stops_before_translation(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            video = make_input(d)
            cfg = DubConfig()
            tr = FakeTranslator()
            sv, _ = services(d, cfg, tr)
            sv.lang_detect = lambda p: ("es", 0.97)
            rep = dub(video, d / "out", cfg, sv, log=lambda m: None)
            self.assertEqual(rep["status"], "FAILED")
            self.assertIn("англисче эмес", rep["error"])
            self.assertEqual(tr.calls, 0)


class TestQuotaSaving(unittest.TestCase):
    def test_budget_per_12_min_video(self):
        from dubbing_es import overlays as ov
        from dubbing_es.gemini_tts import GeminiTTS
        cfg = DubConfig()
        self.assertGreaterEqual(cfg.chunk_units, 91)                     # котормо: 1 суроо
        us = [Unit(i, 0, 1, "x", "y" * 104) for i in range(91)]          # Ana María: 9 452 символ
        self.assertLessEqual(len(GeminiTTS(gem=FakeGem(), log=lambda m: None).blocks(us)), 4)
        frames = int(725 / ov.STEP)
        self.assertLessEqual(-(-frames // ov.BATCH) + 1, 7)             # көрүү: ≤7 суроо (мурун ≈21)
        self.assertEqual(ov.VISION_MODELS[0], "gemini-3.5-flash")       # 3.8 котормого сакталат


class TestMixedQuotaAndOverload(unittest.TestCase):
    def test_one_model_daily_others_overloaded_is_transient_not_quota(self):
        from dubbing_es.gemini_free import GeminiFree, QuotaExhausted
        from dubbing_es.media import DubError
        g = GeminiFree(client=object(), sleep=lambda s: None, log=lambda m: None)
        calls = []

        def fn(model):
            calls.append(model)
            if model == "gemini-3.8-flash":
                raise Err429("GenerateRequestsPerDayPerProjectPerModel-FreeTier")
            if len(calls) < 12:
                raise Err503("busy")
            return "ok"
        self.assertEqual(g._call(["gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.1-flash-lite"], fn, "көрүү"), "ok")
        self.assertEqual(calls.count("gemini-3.8-flash"), 1)          # күнүмдүк бүткөн модель кайра суралбайт

    def test_vision_progress_is_resumed(self):
        from dubbing_es import overlays as ov
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            frames = []
            for k in range(10):
                p = d / f"f{k}.jpg"
                p.write_bytes(b"x")
                frames.append((k * 3.0, p))

            class Flaky(FakeVision):
                n = 0

                def vision_json(self, prompt, images, models=None):
                    Flaky.n += 1
                    if Flaky.n == 3:                     # алдын ала + 1-топ өттү, 2-топто сервер жүктөлдү
                        raise DubError("сервер жүктөлгөн (503/504)")
                    return super().vision_json(prompt, images, models)
            from dubbing_es.media import DubError
            part = d / "partial.json"
            v = Flaky()
            with self.assertRaises(DubError):
                ov.analyze(v, frames, lambda m: None, batch=4, partial=part)   # 4 кадр талданып, токтоду
            v2 = FakeVision()
            res = ov.analyze(v2, frames, lambda m: None, batch=4, partial=part)
            self.assertEqual(res["done"], 10)
            self.assertEqual(v2.calls, 2)                                      # калган 6 кадр гана (2 топ)


class TestCardOverlap(unittest.TestCase):
    def test_consecutive_cards_in_same_place_never_overlap_and_fragments_merge(self):
        from dubbing_es import overlays as ov
        box = [650, 30, 740, 360]
        t = [i * 3.0 + 1.5 for i in range(8)]
        cards = [[{"text": "Grid Searches", "box": box}], [{"text": "Grid Searches", "box": box}],
                 [{"text": "Molecular Scrutiny", "box": box}], [{"text": "Molecular Scrutiny", "box": box}],
                 [{"text": "ned Tent", "box": box}], [{"text": "Abandoned Tent", "box": box}],
                 [{"text": "Abandoned Tent", "box": box}], []]
        res = {"t": t, "subtitle": [None] * 8, "cards": cards}
        ev = ov.card_events(res)
        self.assertEqual([e["text"] for e in ev], ["Grid Searches", "Molecular Scrutiny", "Abandoned Tent"])
        for e in ev:
            e["es"] = e["text"]
        lay = ov.layout_cards(ev, 1920, 1080)
        self.assertEqual(ov.overlapping_cards(lay), [])


class TestVerifyIgnoresSceneText(unittest.TestCase):
    def test_scene_signs_do_not_fail_but_overlay_does(self):
        from dubbing_es import overlays as ov
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            make_input(d)

            class V:
                last_model = "gemini-3.5-flash"

                def __init__(self, ans):
                    self.ans = ans

                def vision_json(self, prompt, images, models=None):
                    return self.ans
            r = ov.verify(V({"overlay_english": [], "scene_english": ["POLICE", "RESTAURANT LOUNGE"]}),
                          d / "in.mp4", [1.0, 2.0], d)
            self.assertFalse(r["english_found"])
            self.assertEqual(r["scene"], ["POLICE", "RESTAURANT LOUNGE"])
            r2 = ov.verify(V({"overlay_english": ["The Giant Brain"], "scene_english": []}), d / "in.mp4", [1.0], d)
            self.assertTrue(r2["english_found"])
            self.assertEqual(r2["model"], "gemini-3.5-flash")


class TestJsonRobust(unittest.TestCase):
    def test_extra_text_after_json_is_ignored(self):
        from dubbing_es.gemini_free import parse_json
        self.assertEqual(parse_json('{"frames": [1]} trailing {"x": 2}'), {"frames": [1]})
        self.assertEqual(parse_json('```json\n[{"i": 0}]\n``` more'), [{"i": 0}])

    def test_broken_json_retries_next_model(self):
        from dubbing_es.gemini_free import BadOutput, GeminiFree
        g = GeminiFree(client=object(), sleep=lambda s: None, log=lambda m: None)
        seen = []

        def fn(model):
            seen.append(model)
            if model == "gemini-3.1-flash-lite":
                raise BadOutput("JSON бузук")
            return "ok"
        self.assertEqual(g._call(["gemini-3.1-flash-lite", "gemini-3.5-flash"], fn, "көрүү"), "ok")
        self.assertEqual(seen[-1], "gemini-3.5-flash")


class TestMissedCards(unittest.TestCase):
    def test_card_missed_by_sampling_is_found_by_color_scan(self):
        from dubbing_es import overlays as ov
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            # 12 сек видео: навигатор түстөгү белги 1–3 сек жана 7–9 сек (экинчиси Gemini'ге көрүнгөн эмес)
            media.ff("-f", "lavfi", "-i", "color=c=0x808080:s=320x180:r=25:d=12", "-vf",
                     "drawbox=x=20:y=110:w=100:h=25:color=0x1E2A44@1:t=fill:enable='between(t,1,3)+between(t,7,9)'",
                     "-c:v", "libx264", "-pix_fmt", "yuv420p", str(d / "v.mp4"))
            known = [{"text": "The Giant Brain", "box": [611, 62, 750, 375], "bg": "#1E2A44", "fg": "#FFFFFF",
                      "t0": 1.5, "t1": 2.5, "start": 1.5, "end": 2.5}]

            class V:
                calls = 0

                def vision_json(self, prompt, images, models=None):
                    V.calls += 1
                    return {"frames": [{"i": i, "cards": [{"text": "Diagnostic warning", "box": [611, 62, 750, 375],
                                                           "bg": "#1E2A44", "fg": "#FFFFFF"}]} for i in range(len(images))]}
            extra = ov.find_missed_cards(d / "v.mp4", known, d, V(), log=lambda m: None)
            self.assertEqual(V.calls, 1)
            self.assertEqual([e["text"] for e in extra], ["Diagnostic warning"])
            self.assertTrue(6.0 <= extra[0]["start"] <= 7.5 and 8.5 <= extra[0]["end"] <= 10.0)
            self.assertLessEqual(known[0]["start"], 1.05)                 # бар белги чыныгы көрүнүшүнө кеңейди
            self.assertGreaterEqual(known[0]["end"], 2.95)

    def test_card_appearing_earlier_than_sampled_is_extended(self):
        from dubbing_es import overlays as ov
        ev = [{"text": "Power surge", "box": [663, 37, 748, 241], "bg": "#1a3250", "start": 363.0, "end": 378.0},
              {"text": "Diagnostic warning", "box": [663, 37, 748, 325], "bg": "#1a3250", "start": 381.0, "end": 393.0}]
        runs = [{"box": [663, 37, 748, 241], "rgb": (26, 50, 80), "a": 362.0, "b": 378.0},
                {"box": [663, 37, 748, 241], "rgb": (26, 50, 80), "a": 379.0, "b": 394.0}]
        self.assertEqual(ov.extend_to_presence(ev, runs), [])
        self.assertEqual((ev[1]["start"], ev[1]["end"]), (379.0, 394.0))
        self.assertEqual(ev[0]["start"], 362.0)


class TestSplitOnOverload(unittest.TestCase):
    def test_big_chunk_is_split_when_server_overloaded(self):
        from dubbing_es.media import DubError
        from dubbing_es.translate import GeminiTranslator
        sizes = []

        class G:
            requests = {}

            def json(self, prompt, system):
                segs = json.loads(prompt.split("Translate these segments:\n", 1)[1])["segments"]
                sizes.append(len(segs))
                if len(segs) > 25:
                    raise DubError("Gemini текст: сервер жүктөлгөн (503/504), кийинчерээк кайра иштетиңиз")
                return {"segments": [{"id": s["id"], "es": "es " + s["en"]} for s in segs]}
        us = [Unit(i + 1, i * 3.0, i * 3.0 + 2, f"line {i}") for i in range(88)]
        out = GeminiTranslator(G()).translate(us, chunk=100, log=lambda m: None)
        self.assertEqual(len(out), 88)
        self.assertEqual(sizes[0], 88)
        self.assertEqual(sizes, [88, 44, 22, 22, 44, 22, 22])   # 503 → экиге бөлүнүп кайра


class TestGeminiTranslator(unittest.TestCase):
    def test_json_and_delivery(self):
        from dubbing_es.translate import GeminiTranslator

        class G:
            requests = {}

            def json(self, prompt, system):
                self.prompt = prompt
                return {"segments": [{"id": i, "es": ES[i], "delivery": "tense, quiet"} for i in (1, 2, 3)]}
        g = G()
        tr = GeminiTranslator(g)
        us = [Unit(i + 1, s, e, t) for i, (s, e, t) in enumerate(LINES)]
        self.assertEqual(tr.translate(us, log=lambda m: None), ES)
        self.assertEqual(tr.delivery[2], "tense, quiet")
        self.assertIn("FULL ENGLISH TRANSCRIPT", g.prompt)


if __name__ == "__main__":
    unittest.main()
