import json
import os
import shutil
import subprocess
import tempfile
import unittest
import wave

from poultry_ig_agent import niche, video
from poultry_ig_agent.tests.helpers import shots

HAVE = shutil.which("ffmpeg") and shutil.which("ffprobe")


class FakeVeo:
    def __init__(self): self.prompts = []
    def generate(self, prompt, seconds, out):
        self.prompts.append(prompt)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc=s=720x1280:d={seconds}:r=24", "-pix_fmt", "yuv420p", out], check=True)
        return out


class FakeTTS:
    def synth(self, text, out, secs=12):
        with wave.open(out, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
            w.writeframes(b"\x10\x02" * 24000 * secs)
        return out


def probe(path):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", path], capture_output=True, text=True).stdout
    return json.loads(o)["streams"]


class Pure(unittest.TestCase):
    def test_srt(self):
        s = video.srt("Бир эки үч. Төрт беш алты жети.", 7)
        self.assertIn("00:00:00,000 -->", s); self.assertEqual(s.count("-->"), 2)

    def test_real_missing_never_silently_ai(self):
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "real"))
        post = {"content_type": "education", "shots": shots(3, "real")}
        _, missing = video.resolve_shots(post, d)
        self.assertEqual(missing, [1, 2, 3])
        s2, m2 = video.resolve_shots(post, d, allow_ai_fallback=True)
        self.assertEqual(m2, []); self.assertTrue(all(x["source"] == "ai" for x in s2))

    def test_real_farm_never_ai_even_with_fallback(self):
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "real"))
        _, missing = video.resolve_shots({"content_type": "real_farm", "shots": shots(2)}, d, allow_ai_fallback=True)
        self.assertEqual(missing, [1, 2])

    def test_user_footage_assigned(self):
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "real"))
        for n in ("a.mp4", "b.jpg"):
            open(os.path.join(d, "real", n), "w").close()
        out, missing = video.resolve_shots({"content_type": "real_farm", "shots": shots(2)}, d)
        self.assertEqual(missing, []); self.assertTrue(out[0]["file"].endswith("a.mp4"))


@unittest.skipUnless(HAVE, "ffmpeg жок")
class Build(unittest.TestCase):
    def test_full_reel_ai_and_real(self):
        assets = tempfile.mkdtemp(); os.makedirs(os.path.join(assets, "real")); os.makedirs(os.path.join(assets, "music"))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=green:s=640x480:d=2", "-pix_fmt", "yuv420p", os.path.join(assets, "real", "farm.mp4")], check=True)
        sh = shots(4); sh[1]["source"] = "real"
        post = {"lang": "ky", "content_type": "education", "voiceover": "Таң атты ферма ойгонду жумуртка чогулду", "shots": sh}
        out = tempfile.mkdtemp(); veo = FakeVeo()
        res = video.build(post, out, veo, FakeTTS(), assets, niche=niche.get("poultry"))
        self.assertEqual(res["status"], "ready", res)
        self.assertEqual(res["ai_shots"], 3)
        self.assertEqual(len(veo.prompts), 3)                       # реал кадр үчүн Veo чакырылган жок
        self.assertIn("Kyrgyzstan", veo.prompts[0])                 # style bible шайкештик үчүн
        st = probe(os.path.join(out, "final.mp4"))
        v = [s for s in st if s["codec_type"] == "video"][0]
        self.assertEqual((v["width"], v["height"]), (1080, 1920))   # 9:16
        self.assertTrue(any(s["codec_type"] == "audio" for s in st))
        self.assertGreaterEqual(video.duration(os.path.join(out, "final.mp4")), 12)   # диктор (12с) кесилген жок

    def test_needs_footage_no_video_built(self):
        assets = tempfile.mkdtemp(); os.makedirs(os.path.join(assets, "real"))
        out = tempfile.mkdtemp()
        r = video.build({"lang": "ky", "content_type": "real_farm", "voiceover": "x", "shots": shots(3)}, out, FakeVeo(), FakeTTS(), assets)
        self.assertEqual(r["status"], "needs_footage")
        self.assertFalse(os.path.exists(os.path.join(out, "final.mp4")))

    def test_provider_failure_logged_not_crash(self):
        class Bad:
            def generate(self, *a): raise video.VideoError("veo ката")
        assets = tempfile.mkdtemp(); os.makedirs(os.path.join(assets, "real"))
        r = video.build({"lang": "ky", "content_type": "viral", "voiceover": "x", "shots": shots(3)}, tempfile.mkdtemp(), Bad(), FakeTTS(), assets)
        self.assertEqual(r["status"], "failed")


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAVE, "ffmpeg жок")
class Onscreen(unittest.TestCase):
    def test_lines_rendered_separately(self):
        d = tempfile.mkdtemp(); src = os.path.join(d, "s.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=720x1280:d=1", "-pix_fmt", "yuv420p", src], check=True)
        video.normalize(src, 1, os.path.join(d, "o.mp4"), "1-ката: Температураны туура эмес жөндөө", "", d)
        files = sorted(f for f in os.listdir(d) if f.startswith("t_"))
        self.assertGreaterEqual(len(files), 2)                           # узун текст → бир нече сап, ар сап өзүнчө drawtext
        self.assertFalse(any("\n" in open(os.path.join(d, f), encoding="utf-8").read() for f in files))


