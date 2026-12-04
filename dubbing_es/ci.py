"""GitHub Actions кирүү чекити.

Env:
  DUB_SOURCE   test | drive | url
  DUB_INPUT    drive: файлдын аты (Drive → Dubbing_ES/Input/) же файл ID; url: түз шилтеме
  DUB_NAME     долбоордун аты (бош = файлдын аты)
Жыйынтык: out/<name>/ (GitHub artifact) жана Drive → Dubbing_ES/<name>/ (ачкычтар болсо).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import media
from .config import DubConfig
from .media import DubError
from .pipeline import OUTPUTS, dub

ROOT_FOLDER = "Dubbing_ES"
CACHE_FILES = re.compile(r"^(units\.json|words_en\.json|overlays\.json|overlays_partial\.json|tts/\d+\.(wav|mp3|json))$")   # wav = Gemini TTS


def log(m: str) -> None:
    print(m, flush=True)


def drive():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    try:
        from pipeline.drive import DriveClient
    except Exception as e:                       # noqa: BLE001
        log(f"   ⚠ Drive модулу жок: {e}")
        return None
    return DriveClient.from_env()


def get_input(src: str, value: str, dest_dir: Path, dc) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    if src == "test":
        from .make_test_video import build
        return build(dest_dir / "test_en.mp4", dest_dir / "_test_build")
    if src == "url":
        if not value.startswith("https://"):
            raise DubError("URL https:// менен башталышы керек")
        out = dest_dir / (Path(value.split("?")[0]).name or "input.mp4")
        subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", str(out), value], check=True)
        return out
    if src == "drive":
        if dc is None:
            raise DubError("Drive ачкычтары (GDRIVE_*) жок")
        if re.fullmatch(r"[A-Za-z0-9_-]{20,}", value) and "." not in value:
            meta = dc.svc.files().get(fileId=value, fields="name").execute()
            return dc.download_file(value, dest_dir / meta["name"])
        folder = dc.find_path(ROOT_FOLDER, "Input")
        item = dc.find_file(value, folder) if folder else None
        if not item:
            raise DubError(f"Drive'да {ROOT_FOLDER}/Input/{value} табылган жок")
        return dc.download_file(item["id"], dest_dir / value)
    raise DubError(f"белгисиз булак: {src}")


def preflight() -> bool:
    """Ачкычтарды жана акысыз моделдин бар экенин текшерет (генерация ЖОК, квота коротулбайт)."""
    from .gemini_free import FREE_TTS, key_source
    log("🔑 Ачкычтар (маанилери чыгарылбайт):")
    name, key = key_source()
    if not key:
        log("   ✗ Gemini ачкычы жок (DUBBING_GEMINI_API_KEY же GOOGLE_API_KEY)")
        return False
    log(f"   Gemini: {name} колдонулат (акысыз ак тизмедеги моделдер гана)")
    try:
        from google import genai
        from google.genai import types
        cl = genai.Client(api_key=key, http_options=types.HttpOptions(api_version="v1beta"))  # TTS v1beta'да гана
        for m in (DubConfig().tts_model, "gemini-3.8-flash"):
            info = cl.models.get(model=m)
            log(f"   ✓ модель бар: {info.name}")
        if DubConfig().tts_model not in FREE_TTS:
            log("   ✗ TTS модели акысыз ак тизмеде жок")
            return False
    except Exception as e:                       # noqa: BLE001
        log(f"   ✗ модель текшерүү катасы: {str(e)[:200]}")
        return False
    return True


def main() -> int:
    if not preflight():
        log("✗ Алдын ала текшерүү өткөн жок — видео иштетилген жок")
        return 1
    src = os.environ.get("DUB_SOURCE", "test").strip() or "test"
    value = os.environ.get("DUB_INPUT", "").strip()
    dc = drive() if src == "drive" or os.environ.get("GDRIVE_REFRESH_TOKEN") else None
    try:
        video = get_input(src, value, Path("in"), dc)
    except (DubError, subprocess.CalledProcessError) as e:
        log(f"✗ кирүү видеосу алынган жок: {e}")
        return 1
    name = re.sub(r"[^\w.-]+", "_", os.environ.get("DUB_NAME", "").strip() or video.stem)
    if src == "test":
        name = "TEST_" + name
    out = Path("out") / name
    work = out / "work"
    remote = None
    if dc:
        remote = dc.ensure_path(ROOT_FOLDER, name)
        cache = dc.find_path(ROOT_FOLDER, name, "_work")
        if cache:
            n = dc.download_tree(cache, work)
            log(f"   ⬇ мурунку иштетүүнүн кэши: {n} файл (котормо/TTS кайра төлөнбөйт)")
    if os.environ.get("DUB_ACTION", "").strip() == "dump" and dc:   # диагностика: кэштеги белгилер (Gemini'сиз)
        cid = dc.find_path(ROOT_FOLDER, name, "_work")
        item = dc.find_file("overlays.json", cid) if cid else None
        if not item:
            log("overlays.json жок")
            return 1
        res = json.loads(dc.download_file(item["id"], Path("dump.json")).read_text(encoding="utf-8"))
        times = [float(x) for x in os.environ.get("DUB_FRAME_TIMES", "").split()]
        for t, sub, cards in zip(res["t"], res["subtitle"], res["cards"]):
            if any(abs(t - x) <= 6 for x in times):
                log(f"  t={t:.1f} cards={json.dumps(cards, ensure_ascii=False)}")
        log("extra_cards=" + json.dumps(res.get("extra_cards"), ensure_ascii=False)[:1500])
        from .overlays import card_events
        for e in card_events(res):
            if any(e["start"] - 8 <= x <= e["end"] + 8 for x in times):
                log(f"  event {e['text']!r} {e['start']:.1f}-{e['end']:.1f} bg={e['bg']} box={[round(v) for v in e['box']]}")
        return 0
    if os.environ.get("DUB_ACTION", "").strip() == "frames":       # диагностика гана: кадрлар Drive'га
        from .frames import extract
        log(media.run(["ffprobe", "-v", "error", "-show_entries",
                       "format=start_time,duration:stream=index,codec_type,start_time,duration,nb_frames,r_frame_rate,avg_frame_rate",
                       "-of", "compact", str(video)], "ffprobe"))
        times = [float(t) for t in os.environ.get("DUB_FRAME_TIMES", "5 60 120 200 300 450").split()]
        from .frames import gaps
        gp, n = gaps(video)
        log(f"   декоддолгон кадрлар: {n}; тешиктер (>0.5 сек): {[(round(a, 2), round(b, 2)) for a, b in gp][:10]}")
        fr = extract(video, times, out / "_frames")
        if dc:
            fid = dc.ensure_path(ROOT_FOLDER, name, "_frames")
            for f in fr:
                dc.put_file(f, fid)
            log(f"   ⬆ {len(fr)} кадр → Drive {ROOT_FOLDER}/{name}/_frames/")
        return 0
    ov_path = Path(__file__).resolve().parent / "overrides" / f"{name}.json"
    overrides = json.loads(ov_path.read_text(encoding="utf-8")) if ov_path.exists() else None
    if overrides:
        log(f"   ✎ бекитилген котормо оңдоолору: {ov_path.name}")
    rep = dub(video, out, DubConfig(), log=log, overrides=overrides)
    if dc and remote:
        try:
            cache_id = dc.ensure_path(ROOT_FOLDER, name, "_work")
            dc.sync_up(work, cache_id, skip=lambda rel: not CACHE_FILES.match(rel))
            for f in (*OUTPUTS, "english_transcript.txt"):
                if (out / f).exists():
                    dc.put_file(out / f, remote)
            log(f"   ⬆ Drive: {ROOT_FOLDER}/{name}/")
        except Exception as e:                   # noqa: BLE001
            log(f"   ⚠ Drive'га жүктөө катасы: {e}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        rpt = (out / "dubbing_report.txt").read_text(encoding="utf-8")
        head = rpt.split("ФРАЗАЛАР (")[0]
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"## 🇪🇸 Дубляж: {name}\n\n```\n{head}\n```\n")
    shutil.copy2(out / "dubbing_report.txt", Path("out") / "dubbing_report.txt")
    return 0 if rep["status"] == "READY" else 1


if __name__ == "__main__":
    sys.exit(main())
