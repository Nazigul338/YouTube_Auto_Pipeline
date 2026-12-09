"""Stickman видеосун Drive'га жүктөйт: YouTube_Auto/Stickman/<аталыш>_<run>/ (жаңы папка, башка файлдарга тийбейт)."""
import os, re, sys
from pathlib import Path

sys.path.insert(0, os.environ.get("REPO_ROOT", ".."))
from pipeline.drive import DriveClient  # noqa: E402

drive = DriveClient.from_env()
if drive is None:
    print("Drive ачкычтары жок - жүктөө өткөрүлдү")
    sys.exit(0)
out = Path("out")
files = [out / n for n in ("final.mp4", "thumbnail.png", "youtube_meta.txt", "script.json") if (out / n).exists()]
run = os.environ.get("GITHUB_RUN_NUMBER", "0")
title = "stickman"
meta = out / "youtube_meta.txt"
if meta.exists():
    title = re.sub(r"[^\w\- ]+", "", meta.read_text(encoding="utf-8").splitlines()[0])[:50].strip().replace(" ", "_") or title
folder = drive.ensure_path("YouTube_Auto", "Stickman", f"{title}_run{run}")
for f in files:
    drive.put_file(f, folder)
    print("uploaded:", f.name)
print("Drive: YouTube_Auto/Stickman/" + f"{title}_run{run}")