class StaleStock(unittest.TestCase):
    def test_previous_stock_shot_never_becomes_ai(self):
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "real"))
        post = {"content_type": "education", "shots": [{"n": 1, "duration": 4, "source": "stock", "visual": "chicks", "file": "/old/x.mp4"}]}
        out, missing = video.resolve_shots(post, d)
        self.assertEqual(missing, [1]); self.assertEqual(out[0]["source"], "real"); self.assertNotIn("file", out[0])


@unittest.skipUnless(HAVE, "ffmpeg жок")
class EmojiStrip(unittest.TestCase):
    def test_unsupported_emoji_removed_supported_symbols_kept(self):
        d = tempfile.mkdtemp(); src = os.path.join(d, "s.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=720x1280:d=1", "-pix_fmt", "yuv420p", src], check=True)
        video.normalize(src, 1, os.path.join(d, "o.mp4"), "Жумуртка азайдыбы? 🥚 👇 → ✓", "", d)
        txt = " ".join(open(os.path.join(d, f), encoding="utf-8").read() for f in sorted(os.listdir(d)) if f.startswith("t_"))
        self.assertNotIn("🥚", txt); self.assertNotIn("👇", txt)
        self.assertIn("→", txt); self.assertIn("✓", txt)


@unittest.skipUnless(HAVE, "ffmpeg жок")
class UpperWrap(unittest.TestCase):
    def test_uppercase_wrapped_shorter(self):
        d = tempfile.mkdtemp(); src = os.path.join(d, "s.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=720x1280:d=1", "-pix_fmt", "yuv420p", src], check=True)
        video.normalize(src, 1, os.path.join(d, "o.mp4"), "СЕБЕП №5 · ЖАШ ЖАНА ДЕН СООЛУК", "", d)
        lines = [open(os.path.join(d, f), encoding="utf-8").read() for f in sorted(os.listdir(d)) if f.startswith("t_")]
        self.assertTrue(all(len(l) <= 18 for l in lines)); self.assertGreaterEqual(len(lines), 2)


