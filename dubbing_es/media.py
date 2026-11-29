"""FFmpeg/ffprobe жардамчылары."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np


class DubError(Exception):
    """Дубляж токтоду (себеби билдирүүдө)."""


def run(cmd: list[str], what: str = "ffmpeg") -> str:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        tail = "\n".join(p.stderr.strip().splitlines()[-12:])
        raise DubError(f"{what} катасы (код {p.returncode}):\n{tail}")
    return p.stdout


def ff(*args: str, what: str = "ffmpeg") -> str:
    return run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], what)


def probe(path: Path) -> dict:
    out = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams",
               str(path)], "ffprobe")
    return json.loads(out)


def stream_info(path: Path) -> dict:
    """{'video': {...}|None, 'audio': {...}|None, 'format_duration': float}"""
    info = probe(path)
    res: dict = {"video": None, "audio": None,
                 "format_duration": float(info.get("format", {}).get("duration", 0) or 0)}
    for s in info.get("streams", []):
        t = s.get("codec_type")
        if t in ("video", "audio") and res[t] is None:
            if s.get("disposition", {}).get("attached_pic"):
                continue
            d = s.get("duration")
            if d is None:
                d = s.get("tags", {}).get("DURATION")
                if d and ":" in d:
                    h, m, sec = d.split(":")
                    d = int(h) * 3600 + int(m) * 60 + float(sec)
            res[t] = {"codec": s.get("codec_name"), "duration": float(d or res["format_duration"]),
                      "pix_fmt": s.get("pix_fmt"), "width": s.get("width"), "height": s.get("height"),
                      "sample_rate": s.get("sample_rate"), "channels": s.get("channels"),
                      "fps": s.get("avg_frame_rate")}
    return res


def decode(path: Path, sr: int, channels: int = 1, af: str | None = None) -> np.ndarray:
    """Аудиону float32 массив катары окуйт: (n,) моно же (n, ch)."""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path), "-vn"]
    if af:
        cmd += ["-af", af]
    cmd += ["-ac", str(channels), "-ar", str(sr), "-f", "f32le", "-"]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0:
        raise DubError(f"аудио декоддолгон жок: {path.name}: {p.stderr.decode()[-400:]}")
    a = np.frombuffer(p.stdout, dtype=np.float32).copy()
    return a if channels == 1 else a.reshape(-1, channels)


def write_wav(path: Path, audio: np.ndarray, sr: int) -> Path:
    ch = 1 if audio.ndim == 1 else audio.shape[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(sr),
                        "-ac", str(ch), "-i", "-", "-c:a", "pcm_s16le", str(path)],
                       input=np.ascontiguousarray(audio, dtype=np.float32).tobytes(), capture_output=True)
    if p.returncode != 0:
        raise DubError(f"wav жазылган жок: {p.stderr.decode()[-300:]}")
    return path


def duration(path: Path) -> float:
    i = stream_info(path)
    s = i["audio"] or i["video"]
    return s["duration"] if s else i["format_duration"]


def loudness(path: Path) -> float:
    """Integrated LUFS (ebur128)."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
                        "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True)
    val = None
    for line in p.stderr.splitlines():
        line = line.strip()
        if line.startswith("I:") and "LUFS" in line:
            val = float(line.split()[1])
    return val if val is not None else float("nan")
