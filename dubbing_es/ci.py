"""GitHub Actions кирүү чекити.

Env:
  DUB_SOURCE   test | drive | url
  DUB_INPUT    drive: файлдын аты (Drive → Dubbing_ES/Input/) же файл ID; url: түз шилтеме
  DUB_NAME     долбоордун аты (бош = файлдын аты)
Жыйынтык: out/<name>/ (GitHub artifact) жана Drive → Dubbing_ES/<name>/ (ачкычтар болсо).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .config import DubConfig
from .media import DubError
from .pipeline import OUTPUTS, dub

ROOT_FOLDER = "Dubbing_ES"
CACHE_FILES = re.compile(r"^(units\.json|words_en\.json|tts/\d+\.(mp3|json))$")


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


def preflight() -> None:
    """Ачкычтарды алдын ала текшерүү (видео иштетилгенге чейин) — маанилерин эч качан чыгарбайт."""
    log("🔑 Ачкычтар:")
    log(f"   ANTHROPIC_API_KEY (Claude котормо): {'бар' if os.environ.get('ANTHROPIC_API_KEY', '').strip() else 'ЖОК'}")
    if not os.environ.get("ELEVENLABS_API_KEY", "").strip():
        log("   ELEVENLABS_API_KEY: ЖОК")
        return
    try:
        from .tts import ElevenLabsTTS
        t = ElevenLabsTTS(DubConfig().voice_id)
        used, limit = t.credits()
        t.resolve_voice(log)
        log(f"   ElevenLabs: иштейт, кредит {used}/{limit}, үн «{t.voice_name}»")
    except DubError as e:
        log(f"   ElevenLabs: ⚠ {e}")


def main() -> int:
    preflight()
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
    rep = dub(video, out, DubConfig(), log=log)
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