@unittest.skipUnless(HAVE, "ffmpeg жок")
class PhotoStory(unittest.TestCase):
    def _img(self, d, name="p.png"):
        from PIL import Image
        p = os.path.join(d, name); Image.new("RGB", (941, 1672), (180, 120, 60)).save(p); return p

    def test_kenburns_clip_is_vertical_and_timed(self):
        d = tempfile.mkdtemp(); img = self._img(d)
        out = video.normalize(img, 2.0, os.path.join(d, "o.mp4"), "Себеп 1: Кальций аз", "", d, motion="in", fade=0.3)
        v = [s for s in probe(out) if s["codec_type"] == "video"][0]
        self.assertEqual((v["width"], v["height"]), (1080, 1920))
        self.assertAlmostEqual(video.duration(out), 2.0, delta=0.15)

    def test_photo_source_resolved_and_not_stock(self):
        d = tempfile.mkdtemp(); img = self._img(d)
        shots, missing = video.resolve_shots({"content_type": "education", "shots": [
            {"n": 1, "source": "photo", "file": img, "duration": 3}, {"n": 2, "source": "photo", "file": "/nope.png"}]},
            tempfile.mkdtemp())
        self.assertEqual(missing, [2]); self.assertEqual(shots[0]["file"], img)

    def test_fit_shrinks_long_plan(self):
        sh = [{"n": i, "duration": 4} for i in range(10)]          # 40с план, үн 20с
        video.fit_durations(sh, 20)
        self.assertAlmostEqual(sum(s["duration"] for s in sh), 20.5, delta=0.3)

    def test_voice_tempo_and_photo_build(self):
        d = tempfile.mkdtemp(); assets = tempfile.mkdtemp(); os.makedirs(os.path.join(assets, "real"))
        imgs = [self._img(d, f"i{k}.png") for k in range(3)]
        post = {"lang": "ky", "content_type": "education", "voiceover": "x", "voice_tempo": 1.1, "fade": 0.25,
                "shots": [{"n": k + 1, "source": "photo", "file": p, "duration": 4, "visual": "-", "motion": m, "onscreen": "Т"}
                          for k, (p, m) in enumerate(zip(imgs, ("in", "left", "out")))]}
        r = video.build(post, os.path.join(d, "out"), FakeVeo(), FakeTTS(), assets)
        self.assertEqual(r["status"], "ready", r)
        self.assertAlmostEqual(video.duration(r["path"]), 12 / 1.1 + 0.5, delta=0.6)   # 12с үн 1.1x тезирээк


@unittest.skipUnless(HAVE, "ffmpeg жок")
class Music(unittest.TestCase):
    def test_generated_music_unique_per_video_and_licensed(self):
        from poultry_ig_agent import music_gen
        a, b = music_gen.plan("Instagram_Reels_03"), music_gen.plan("Instagram_Reels_04")
        self.assertNotEqual((a["key"], a["bpm"], a["progression"]), (b["key"], b["bpm"], b["progression"]))
        d = tempfile.mkdtemp(); info = music_gen.generate(os.path.join(d, "m.wav"), 3, "x")
        self.assertEqual(info["source"], "generated"); self.assertIn("own composition", info["license"])
        self.assertAlmostEqual(video.duration(os.path.join(d, "m.wav")), 3, delta=0.1)

    def test_build_records_music(self):
        assets = tempfile.mkdtemp(); os.makedirs(os.path.join(assets, "real"))
        r = video.build({"id": "t1", "lang": "ky", "content_type": "education", "voiceover": "x", "shots": shots(3)},
                        tempfile.mkdtemp(), FakeVeo(), FakeTTS(), assets)
        self.assertEqual(r["status"], "ready", r)
        self.assertEqual(r["music"]["source"], "generated")

    def test_music_off(self):
        assets = tempfile.mkdtemp(); os.makedirs(os.path.join(assets, "real"))
        r = video.build({"lang": "ky", "content_type": "education", "voiceover": "x", "shots": shots(3), "music": "none"},
                        tempfile.mkdtemp(), FakeVeo(), FakeTTS(), assets)
        self.assertIsNone(r["music"])


@unittest.skipUnless(HAVE, "ffmpeg жок")
class CardLayout(unittest.TestCase):
    def test_card_small_image_with_text_and_fade(self):
        from PIL import Image
        d = tempfile.mkdtemp(); img = os.path.join(d, "p.png"); Image.new("RGB", (330, 225), (150, 90, 40)).save(img)
        out = video.normalize(img, 2.0, os.path.join(d, "o.mp4"), "3. Мите курттар: бит жана кене", "", d,
                              motion="card", fade=0.2, text_style="yellow")
        v = [s for s in probe(out) if s["codec_type"] == "video"][0]
        self.assertEqual((v["width"], v["height"]), (1080, 1920))
        self.assertAlmostEqual(video.duration(out), 2.0, delta=0.15)
        self.assertFalse([f for f in os.listdir(d) if f.endswith(".card.mp4")])


