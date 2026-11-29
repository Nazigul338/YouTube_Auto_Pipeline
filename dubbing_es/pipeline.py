"""Дубляж конвейери: INPUT VIDEO → TRANSCRIPTION → TRANSLATION → SPANISH TTS → AUDIO SYNC → VIDEO EXPORT.

Ар этаптын жыйынтыгы `work/` папкасына сакталат — кайра иштетүүдө бүткөн этаптар (котормо, TTS)
кайталанбайт жана кредит кайра коротулбайт.
"""
from __future__ import annotations

import json
import shutil
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from . import asr, media, mix, qa, separate, subs, sync
from .asr import Unit
from .config import DubConfig
from .media import DubError

OUTPUTS = ("final_spanish.mp4", "spanish_subtitles.srt", "spanish_transcript.txt", "dubbing_report.txt")


class Services:
    """Тышкы кызматтар — тесттерде жалганы менен алмаштырылат."""

    def __init__(self, cfg: DubConfig, translator=None, tts=None, separator=None, transcriber=None):
        self.cfg = cfg
        self._translator, self._tts = translator, tts
        self.separator = separator or (lambda a, d, log: separate.separate(a, d, cfg.demucs_model, log))
        self.transcriber = transcriber or (lambda p, model, lang, vad=True: asr.transcribe(p, model, lang, vad))

    @property
    def translator(self):
        if self._translator is None:
            from .translate import ClaudeTranslator
            self._translator = ClaudeTranslator(self.cfg.claude_model, self.cfg.claude_effort)
        return self._translator

    @property
    def tts(self):
        if self._tts is None:
            from .tts import ElevenLabsTTS
            self._tts = ElevenLabsTTS(self.cfg.voice_id, self.cfg.tts_model)
        return self._tts


