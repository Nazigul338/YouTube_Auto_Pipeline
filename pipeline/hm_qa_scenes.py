"""QA for history-map videos with full-screen archive scenes (standard 2026-12-23).

Checks (printed as a table, exit code 1 on failure):
  count    — number of scenes in story.json == number of uploaded pictures (--expected N)
  window   — each scene is 4..8 s long (+/-0.3)
  files    — every scene's picture file exists
  distinct — pictures are not duplicated
  motion   — frames 2 s apart inside the scene differ (picture is not static)
Usage: python -m pipeline.hm_qa_scenes <story.json> <video.mp4> --expected 6
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def _frame(video: str, t: float, out: Path):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=270:-1", str(out)], check=True)


def run(story_path: str, video: str, expected: int) -> bool:
    import cv2
    import numpy as np

    story = json.loads(Path(story_path).read_text())
    scenes = story.get("scenes", [])
    root = Path(story_path).parent
    ok = True
    rows = []
    c = len(scenes) == expected
    rows.append(("count", f"{len(scenes)}/{expected}", c)); ok &= c
    srcs = [s["src"] for s in scenes]
    d = len(set(srcs)) == len(srcs)
    rows.append(("distinct", "yes" if d else "DUPLICATES", d)); ok &= d
    with tempfile.TemporaryDirectory() as td:
        for i, s in enumerate(scenes, 1):
            ln = s["t1"] - s["t0"]
            w = 3.7 <= ln <= 8.3
            f = (root / s["src"]).exists()
            a, b = Path(td) / f"a{i}.png", Path(td) / f"b{i}.png"
            _frame(video, s["t0"] + 1.2, a); _frame(video, min(s["t1"] - 1.2, s["t0"] + 3.4), b)
            ia, ib = cv2.imread(str(a)), cv2.imread(str(b))
            diff = float(np.mean(np.abs(ia.astype("f") - ib.astype("f")))) if ia is not None and ib is not None and ia.shape == ib.shape else 0.0
            m = diff > 1.5
            rows.append((f"scene {i} {Path(s['src']).name}", f"{ln:.1f}s, files={'ok' if f else 'MISSING'}, motion diff={diff:.1f}", w and f and m)); ok &= (w and f and m)
    for k, v, good in rows:
        print(("PASS " if good else "FAIL ") + k + ": " + v)
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("story"); ap.add_argument("video"); ap.add_argument("--expected", type=int, required=True)
    a = ap.parse_args(); sys.exit(0 if run(a.story, a.video, a.expected) else 1)