class AlignParagraphsTest(unittest.TestCase):
    def test_shots_start_with_their_paragraph(self):
        import subprocess, tempfile
        from poultry_ig_agent import video
        with tempfile.TemporaryDirectory() as d:
            wav = os.path.join(d, "v.wav")
            # 2 сек үн, 1 сек тыным, 3 сек үн, 0.2 сек кыска тыным, 1 сек үн, 1 сек тыным, 2 сек үн
            f = ("sine=f=300:d=2[a];anullsrc=r=24000:cl=mono,atrim=0:1[s1];sine=f=300:d=3[b];"
                 "anullsrc=r=24000:cl=mono,atrim=0:0.2[s2];sine=f=300:d=1[c];anullsrc=r=24000:cl=mono,atrim=0:1[s3];"
                 "sine=f=300:d=2[e];[a][s1][b][s2][c][s3][e]concat=n=7:v=0:a=1,aresample=24000")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-filter_complex", f, "-ac", "1", wav], check=True)
            shots = [{"n": 1, "seg": 0}, {"n": 2, "seg": 1}, {"n": 3, "seg": 1}, {"n": 4, "seg": 2}]
            vlen = video.duration(wav)
            self.assertTrue(video.align_to_paragraphs(shots, wav, vlen))
            starts = [0.0]
            for s in shots[:-1]:
                starts.append(starts[-1] + s["duration"])
            self.assertAlmostEqual(starts[1], 2.5, delta=0.15)     # 2-абзац 1 сек тыныгуунун ортосунда
            self.assertAlmostEqual(starts[3], 7.7, delta=0.15)     # кыска (0.2) тыным чек эмес
            self.assertFalse(video.align_to_paragraphs([{"n": 1}], wav, vlen))


class AlignExpectedTest(unittest.TestCase):
    def test_long_pause_inside_paragraph_is_not_a_break(self):
        import subprocess, tempfile
        from poultry_ig_agent import video
        with tempfile.TemporaryDirectory() as d:
            wav = os.path.join(d, "v.wav")
            # абзац1: 4 сек | 0.6 тыным | абзац2: 2 сек + 1.2 (сүйлөм ичиндеги узун тыным) + 2 сек
            f = ("sine=f=300:d=4[a];anullsrc=r=24000:cl=mono,atrim=0:0.6[s1];sine=f=300:d=2[b];"
                 "anullsrc=r=24000:cl=mono,atrim=0:1.2[s2];sine=f=300:d=2[c];[a][s1][b][s2][c]concat=n=5:v=0:a=1")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-filter_complex", f, "-ac", "1", "-ar", "24000", wav], check=True)
            shots = [{"n": 1, "seg": 0, "words": 10}, {"n": 2, "seg": 1, "words": 10}]
            self.assertTrue(video.align_to_paragraphs(shots, wav, video.duration(wav)))
            self.assertAlmostEqual(shots[0]["duration"], 4.3, delta=0.2)


class PerParagraphTTSTest(unittest.TestCase):
    def test_exact_paragraph_lengths(self):
        import subprocess, tempfile
        from poultry_ig_agent import video

        class FakeTTS:
            def synth(self, text, out):
                d = len(text.split()) * 0.5
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f=200:d={d}", "-ar", "24000", out], check=True)
                return out
        with tempfile.TemporaryDirectory() as w:
            v, lens = video.synth_paragraphs(FakeTTS(), "бир эки\n\nүч төрт беш алты", w, gap=0.4, pause=0)
            self.assertEqual(len(lens), 2)
            self.assertAlmostEqual(lens[0], 1.4, delta=0.1)
            self.assertAlmostEqual(lens[1], 2.05, delta=0.1)
            self.assertAlmostEqual(video.duration(v), sum(lens), delta=0.1)


