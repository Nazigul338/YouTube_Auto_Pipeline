"""Кыска англисче сынак видео (≈35 сек): espeak-ng диктор + синтез музыка + эффект + testsrc2 сүрөт.

Лицензия маселеси жок (баары ушул жерде синтезделет). GitHub Actions'та: apt-get install espeak-ng.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from . import media

LINES = [
    "Hello, and welcome back. Today I want to tell you a short story about courage.",
    "Last winter, a young woman named Clara decided to climb the old mountain behind her village.",
    "Everyone told her it was impossible. But she packed her bag anyway.",
    "Halfway up, the wind was so strong that she almost turned back.",
    "Then she remembered why she had started, and she kept walking.",
    "Thank you for watching. See you next time!",
]
GAP = 1.1


def espeak(line: str, w: Path) -> None:
    subprocess.run(["espeak-ng", "-v", "en-us", "-s", "155", "-w", str(w), line], check=True)


def build(out: Path, work: Path, speak=espeak) -> Path:
    work.mkdir(parents=True, exist_ok=True)
    parts, t = [], 1.0
    for i, line in enumerate(LINES):
        w = work / f"line{i}.wav"
        speak(line, w)
        parts.append((t, w))
        t += media.duration(w) + GAP
    total = round(t + 0.5, 2)
    inputs, filt = [], []
    for k, (start, w) in enumerate(parts):
        inputs += ["-i", str(w)]
        filt.append(f"[{k}:a]aresample=44100,adelay={int(start * 1000)}:all=1,apad,atrim=0:{total}[s{k}]")
    n = len(parts)
    # музыка: жумшак аккорддор (A минор → F → C → G), ар 4 сек
    c = "mod(floor(t/4),4)"
    music = (f"aevalsrc='0.05*sin(2*PI*(220-45*eq({c},1)+41*eq({c},2)-24*eq({c},3))*t)"
             "+0.035*sin(2*PI*330*t)+0.03*sin(2*PI*440*t)*(0.6+0.4*sin(2*PI*0.5*t))':s=44100:d=" + str(total))
    filt.append(f"{music},pan=stereo|c0=c0|c1=c0[mus]")
    # эффект: эшик тыкылдаганы (2 кыска шуу) фразалардын ортосунда
    knock_t = parts[2][0] - 0.7
    filt.append(f"anoisesrc=d=0.08:c=brown:a=0.6:r=44100,lowpass=f=300,adelay={int(knock_t * 1000)}:all=1,"
                f"apad,atrim=0:{total}[k1]")
    filt.append("".join(f"[s{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0[voice]")
    filt.append("[voice]pan=stereo|c0=c0|c1=c0[vs];[vs][mus][k1]amix=inputs=3:normalize=0,alimiter=limit=0.9[a]")
    media.ff(*inputs, "-f", "lavfi", "-i", f"testsrc2=s=1280x720:r=30:d={total}",
             "-filter_complex", ";".join(filt), "-map", f"{n}:v", "-map", "[a]",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-c:a", "aac", "-b:a", "160k",
             "-t", str(total), str(out))
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1]), Path(sys.argv[2])))
