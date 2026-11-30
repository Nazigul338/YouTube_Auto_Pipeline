"""Испанча үн + баштапкы фон (музыка/эффекттер) → акыркы MP4 (H.264 + AAC)."""
from __future__ import annotations

from pathlib import Path

from . import media


def normalize_voice(voice: Path, out: Path, lufs: float) -> Path:
    media.ff("-i", str(voice), "-af", f"loudnorm=I={lufs}:TP=-2:LRA=9,aresample=48000",
             "-ar", "48000", "-c:a", "pcm_s16le", str(out))
    return out


def mix(background: Path, voice: Path, total: float, out: Path, cfg) -> Path:
    t = f"{total:.3f}"
    graph = (
        f"[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,apad,atrim=0:{t}[bg];"
        f"[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,apad,atrim=0:{t},asplit=2[vs][vm];"
        "[bg][vs]sidechaincompress=threshold=0.04:ratio=5:attack=20:release=400:makeup=1[bgd];"
        f"[bgd][vm]amix=inputs=2:normalize=0:duration=first,"
        f"loudnorm=I={cfg.target_lufs}:TP=-1.5:LRA=11,aresample=48000,atrim=0:{t}[out]")
    media.ff("-i", str(background), "-i", str(voice), "-filter_complex", graph, "-map", "[out]",
             "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out))
    return out


def export(video_in: Path, audio: Path, total: float, out: Path, info: dict, graph: str | None = None) -> Path:
    """graph: сүрөттү өзгөртүүчү filter_complex (күйгүзүлгөн англисче текстти алмаштыруу) — болсо кайра кодировка."""
    v = info["video"]
    if graph:
        media.ff("-i", str(video_in), "-i", str(audio), "-filter_complex", graph, "-map", "[v]", "-map", "1:a:0",
                 "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
                 "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{total:.3f}",
                 "-movflags", "+faststart", str(out))
        return out
    copy = v and v["codec"] == "h264" and v.get("pix_fmt") in ("yuv420p", "yuvj420p")
    vargs = ["-c:v", "copy"] if copy else ["-c:v", "libx264", "-preset", "medium", "-crf", "18",
                                           "-pix_fmt", "yuv420p"]
    media.ff("-i", str(video_in), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", *vargs,
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{total:.3f}",
             "-movflags", "+faststart", str(out))
    return out
