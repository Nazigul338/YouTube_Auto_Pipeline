"""python -m dubbing_es INPUT.mp4 OUT_DIR"""
import argparse
import sys
from pathlib import Path

from .config import DubConfig
from .pipeline import dub


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="English → Spanish video dubbing")
    ap.add_argument("video", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--voice-id")
    ap.add_argument("--whisper-model")
    a = ap.parse_args(argv)
    cfg = DubConfig()
    if a.voice_id:
        cfg.voice_id = a.voice_id
    if a.whisper_model:
        cfg.whisper_model = a.whisper_model
    rep = dub(a.video, a.out, cfg)
    return 0 if rep["status"] == "READY" else 1


if __name__ == "__main__":
    sys.exit(main())
