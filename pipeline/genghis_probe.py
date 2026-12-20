"""Колдонуучу жүктөгөн видеону Drive'дан алып, баяндаманы (Whisper) жана кадрларды чыгарат (ТЕСТ, эч нерсени өзгөртпөйт).

Кирүү: env SRC_FILE_ID (Drive файл ID'си). Чыгуу: probe_out/ (ffprobe.json, words.json, transcript.txt, sheet_*.jpg).
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from . import asr
from .drive import DriveClient

OUT = Path(os.environ.get("PROBE_OUT", "probe_out"))


def sh(*a: str) -> str:
    return subprocess.run(a, check=True, capture_output=True, text=True).stdout


def main() -> int:
    OUT.mkdir(exist_ok=True)
    drive = DriveClient.from_env()
    if not drive:
        print("Drive ачкычтары жок")
        return 1
    fid = os.environ["SRC_FILE_ID"]
    src = OUT / "src.mp4"
    drive.download_file(fid, src)
    print("жүктөлдү:", src.stat().st_size // 1_000_000, "МБ")
    (OUT / "ffprobe.json").write_text(sh("ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(src)))
    wav = OUT / "a.wav"
    sh("ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", str(wav))
    words = asr.transcribe(wav, model="small", language=os.environ.get("LANG_CODE", "en"))
    (OUT / "words.json").write_text(json.dumps(words))
    lines, cur, t0 = [], [], 0.0
    for w, s, e in words:
        if not cur:
            t0 = s
        cur.append(w)
        if len(cur) >= 14:
            lines.append(f"[{t0:7.1f}] {' '.join(cur)}")
            cur = []
    if cur:
        lines.append(f"[{t0:7.1f}] {' '.join(cur)}")
    (OUT / "transcript.txt").write_text("\n".join(lines))
    print("\n".join(lines))
    # контакт-барактар: ар 6 секундда 1 кадр, 5×4 тор
    for i, start in enumerate(range(0, 1200, 120)):
        sh("ffmpeg", "-y", "-v", "error", "-ss", str(start), "-t", "120", "-i", str(src),
           "-vf", "fps=1/6,scale=384:-1,tile=5x4", "-frames:v", "1", "-q:v", "5", str(OUT / f"sheet_{i:02d}.jpg"))
    src.unlink()
    wav.unlink()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
