"""Reels: Drive'дагы YouTube_Auto/Uploads папкасынан колдонуучунун файлдарын алып иштетүү.

  python tools/reels_uploads.py preview  — файлдарды жүктөп, кичине көчүрмө (≤9 МБ) + маалымат
                                           YouTube_Auto/Uploads/_preview'га салат.
  python tools/reels_uploads.py render   — tools/reels_edit.py менен Reels жасап,
                                           YouTube_Auto/Final_Videos/Reels'ке салат.
Колдонуучунун файлдары өчүрүлбөйт жана өзгөртүлбөйт (окуу гана).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.drive import DriveClient  # noqa: E402

WORK = Path("reels_work")
SRC = WORK / "src"


def probe(p: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(p)],
                         capture_output=True, text=True)
    return json.loads(out.stdout or "{}")


def fetch(drv: DriveClient) -> str:
    up = drv.find_path("YouTube_Auto", "Uploads")
    if not up:
        sys.exit("YouTube_Auto/Uploads табылган жок")
    SRC.mkdir(parents=True, exist_ok=True)
    for it in drv.list_children(up):
        if it["mimeType"].startswith(("video/", "image/")):
            dest = SRC / it["name"]
            if not dest.exists():
                print("↓", it["name"], flush=True)
                drv.download_file(it["id"], dest)
    return up


def preview(drv: DriveClient, up: str) -> None:
    out = WORK / "_preview"
    out.mkdir(parents=True, exist_ok=True)
    info = {}
    for p in sorted(SRC.iterdir()):
        info[p.name] = probe(p)
        if p.suffix.lower() in (".mp4", ".mov", ".m4v"):
            dur = float(info[p.name]["format"]["duration"])
            # ~8 МБ: видео биттрейти узундукка жараша
            kbps = max(150, int(8 * 8192 / max(dur, 1)) - 64)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(p), "-vf", "scale=-2:480,fps=15",
                            "-c:v", "libx264", "-b:v", f"{kbps}k", "-preset", "veryfast",
                            "-c:a", "aac", "-b:a", "48k", "-ac", "1",
                            str(out / f"proxy_{p.stem}.mp4")], check=True)
            # 1 сек сайын кадр — контакт-барак
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(p), "-vf",
                            "fps=1,scale=180:-2,tile=8x6", "-q:v", "4",
                            str(out / f"sheet_{p.stem}_%02d.jpg")], check=True)
    (out / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1))
    pid = drv.find_folder("_preview", up) or drv.create_folder("_preview", up)
    for f in sorted(out.iterdir()):
        print("↑", f.name, f.stat().st_size, flush=True)
        drv.put_file(f, pid)


def render(drv: DriveClient) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import reels_edit  # noqa: E402
    final = reels_edit.build(SRC, WORK / "out")
    dest = drv.ensure_path("YouTube_Auto", "Final_Videos", "Reels")
    for f in sorted(final.parent.iterdir()):
        if f.is_file():
            print("↑", f.name, f.stat().st_size, flush=True)
            drv.put_file(f, dest)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
    drv = DriveClient.from_env()
    if drv is None:
        sys.exit("Drive секреттери жок")
    up = fetch(drv)
    if mode == "preview":
        preview(drv, up)
    else:
        render(drv)
