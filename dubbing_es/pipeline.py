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
from .gemini_free import QuotaExhausted
from .media import DubError

OUTPUTS = ("final_spanish.mp4", "spanish_subtitles.srt", "spanish_transcript.txt", "dubbing_report.txt")


class Services:
    """Тышкы кызматтар — тесттерде жалганы менен алмаштырылат."""

    def __init__(self, cfg: DubConfig, translator=None, tts=None, separator=None, transcriber=None,
                 vision="auto"):
        self.cfg = cfg
        self._vision = vision          # None = сүрөттөгү текстти текшербөө (тесттер), "auto" = Gemini, же объект
        self._translator, self._tts = translator, tts
        self.separator = separator or (lambda a, d, log: separate.separate(a, d, cfg.demucs_model, log))
        self.transcriber = transcriber or (lambda p, model, lang, vad=True: asr.transcribe(p, model, lang, vad))
        # тесттерде (жалган transcriber) тил аныктоо өткөрүлөт
        self.lang_detect = (lambda p: asr.detect_language(p, cfg.align_whisper_model)) if transcriber is None \
            else (lambda p: ("en", 1.0))

    @property
    def translator(self):
        if self._translator is None:
            if self.cfg.translator == "claude":
                from .translate import ClaudeTranslator
                self._translator = ClaudeTranslator(self.cfg.claude_model, self.cfg.claude_effort)
            else:
                from .translate import GeminiTranslator
                self._translator = GeminiTranslator(self._gem())
        return self._translator

    @property
    def tts(self):
        if self._tts is None:
            from .gemini_tts import GeminiTTS
            self._tts = GeminiTTS(self.cfg.voice_id, self.cfg.tts_model, gem=self._gem(), asr=self.transcriber,
                                  block_chars=self.cfg.tts_block_chars)
        return self._tts

    @property
    def vision(self):
        if self._vision is None or self.cfg.burned_text == "off":
            return None
        return self._gem() if self._vision == "auto" else self._vision

    def _gem(self):
        if getattr(self, "_gem_client", None) is None:
            from .gemini_free import GeminiFree
            self._gem_client = GeminiFree()
        return self._gem_client