class ParagraphQuotaTest(unittest.TestCase):
    def test_no_consistency_retries_and_429_retry(self):
        import subprocess, tempfile
        from unittest import mock
        from poultry_ig_agent import video

        class Inner:
            calls = 0; last_model = "m"
            def synth(self, text, out):
                Inner.calls += 1
                if Inner.calls == 2:
                    raise video.VideoError("TTS квотасы бүттү (эртең кайра аракет кылыңыз). 429")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=1", "-ar", "24000", out], check=True)

        class Wrap:                      # ConsistentTTS сыяктуу: ref_path, report, tol, tts
            tts = Inner(); ref_path = "none.wav"; report = []; tol = 0.1; last_model = None
        with tempfile.TemporaryDirectory() as w, mock.patch.object(video.time, "sleep"):
            with mock.patch.object(video, "voice_signature", return_value=None):
                v, lens = video.synth_paragraphs(Wrap(), "а\n\nб\n\nв", w, gap=0.2, pause=1)
            self.assertEqual(len(lens), 3)
            self.assertEqual(Inner.calls, 4)          # 3 абзац + 1 гана 429 кайталоо; ConsistentTTS кайталоолору жок
            self.assertEqual(Wrap.report[-1]["mode"], "paragraphs")


class ParagraphCacheTest(unittest.TestCase):
    def test_second_run_uses_cache_and_failure_keeps_progress(self):
        import subprocess, tempfile
        from unittest import mock
        from poultry_ig_agent import video

        class Inner:
            voice = "Charon"; style = "warm"; last_model = "m"; calls = 0; fail_at = None
            def synth(self, text, out):
                Inner.calls += 1
                if Inner.fail_at and Inner.calls >= Inner.fail_at:
                    raise video.VideoError("TTS квотасы бүттү 429")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=1", "-ar", "24000", out], check=True)
        with tempfile.TemporaryDirectory() as w, tempfile.TemporaryDirectory() as c, mock.patch.object(video.time, "sleep"):
            Inner.fail_at = 3                                    # 3-абзацта квота бүтөт — 2 абзац кэште калат
            with self.assertRaises(video.VideoError):
                video.synth_paragraphs(Inner(), "а\n\nб\n\nв\n\nг", w, pause=0, cache_dir=c)
            self.assertEqual(len(os.listdir(c)), 2)
            Inner.calls, Inner.fail_at = 0, None                 # кийинки аракет: 2 абзац кэштен, 2 гана жаңы суроо
            v, lens = video.synth_paragraphs(Inner(), "а\n\nб\n\nв\n\nг", w, pause=0, cache_dir=c)
            self.assertEqual(Inner.calls, 2)
            self.assertEqual(len(lens), 4)


class SubtitlePhraseTest(unittest.TestCase):
    def test_sentences_never_mix(self):
        ph = video.split_phrases("Ломан Браун — эң өндүрүмдүү породалардын бири, фермаларда кеңири колдонулат. Жылына үч жүзгө жакын жумуртка берет.")
        self.assertTrue(ph[-1].startswith("Жылына"))           # 2-сүйлөм жаңы бөлүктөн башталат
        self.assertFalse(any("колдонулат. Жылына" in p for p in ph))
        self.assertTrue(all(len(p.split()) <= 7 for p in ph))
        self.assertTrue(all(len(p.split()) >= 2 for p in ph))

    def test_snaps_to_real_pause(self):
        cues = video.paragraph_cues("Бир эки үч төрт. Беш алты жети сегиз.", 10.0, 4.0, [(1.8, 2.2)])
        self.assertEqual(len(cues), 2)
        self.assertAlmostEqual(cues[0][1], 12.0, delta=0.01)    # чек 10 + (1.8+2.2)/2
        self.assertAlmostEqual(cues[-1][1], 14.0, delta=0.01)


class TTSGlitchGuardTest(unittest.TestCase):
    def test_repeated_speech_is_retried_once(self):
        import subprocess, tempfile
        from unittest import mock
        from poultry_ig_agent import video

        class Inner:
            voice = "Charon"; style = "warm"; last_model = "m"; calls = 0
            def synth(self, text, out):
                Inner.calls += 1
                d = 5.0 if Inner.calls == 1 else 2.0           # 1-аракет: 4 сөзгө 5 сек (кайталанган) → 1.25 сек/сөз
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f=200:d={d}", "-ar", "24000", out], check=True)
        with tempfile.TemporaryDirectory() as w, mock.patch.object(video.time, "sleep"):
            v, lens = video.synth_paragraphs(Inner(), "бир эки үч төрт", w, gap=0.2, pause=0)
            self.assertEqual(Inner.calls, 2)
            self.assertAlmostEqual(lens[0], 2.05, delta=0.15)     # кыскасы алынды


