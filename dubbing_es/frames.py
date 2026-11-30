"""Диагностика: кирүү видеосунан бир нече кадр (JPG) алып, Drive'га `<аты>/_frames/` жүктөйт."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import media


def extract(video: Path, times: list[float], out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    res = []
    for t in times:
        p = out / f"frame_{t:07.2f}.jpg"
        # -ss -i'ден КИЙИН: так (декоддоп издейт) — киргизүү алдындагы издөө кээ бир файлдарда туура эмес кадр берген
        media.ff("-i", str(video), "-ss", f"{t:.2f}", "-frames:v", "1", "-vf", "scale=960:-2", "-q:v", "3", str(p))
        res.append(p)
    return res


def gaps(video: Path, min_gap: float = 0.5) -> list[tuple[float, float]]:
    """Декоддолгон кадрлардын ортосундагы тешиктер (убакыт белгиси бузук жерлер)."""
    out = media.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=pts_time",
                     "-of", "csv=p=0", str(video)], "ffprobe")
    ts = [float(x) for x in out.split() if x.replace(".", "", 1).isdigit()]
    return [(a, b) for a, b in zip(ts, ts[1:]) if b - a > min_gap], len(ts)


if __name__ == "__main__":
    print(json.dumps([str(p) for p in extract(Path(sys.argv[1]), [float(x) for x in sys.argv[3:]], Path(sys.argv[2]))]))