def _jdump(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def dub(video: Path, out_dir: Path, cfg: DubConfig | None = None, services: Services | None = None,
        log=print, overrides: dict | None = None) -> dict:
    """overrides: {"es": {id: текст}} — колдонуучу/оператор бекиткен котормо (кэштеги котормонун үстүнө)."""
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
            lang, prob = sv.lang_detect(vocals)
            rep["source_language"] = f"{lang} ({prob:.2f})"
            log(f"   сүйлөөнүн тили: {lang} ({prob:.0%})")
            if lang != "en" and prob >= 0.5:
                raise DubError(f"видеодогу сүйлөө англисче эмес ({lang}, {prob:.0%}) — EN→ES дубляж жасалган жок. "
                               "Англисче видео жүктөңүз.")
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
            dl = getattr(tr, "delivery", {}) or {}
            for u in units:
                u.es = es[u.id]
                u.delivery = dl.get(u.id, "")
            _jdump(uj, [u.to_dict() for u in units])
            rep["translator"] = {"name": tr.name, "model": getattr(tr, "model", "-"), "usage": ""}
        else:
            rep["translator"] = {"name": "кэш (мурунку котормо)", "model": ""}
        for k, text in ((overrides or {}).get("es") or {}).items():
            u = next((x for x in units if x.id == int(k)), None)
            if u and text.strip() and u.es != text.strip():
                u.es = text.strip()
                log(f"   ✎ фраза {u.id}: бекитилген котормо колдонулду")
            _jdump(uj, [u.to_dict() for u in units])
        stage("4_translate")
        log("4/6 ✓ испанчага которулду")

        # 5. Испанча үн (Gemini TTS, акысыз) — блоктор менен, кэштелет
        tts = sv.tts
        need = sum(len(u.es) for u in units)
        if hasattr(tts, "estimate_requests"):
            n_req = tts.estimate_requests(work, units)
            rep["tts_requests_planned"] = n_req
            log(f"   TTS: {n_req} суроо керек (кэштегилер эсепке кирбейт)")
        wavs, durs = _speak_all(tts, units, work, cfg)
        stage("5_tts")
        log(f"5/6 ✓ испанча үн: {len(units)} фраза, {need} символ")

        # 6. Синхрон: жайгаштыруу → сыйбаганын кыскартуу (маани сакталат) → кайра жайгаштыруу
        placements = sync.place(units, durs, total, cfg)
        shortened = []
        over = [p for p in placements if p.overflow]
        if over:
            items = []
            for p in over:
                u = next(x for x in units if x.id == p.id)
                idx = units.index(u)
                slot = (units[idx + 1].start + cfg.borrow if idx + 1 < len(units) else total) - (u.start - cfg.lead)
                cps = len(u.es) / max(0.3, p.raw_dur)          # ушул диктордун чыныгы ылдамдыгы
                items.append((u, slot, max(10, int(0.8 * len(u.es)), int(slot * cps * cfg.max_tempo * 0.95))))
            log(f"   {len(items)} фраза орунга сыйбайт — маанисин сактап кыскартылат")
            try:
                new = _shorten(sv.translator, items, cfg)
            except QuotaExhausted:
                raise
            except DubError as e:                 # сервер жүктөлгөн: түп котормо калат, QA баалайт
                new = {}
                rep["warnings"].append(f"кыскартуу жасалган жок ({str(e)[:120]}) — түп котормо калды")
                log(f"   ⚠ кыскартуу жеткиликсиз: {str(e)[:120]} — түп котормо калат")
            for u, _, _ in items:
                if new.get(u.id) and len(new[u.id]) < 0.8 * len(u.es):      # маани жоголот — кабыл алынбайт
                    rep["warnings"].append(f"фраза {u.id}: кыскартуу {len(u.es)}→{len(new[u.id])} символ — "
                                           "ашыкча, кабыл алынган жок (түп котормо калды)")
                    continue
                if new.get(u.id) and new[u.id] != u.es:
                    shortened.append({"id": u.id, "before": u.es, "after": new[u.id]})
                    u.es = new[u.id]
            _jdump(uj, [u.to_dict() for u in units])
        if shortened:
            log(f"   ↻ {len(shortened)} фраза кыскартылды, ошолор гана кайра окулат")
            wavs, durs = _speak_all(tts, units, work, cfg)
            placements = sync.place(units, durs, total, cfg)
        rep["shortened"] = shortened
        _jdump(work / "placements.json", [asdict(p) for p in placements])
        voice = sync.render_voice(placements, wavs, total, 44100, work / "voice_es_raw.wav")
        voice_n = mix.normalize_voice(voice, work / "voice_es.wav", cfg.voice_lufs)
        mixed = mix.mix(background, voice_n, total, work / "mix.wav", cfg)
        graph, ov_info = _overlay_graph(sv, video, work, units, placements, info, log)
        rep["overlays"] = ov_info
        draft = mix.export(video, mixed, total, work / "final_draft.mp4", info, graph)
        stage("6_sync_mix_export")
        log("6/6 ✓ синхрон, аралаштыруу, экспорт")

        # Файлдар
        srt = subs.build_srt([(p.start, p.end, next(u.es for u in units if u.id == p.id)) for p in placements])
        (out_dir / "spanish_subtitles.srt").write_text(srt, encoding="utf-8")
        (out_dir / "spanish_transcript.txt").write_text(subs.transcript(units, placements), encoding="utf-8")

        # QA (экспорттон кийин, «даяр» деп берүүдөн мурун)
        back = sv.transcriber(voice_n, cfg.qa_whisper_model, "es", True)
        back_text = " ".join(w.w for w in back)
        audio_m = qa.audio_metrics(work / "mix.wav", voice_n, background, placements, back)
        audio_m["align"] = getattr(tts, "align_stats", [])
        resid = sv.transcriber(background, cfg.qa_whisper_model, "en", True)
        residual = sum(1 for w in resid if w.prob >= 0.5)
        coverage = qa.speech_coverage(vocals, units)
        final_info = media.stream_info(draft)
        if ov_info.pop("_gem", None) is not None and ov_info.get("verify_times"):
            from . import overlays as ov
            ov_info["verify"] = ov.verify(sv.vision, draft, ov_info["verify_times"], work)
        checks = qa.check_all(cfg, units, placements, final_info, total, back_text, residual, en_words, coverage)
        lufs = round(media.loudness(draft), 1)
        from .frames import gaps
        src_gaps, _ = gaps(video)
        out_gaps, n_frames = gaps(draft)
        rep["frame_gaps"] = {"source": [(round(a, 2), round(b, 2)) for a, b in src_gaps][:10],
                             "final": [(round(a, 2), round(b, 2)) for a, b in out_gaps][:10], "frames": n_frames}
        if src_gaps:
            rep["warnings"].append("баштапкы видеодо кадр тешиги (сүрөт катып калат): "
                                   + ", ".join(f"{a:.1f}–{b:.1f} сек" for a, b in src_gaps[:5]))
        checks += qa.check_audio(cfg, audio_m, lufs)
        checks.append(qa.Check("Видеодо кадр тешиги жок (сүрөт катпайт)", qa.FAIL if out_gaps and graph else
                               (qa.WARN if out_gaps else qa.PASS),
                               f"{n_frames} кадр; тешиктер: {rep['frame_gaps']['final'][:3] or 'жок'}"))
        if ov_info.get("status") == "алмаштырылды":
            ob = ov_info.get("overlap") or []
            checks.append(qa.Check("Испанча белгилер бири-бирин жаппайт", qa.FAIL if ob else qa.PASS,
                                   "; ".join(f"{a} × {b}" for a, b in ob[:3]) or "кабатташуу жок"))
        if ov_info.get("verify") is not None:
            v = ov_info["verify"]
            if "error" in v:
                checks.append(qa.Check("Видеодо англисче текст калган жок (Gemini көрүү)", qa.WARN,
                                       f"текшерилбей калды: {v['error'][:80]}"))
            else:
                found = bool(v.get("english_found"))
                weak = v.get("model") == "gemini-3.1-flash-lite"   # эң жеңил модель сахнадагы жазууну да санайт
                status = qa.PASS if not found else (qa.WARN if weak else qa.FAIL)
                detail = "; ".join(map(str, v.get("examples") or []))[:150] or "англисче графика жок"
                if v.get("scene"):
                    detail += f" (сахнадагы жазуулар эсепке алынбады: {'; '.join(v['scene'])[:80]})"
                if found and weak:
                    detail += " — жеңил модель (3.1-lite) тапты, адам кадр менен текшериши керек"
                checks.append(qa.Check("Видеодо англисче текст калган жок (Gemini көрүү)", status, detail))
        stage("7_qa")
        rep.update(units=units, placements=placements, checks=checks, final=final_info,
                   lufs=lufs,
                   audio=audio_m,
                   tts={"name": getattr(tts, "name", "-"), "voice": getattr(tts, "voice_name", cfg.voice_id),
                        "voice_id": getattr(tts, "voice_id", cfg.voice_id), "model": cfg.tts_model,
                        "chars": sum(len(u.es) for u in units), "chars_spent": getattr(tts, "chars_used", 0),
                        "requests": getattr(tts, "requests", 0)})
        gem = getattr(sv, "_gem_client", None)
        if gem is not None:
            rep["gemini"] = {"key": gem.key_name, "requests": gem.requests, "free_tier_seen": gem.free_tier_seen,
                             "quota_events": gem.quota_events}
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


def _overlay_graph(sv, video: Path, work: Path, units, placements, info, log):
    """Күйгүзүлгөн англисче субтитр/белгилерди табуу → испанча алмаштыруунун filter_complex'и (же None)."""
    from . import overlays as ov
    gem = sv.vision
    if gem is None:
        return None, {"status": "текшерилген жок (өчүк)"}
    W, H = int(info["video"]["width"]), int(info["video"]["height"])
    cache = work / "overlays.json"
    if cache.exists():
        res = json.loads(cache.read_text(encoding="utf-8"))
    else:
        log("   👁 видеодогу күйгүзүлгөн текстти издөө (Gemini көрүү, акысыз) …")
        frames = ov.sample(video, work / "frames")
        res = ov.analyze(gem, frames, log, partial=work / "overlays_partial.json")
        _jdump(cache, res)
    if res.get("none"):
        return None, {"status": "күйгүзүлгөн текст жок"}
    band = ov.subtitle_band(res)
    # белгилер ар дайым кадр маалыматынан кайра түзүлөт (кесилишүү/фрагмент эрежелери жаңыланса да колдонулат);
    # котормолор кэште: card_es {англисче: испанча}; эски кэштин "events" ичиндегилер да колдонулат
    known = dict(res.get("card_es") or {})
    for e in res.get("events") or []:
        if e.get("es"):
            known.setdefault(e["text"], e["es"])
    events = ov.card_events(res)
    # белгинин чыныгы көрүнгөн убактысы ар секунд жергиликтүү скан менен такталат (ар рендерде, Gemini'сиз);
    # эч бир белгиге туура келбеген кутучалар гана Gemini'ден бир жолу суралат (кэш: extra_cards)
    runs = ov.presence_runs(video, events)
    missing = ov.extend_to_presence(events, runs)
    if "extra_cards2" not in res:
        res["extra_cards2"] = ov.ask_missed(gem, video, missing, work, log)
        _jdump(cache, res)
    if res["extra_cards2"]:
        events = events + [dict(e) for e in res["extra_cards2"]]
    ov._split_overlaps(events)
    new_known = ov.translate_cards(gem, events, known)
    if new_known != res.get("card_es"):
        res["card_es"] = new_known
        _jdump(cache, res)
    cards = ov.layout_cards(events, W, H)
    bad = ov.overlapping_cards(cards)
    es_of = {u.id: u.es for u in units}
    items = [(p.start, p.end, es_of[p.id]) for p in placements]
    st = ov.res_step(res)
    spans = [(t - st, t + st) for t, b in zip(res["t"], res["subtitle"]) if b]
    spans += [(u.start - 0.6, u.end + 0.6) for u in units]
    windows = ov._windows(spans)
    ass = work / "spanish_burn.ass"
    ass.write_text(ov.build_ass(W, H, band, items, cards), encoding="utf-8")
    fps = info["video"].get("fps") or "30/1"
    if fps in ("0/0", ""):
        fps = "30/1"
    graph = ov.filter_graph(W, H, band, windows, cards, ass, fps)
    log(f"   ✓ англисче субтитр тилкеси {'табылды' if band else 'жок'}, белгилер: {len(cards)} "
        f"({', '.join(sorted({c['text'] + ' → ' + c['es'] for c in cards})[:6])})")
    times = [(c["start"] + c["end"]) / 2 for c in cards[:5]]
    times += [(p.start + p.end) / 2 for p in placements[:: max(1, len(placements) // 5)]][:5]
    return graph, {"status": "алмаштырылды", "band": band, "cards": [(c["text"], c["es"]) for c in cards], "overlap": bad,
                   "verify_times": times, "_gem": gem}


def _shorten(tr, items, cfg) -> dict[int, str]:
    """Бир суроо менен көп фразаны кыскартат (квота үнөмү); эски котормочулар үчүн бирден."""
    if hasattr(tr, "shorten_many"):
        out = {}
        for i in range(0, len(items), 25):
            out.update(tr.shorten_many(items[i:i + 25]))
        return out
    return {u.id: tr.shorten(u, slot, cfg.es_chars_per_sec) for u, slot, _ in items}


def _speak_all(tts, units, work: Path, cfg):
    wavs, durs = tts.render(units, work, {u.id: u.delivery for u in units}, cfg.align_whisper_model)
    for u in units:
        if durs[u.id] < 0.15:
            raise DubError(f"фраза {u.id} үчүн үн бош чыкты")
    return wavs, durs


def render_report(rep: dict, cfg: DubConfig) -> str:
    L = ["DUBBING REPORT — English → Spanish", "=" * 60,
         f"Статус: {'✅ ДАЯР (READY)' if rep['status'] == 'READY' else '❌ ДАЯР ЭМЕС (видео берилген жок)'}",
         f"Кирүү файлы: {rep['input']}", f"Башталды: {rep['started']}", f"Жалпы убакыт: {rep.get('total_sec', 0)} сек"]
    if rep.get("error"):
        L.append(f"Себеби: {rep['error']}")
    for w in rep.get("warnings", []):
        L.append(f"⚠ {w}")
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
        L.append(f"  Үн: {t['name']} TTS, үн «{t['voice']}», модель {t['model']}; текст {t['chars']} символ, "
                 f"ушул иштетүүдө окулду {t['chars_spent']} символ / {t.get('requests', 0)} TTS суроо")
    if rep.get("gemini"):
        g = rep["gemini"]
        L.append(f"  Gemini ачкычы: {g['key']} (акысыз ак тизмедеги моделдер гана); суроолор: {g['requests']}")
        if g["quota_events"]:
            L.append(f"  Квота окуялары: {'; '.join(g['quota_events'][:6])}")
    L += ["", "ЭТАПТАРДЫН УБАКТЫСЫ (сек)"] + [f"  {k}: {v}" for k, v in rep["stages"].items()]
    if rep.get("checks"):
        L += ["", "САПАТ ТЕКШЕРҮҮСҮ (QA)"] + [f"  [{c.status}] {c.name}: {c.detail}" for c in rep["checks"]]
    if rep.get("overlays"):
        o = rep["overlays"]
        L += ["", "ВИДЕОДОГУ КҮЙГҮЗҮЛГӨН ТЕКСТ", f"  {o.get('status')}"]
        if o.get("cards"):
            L.append("  белгилер: " + "; ".join(f"{a} → {b}" for a, b in sorted(set(map(tuple, o["cards"])))))
    if rep.get("audio"):
        a = rep["audio"]
        L += ["", "АУДИО ӨЛЧӨӨЛӨРҮ",
              f"  үн {a['voice_lufs']} LUFS, фон (үн астында) {a['bg_lufs']} LUFS → айырма {a['voice_over_bg']} LU; "
              f"чоку {a['peak_db']} dBFS, клиппинг {a['clip_ratio'] * 100:.3f}%",
              f"  өз ордунда угулган фразалар: {a['placement_heard'] * 100:.0f}% ; TTS блоктору: "
              + ", ".join(f"{b['block']} {b['coverage'] * 100:.0f}%" for b in a.get("align", []))]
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
                  f"×{p.tempo:.2f} drift {p.drift:+.2f}", f"       EN: {u.en}", f"       ES: {u.es}"
                  + (f"   [{u.delivery}]" if u.delivery else "")]
    return "\n".join(L) + "\n"
