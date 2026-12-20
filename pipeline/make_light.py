"""Даяр монтаждын жеңил нускасы (телефондо ачылышы үчүн): 1080p, H.264 High, ~5 Мбит/с, +faststart."""
import subprocess
import sys
from pathlib import Path

from .drive import DriveClient

FOLDER = "1R4Vh21EB-rzBSSKBpvKE5dqASMHSMruL"
SRC = "14UxjpUobmoKKtgWqkR8uTuJMTMjjH0T2"


def main() -> int:
    d = DriveClient.from_env()
    w = Path("gh_light")
    w.mkdir(exist_ok=True)
    src, out = w / "full.mp4", w / "Genghis_FULL_cinematic_phone.mp4"
    d.download_file(SRC, src)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-preset", "medium", "-crf", "23",
                    "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)], check=True)
    print("size MB", out.stat().st_size / 1e6)
    print("drive id", d.upload_file(out, FOLDER))
    return 0


if __name__ == "__main__":
    sys.exit(main())