def _jdump(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def dub(video: Path, out_dir: Path, cfg: DubConfig | None = None, services: Services | None = None,
        log=print) -> dict:
    cfg = cfg or DubConfig()
    sv = services or Services(cfg)
    out_dir.mkdir(parents=True, exist_ok=True)
    work = out_dir / "work"
    work.mkdir(exist_ok=True)
    for name in OUTPUTS[:1]:
        (out_dir / name).unlink(missing_ok=True)          # эски «даяр» файл калбасын
    t0 = time.time()
    times: dict[str, float] = {}
    rep: dict = {"input": video.name, "started": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                 "stages": times, "warnings": [], "status": "FAILED"}

    def stage(name):
        times[name] = round(time.time() - t0 - sum(times.values()), 1)

    try:
        # 0. Кирүү
        info = media.stream_info(video)
        if not info["video"]:
            raise DubError("файлда видео агымы жок")
        if not info["audio"]:
            raise DubError("файлда аудио агымы жок — которула турган сүйлөө жок")
        total = info["video"]["duration"]
        rep["source"] = {"duration": round(total, 3), **{k: info["video"][k] for k in ("codec", "width", "height", "fps")}}
        log(f"▶ {video.name}: {total:.1f} сек, {info['video']['width']}×{info['video']['height']}")

        # 1. Аудиону бөлүп алуу (FFmpeg)
        audio = work / "original_audio.wav"
        if not audio.exists():
            media.ff("-i", str(video), "-vn", "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", str(audio))
        stage("1_extract")
        log("1/6 ✓ аудио бөлүнүп алынды")

        # 2. Үн/фон бөлүү (англисче сүйлөөнү толук алып салуу үчүн)
        vocals, background = sv.separator(audio, work / "stems", log)
        stage("2_separate")
        log("2/6 ✓ сүйлөө менен фон (музыка/эффекттер) бөлүндү")

        # 3. Транскрипция (Whisper, убакыт белгилери)
        uj = work / "units.json"
        if uj.exists():
            units = [Unit(**d) for d in json.loads(uj.read_text(encoding="utf-8"))]
        else:
            words = sv.transcriber(vocals, cfg.whisper_model, "en")
            _jdump(work / "words_en.json", [asdict(w) for w in words])
            units = asr.build_units(words)
            if not units:
                raise DubError("Whisper англисче сүйлөө тапкан жок")
            _jdump(uj, [u.to_dict() for u in units])
        en_words = sum(len(u.en.split()) for u in units)
        (out_dir / "english_transcript.txt").write_text(
            "".join(f"[{subs.ts(u.start)[:-4]}] {u.en}\n" for u in units), encoding="utf-8")
        stage("3_transcribe")
        log(f"3/6 ✓ транскрипция: {len(units)} фраза, {en_words} сөз")

        # 4. Котормо (Claude)
        if not all(u.es for u in units):
            tr = sv.translator
            es = tr.translate(units, cfg.chunk_units, cfg.es_chars_per_sec, log)
            for u in units:
                u.es = es[u.id]
            _jdump(uj, [u.to_dict() for u in units])
            rep["translator"] = {"name": tr.name, "model": getattr(tr, "model", "-"), "usage": getattr(tr, "usage", {})}
        else:
            rep["translator"] = {"name": "кэш (мурунку котормо)", "model": cfg.claude_model}
        stage("4_translate")
        log("4/6 ✓ испанчага которулду")

        # 5. Испанча үн (ElevenLabs) — алгач кредит жетиштүүбү
        tts = sv.tts
        if hasattr(tts, "resolve_voice"):
            tts.resolve_voice(log)
        need = sum(len(u.es) for u in units)
        if hasattr(tts, "credits"):
            used, limit = tts.credits()
            rep["credits_before"] = {"used": used, "limit": limit}
            cached = sum(len(u.es) for u in units if _cached(tts, work, u))
            if limit and (limit - used) < (need - cached) * 1.1:
                raise DubError(f"ElevenLabs кредити жетишсиз: керек ≈{int((need - cached) * 1.1)}, "
                               f"калды {limit - used} (лимит {limit}). Видео ЖАСАЛГАН ЖОК.")
        wavs, durs = _speak_all(tts, units, work, cfg)
        stage("5_tts")
        log(f"5/6 ✓ испанча үн: {len(units)} фраза, {need} символ")

        # 6. Синхрон: жайгаштыруу → сыйбаганын кыскартуу (маани сакталат) → кайра жайгаштыруу
        placements = sync.place(units, durs, total, cfg)
        shortened = []
        for p in [p for p in placements if p.overflow]:
            u = next(x for x in units if x.id == p.id)
            idx = units.index(u)
            slot = (units[idx + 1].start + cfg.borrow if idx + 1 < len(units) else total) - (u.start - cfg.lead)
            old = u.es
            u.es = sv.translator.shorten(u, slot, cfg.es_chars_per_sec)
            shortened.append({"id": u.id, "before": old, "after": u.es})
            log(f"   ↻ фраза {u.id} кыскартылды: {len(old)} → {len(u.es)} символ")
        if shortened:
            _jdump(uj, [u.to_dict() for u in units])
            wavs, durs = _speak_all(tts, units, work, cfg)
            placements = sync.place(units, durs, total, cfg)
        rep["shortened"] = shortened
        _jdump(work / "placements.json", [asdict(p) for p in placements])
        voice = sync.render_voice(placements, wavs, total, 44100, work / "voice_es_raw.wav")
        voice_n = mix.normalize_voice(voice, work / "voice_es.wav", cfg.voice_lufs)
        mixed = mix.mix(background, voice_n, total, work / "mix.wav", cfg)
        draft = mix.export(video, mixed, total, work / "final_draft.mp4", info)
        stage("6_sync_mix_export")
        log("6/6 ✓ синхрон, аралаштыруу, экспорт")

        # Файлдар
        srt = subs.build_srt([(p.start, p.end, next(u.es for u in units if u.id == p.id)) for p in placements])
        (out_dir / "spanish_subtitles.srt").write_text(srt, encoding="utf-8")
        (out_dir / "spanish_transcript.txt").write_text(subs.transcript(units, placements), encoding="utf-8")

        # QA (экспорттон кийин, «даяр» деп берүүдөн мурун)
        back = sv.transcriber(voice_n, cfg.qa_whisper_model, "es", True)
        back_text = " ".join(w.w for w in back)
        resid = sv.transcriber(background, cfg.qa_whisper_model, "en", True)
        residual = sum(1 for w in resid if w.prob >= 0.5)
        coverage = qa.speech_coverage(vocals, units)
        final_info = media.stream_info(draft)
        checks = qa.check_all(cfg, units, placements, final_info, total, back_text, residual, en_words, coverage)
        stage("7_qa")
        rep.update(units=units, placements=placements, checks=checks, final=final_info,
                   lufs=round(media.loudness(draft), 1),
                   tts={"name": getattr(tts, "name", "-"), "voice": getattr(tts, "voice_name", cfg.voice_id),
                        "voice_id": getattr(tts, "voice_id", cfg.voice_id), "model": cfg.tts_model,
                        "chars": sum(len(u.es) for u in units), "chars_spent": getattr(tts, "chars_used", 0)})
        fails = [c for c in checks if c.status == qa.FAIL]
        if fails:
            rep["error"] = "QA өткөн жок: " + "; ".join(c.name for c in fails)
            log("✗ QA өткөн жок — final_spanish.mp4 БЕРИЛБЕЙТ")
        else:
            shutil.copy2(draft, out_dir / "final_spanish.mp4")
            rep["status"] = "READY"
            log("✅ final_spanish.mp4 даяр")
    except DubError as e:
        rep["error"] = str(e)
        log(f"✗ {e}")
    finally:
        rep["total_sec"] = round(time.time() - t0, 1)
        (out_dir / "dubbing_report.txt").write_text(render_report(rep, cfg), encoding="utf-8")
    return rep


def _cached(tts, work: Path, u: Unit) -> bool:
    meta = work / "tts" / f"{u.id:04d}.json"
    return meta.exists() and json.loads(meta.read_text()).get("text") == u.es


def _speak_all(tts, units, work: Path, cfg):
    wavs, durs = {}, {}
    for i, u in enumerate(units):
        prev = units[i - 1].es if i else ""
        nxt = units[i + 1].es if i + 1 < len(units) else ""
        mp3 = tts.speak(u.es, work / "tts" / f"{u.id:04d}.mp3", prev, nxt)
        wav = work / "tts" / f"{u.id:04d}.wav"
        durs[u.id] = sync.trim_tts(mp3, wav, 44100)
        wavs[u.id] = wav
        if durs[u.id] < 0.15:
            raise DubError(f"фраза {u.id} үчүн үн бош чыкты")
    return wavs, durs


def render_report(rep: dict, cfg: DubConfig) -> str:
    L = ["DUBBING REPORT — English → Spanish", "=" * 60,
         f"Статус: {'✅ ДАЯР (READY)' if rep['status'] == 'READY' else '❌ ДАЯР ЭМЕС (видео берилген жок)'}",
         f"Кирүү файлы: {rep['input']}", f"Башталды: {rep['started']}", f"Жалпы убакыт: {rep.get('total_sec', 0)} сек"]
    if rep.get("error"):
        L.append(f"Себеби: {rep['error']}")
    if "source" in rep:
        s = rep["source"]
        L += ["", "БАШТАПКЫ ВИДЕО", f"  узактык {s['duration']} сек, {s['codec']} {s['width']}×{s['height']} @ {s['fps']}"]
    L += ["", "КУРАЛДАР",
          f"  Транскрипция: faster-whisper {cfg.whisper_model} (QA: {cfg.qa_whisper_model})",
          f"  Үн/фон бөлүү: Demucs {cfg.demucs_model}"]
    if "translator" in rep:
        t = rep["translator"]
        L.append(f"  Котормо: {t['name']} {t.get('model', '')} {t.get('usage', '')}")
    if "tts" in rep:
        t = rep["tts"]
        L.append(f"  Үн: {t['name']} «{t['voice']}» ({t['voice_id']}), модель {t['model']}; "
                 f"текст {t['chars']} символ, ушул иштетүүдө коротулду {t['chars_spent']}")
    if rep.get("credits_before"):
        c = rep["credits_before"]
        L.append(f"  ElevenLabs кредити (башында): {c['used']}/{c['limit']}")
    L += ["", "ЭТАПТАРДЫН УБАКТЫСЫ (сек)"] + [f"  {k}: {v}" for k, v in rep["stages"].items()]
    if rep.get("checks"):
        L += ["", "САПАТ ТЕКШЕРҮҮСҮ (QA)"] + [f"  [{c.status}] {c.name}: {c.detail}" for c in rep["checks"]]
    if rep.get("final"):
        f = rep["final"]
        L += ["", "АКЫРКЫ ФАЙЛ", f"  видео {f['video']['codec']} {f['video']['duration']:.3f} сек; "
              f"аудио {f['audio']['codec']} {f['audio']['duration']:.3f} сек; громкость {rep.get('lufs')} LUFS"]
    if rep.get("shortened"):
        L += ["", "ОРУНГА СЫЙБАЙ КАЙРА ЖАЗЫЛГАН ФРАЗАЛАР (маани сакталды)"]
        for s in rep["shortened"]:
            L += [f"  #{s['id']}: {s['before']}", f"     → {s['after']}"]
    if rep.get("placements"):
        L += ["", "ФРАЗАЛАР (EN убакыт → ES убакыт, темп)"]
        pl = {p.id: p for p in rep["placements"]}
        for u in rep["units"]:
            p = pl[u.id]
            L += [f"  #{u.id:03d} EN {u.start:7.2f}-{u.end:7.2f} | ES {p.start:7.2f}-{p.end:7.2f} "
                  f"×{p.tempo:.2f} drift {p.drift:+.2f}", f"       EN: {u.en}", f"       ES: {u.es}"]
    return "\n".join(L) + "\n"