class CleanVoiceTest(unittest.TestCase):
    def test_removes_head_click_and_tail_junk_keeps_speech(self):
        import numpy as np, tempfile, wave
        sr = 24000
        t = np.arange(int(sr * 2.0)) / sr
        speech = 0.2 * np.sin(2 * np.pi * 180 * t)
        head = np.array([0.57, 0.55, -0.7, 0, 0.5, 0.54, 0.85, 0.25], dtype=np.float32)
        gap = np.zeros(int(sr * 0.03), dtype=np.float32)
        junk = (0.6 + 0.2 * np.random.default_rng(1).standard_normal(int(sr * 0.09))).astype(np.float32)
        sig = np.concatenate([head, np.zeros(int(sr * 0.05)), speech, gap, junk]).astype(np.float32)
        f = os.path.join(tempfile.mkdtemp(), "v.wav")
        with wave.open(f, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(sig, -1, 1) * 32767).astype("<i2").tobytes())
        self.assertTrue(video.clean_voice(f))
        with wave.open(f, "rb") as w:
            y = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        self.assertLess(float(np.abs(y[:240]).max()), 0.05)                 # башындагы секирик кетти
        self.assertLess(float(np.abs(y[-int(sr * 0.02):]).max()), 0.25)       # аягы жумшак (fade)
        self.assertLess(len(y) / sr, 2.05 + 0.03 + 0.001)                     # 90 мс «чуу» кесилди
        mid = y[int(sr * 0.5):int(sr * 1.5)]
        self.assertAlmostEqual(float(np.sqrt(np.mean(mid ** 2))), 0.2 / 1.414, delta=0.01)   # сөз бузулган жок

    def test_real_speech_tail_is_not_cut(self):
        import numpy as np, tempfile, wave
        sr = 24000
        t = np.arange(int(sr * 2.0)) / sr
        sig = (0.2 * np.sin(2 * np.pi * 180 * t)).astype(np.float32)
        sig[int(sr * 1.0):int(sr * 1.02)] = 0                                 # сөздүн ортосундагы кыска нөл — кесилбейт
        f = os.path.join(tempfile.mkdtemp(), "v.wav")
        with wave.open(f, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((sig * 32767).astype("<i2").tobytes())
        video.clean_voice(f)
        with wave.open(f, "rb") as w:
            n = w.getnframes()
        self.assertGreater(n / sr, 1.97)


class CleanVoiceDoubleBurstTest(unittest.TestCase):
    def test_two_trailing_bursts_removed(self):
        import numpy as np, tempfile, wave
        sr = 24000
        t = np.arange(int(sr * 1.5)) / sr
        speech = 0.2 * np.sin(2 * np.pi * 180 * t)
        rng = np.random.default_rng(2)
        b1 = (0.55 + 0.1 * rng.standard_normal(int(sr * 0.05))).astype(np.float32)
        b2 = (0.6 + 0.1 * rng.standard_normal(int(sr * 0.09))).astype(np.float32)
        sig = np.concatenate([np.zeros(int(sr * 0.04)), speech, np.zeros(int(sr * 0.10)), b1, np.zeros(int(sr * 0.03)), b2]).astype(np.float32)
        f = os.path.join(tempfile.mkdtemp(), "v.wav")
        with wave.open(f, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(sig, -1, 1) * 32767).astype("<i2").tobytes())
        video.clean_voice(f)
        with wave.open(f, "rb") as w:
            y = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        self.assertLess(len(y) / sr, 0.04 + 1.5 + 0.11)                        # екөө тең кесилди
        self.assertLess(float(np.sqrt(np.mean(y[-int(sr * 0.05):] ** 2))), 0.2)   # аягында «чуу» жок
