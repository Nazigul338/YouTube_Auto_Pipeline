"""Диктор + өзүбүз синтездеген музыка жана эффекттер (лицензия маселеси жок). Колдонуу: audio.py <workdir>"""
import json
import subprocess
import sys
import wave

import numpy as np

W, SR = sys.argv[1], 48000
data = json.load(open(W + "/words.json"))
shots = json.load(open(W + "/timeline.json"))["shots"]
N = int(data["end"] * SR)
rng = np.random.default_rng(10)


def load(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).copy()


voice = np.zeros(N, np.float32)


def put(buf, at, sig, gain=1.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    sig = sig[: len(buf) - i]
    buf[i:i + len(sig)] += sig * gain


for i, off in enumerate(data["offs"]):
    a = load(f"{W}/tts/s{i}.wav")
    if i == 3 and data.get("cut3"):
        a = a[int(data["cut3"] * SR):]
    a *= 0.11 / max(1e-6, np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2)))
    put(voice, off, a)


def t_(d):
    return np.arange(int(d * SR)) / SR


def env(sig, attack=0.005, release=0.1):
    n = len(sig)
    e = np.ones(n)
    a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    e[:a] = np.linspace(0, 1, a)
    e[n - r:] *= np.linspace(1, 0, r)
    return sig * e


def noise(d, smooth):
    x = rng.standard_normal(int(d * SR))
    if smooth > 1:
        x = np.convolve(x, np.ones(smooth) / smooth, mode="same") * np.sqrt(smooth)
    return x


def tone(f, d, decay=3.0):
    t = t_(d)
    return env(np.sin(2 * np.pi * f * t) * np.exp(-decay * t))


def thump(f0=110, f1=40, d=0.45):
    t = t_(d)
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    return env(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7))


def whoosh(d=0.34):
    x = noise(d, 12)
    return env(x * np.sin(np.linspace(0, np.pi, len(x))) ** 2)


def crack(d=0.5):
    x = noise(d, 2) * np.exp(-t_(d) * 14)
    for k in (0.03, 0.09, 0.17):
        put(x, k, noise(0.04, 1) * np.exp(-t_(0.04) * 90), 1.2)
    return x + np.pad(thump(), (0, max(0, len(x) - len(thump()))))[: len(x)] * 0.8


SFX = {
    "pop": lambda: env(np.sin(2 * np.pi * np.cumsum(np.linspace(380, 900, int(.09 * SR))) / SR), .003, .05),
    "crack": crack, "bigcrack": lambda: crack(1.1) * 1.4, "thud": thump,
    "hit": lambda: thump(90, 32, 1.1) * 1.3, "bark": lambda: env(np.tanh(3 * np.sin(2 * np.pi * np.cumsum(np.linspace(520, 260, int(.16 * SR))) / SR)) * .6 + noise(.16, 6) * .3),
    "scratch": lambda: env(noise(.45, 3) * (0.6 + 0.4 * np.sin(2 * np.pi * 14 * t_(.45))), .02, .1) * .35,
    "rise": lambda: env(np.sin(2 * np.pi * np.cumsum(np.linspace(180, 720, int(1.1 * SR))) / SR) * np.linspace(0, 1, int(1.1 * SR)), .05, .08) * .5,
    "splash": lambda: env(noise(.9, 4) * np.exp(-t_(.9) * 5), .01, .2),
    "moo": lambda: env(np.tanh(2 * np.sin(2 * np.pi * np.cumsum(np.linspace(150, 108, int(.9 * SR))) / SR)), .08, .25) * .45,
    "cheer": lambda: env(noise(1.6, 9) * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * t_(1.6))), .2, .7) * .5,
    "heart": lambda: np.concatenate([thump(70, 40, .22), thump(60, 36, .3) * .7]),
    "creak": lambda: env(np.sign(np.sin(2 * np.pi * np.cumsum(90 + 40 * np.sin(2 * np.pi * 2.2 * t_(.9))) / SR)) * noise(.9, 20), .05, .2) * .5,
    "thunder": lambda: env(noise(2.6, 220) * np.exp(-t_(2.6) * 1.3), .08, .8),
    "click": lambda: env(noise(.05, 1) * np.exp(-t_(.05) * 120), .001, .01),
    "chime": lambda: tone(1318, 1.4) * .5 + tone(1975, 1.4) * .25,
}
GAIN = {"pop": .16, "crack": .22, "bigcrack": .3, "thud": .28, "hit": .34, "bark": .12, "scratch": .18, "rise": .14,
        "splash": .14, "moo": .14, "cheer": .12, "heart": .3, "creak": .12, "thunder": .3, "click": .2, "chime": .14}

fx = np.zeros(N, np.float32)
prev = None
for s in shots:
    if prev and prev["bg"] != s["bg"]:
        put(fx, max(0, s["t0"] - .12), whoosh(), .11)
    for off, name in s["sfx"]:
        put(fx, s["t0"] + off, SFX[name](), GAIN[name])
    prev = s


def span(prefix_a, prefix_b=None):
    a = next(s["t0"] for s in shots if s["at"] == prefix_a)
    b = next(s["t0"] for s in shots if s["at"] == prefix_b) if prefix_b else data["end"]
    return a, b


def ambience(a, b, sig, gain):
    seg = env(sig[: int((b - a) * SR)], 1.0, 1.0)
    put(fx, a, seg, gain)


def rain(d):
    return noise(d, 3) * (0.85 + 0.15 * np.sin(2 * np.pi * .23 * t_(d)))


a, b = span("0:the first person", "0:you do not connect")
ambience(a, b, rain(b - a), .012)
a, b = span("4:it rains for", "5:he insists")
ambience(a, b, rain(b - a), .011)

# ── музыка: ар бөлүмдүн маанайына жараша өз аккорддору, темпи жана тембри
NOTE = lambda n: 440 * 2 ** ((n - 69) / 12)
MOODS = [  # аккорддор (MIDI), бир аккорддун узактыгы, арпеджио кадамы, күч
    ([[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 55, 59]], 3.6, .45, .8),
    ([[57, 60, 64], [50, 53, 57], [52, 56, 59], [57, 60, 64]], 3.0, .375, .9),
    ([[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]], 2.4, .3, 1.0),
    ([[50, 53, 57], [46, 50, 53], [48, 51, 55], [45, 49, 52]], 3.2, .4, .85),
    ([[45, 48, 52], [44, 48, 51], [41, 45, 48], [43, 47, 50]], 4.0, .0, 1.0),
    ([[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]], 4.6, .766, .8),
    ([[60, 64, 67], [65, 69, 72], [57, 60, 64], [55, 59, 62]], 3.6, .45, .85),
]
music = np.zeros(N, np.float32)
starts = [0] + [next(s["t0"] for s in shots if s["sec"] == i) for i in range(1, 7)] + [data["end"]]
for sec, (chords, bar, step, power) in enumerate(MOODS):
    a, b = starts[sec], starts[sec + 1]
    part = np.zeros(int((b - a) * SR) + SR, np.float32)
    for k in range(int((b - a) / bar) + 1):
        chord = chords[k % len(chords)]
        t = t_(bar + .4)
        for n in chord:
            f = NOTE(n)
            pad = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.004 * t) + .18 * np.sin(4 * np.pi * f * t))
            put(part, k * bar, env(pad, .6, .9), .011)
        put(part, k * bar, env(np.sin(2 * np.pi * NOTE(chord[0] - 12) * t), .3, .8), .022)
        if step:
            for j in range(int(bar / step)):
                n = chord[[0, 1, 2, 1][j % 4]] + 12
                put(part, k * bar + j * step, tone(NOTE(n), .9, 5.5), .022 if j % 4 == 0 else .015)
        else:  # кооптуу бөлүм: жүрөктүн согушундай ыргак
            for j in range(int(bar / 1.0)):
                put(part, k * bar + j * 1.0, thump(62, 38, .3), .075)
    part = env(part[: int((b - a) * SR)], 1.2, 1.6)
    put(music, a, part, power)

# жашыруун суроо учурунда (биринин ысымын тандоо) музыка дээрлик тынат
a, b = span("4:you look at", "4:the beam goes")
music[int(a * SR):int(b * SR)] *= .25

# диктор сүйлөгөндө музыка басылат
win = int(.25 * SR)
level = np.convolve((np.abs(voice) > .015).astype(np.float32), np.ones(win) / win, mode="same")
duck = 1 - .55 * np.clip(level * 2.5, 0, 1)
mix = voice + music * duck * .85 + fx * (1 - .25 * np.clip(level * 2.5, 0, 1))
mix = np.tanh(mix * 1.1) / 1.1
with wave.open(W + "/mix_raw.wav", "wb") as w:
    w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", W + "/mix_raw.wav", "-af", "pan=stereo|c0=c0|c1=c0,volume=6dB,alimiter=limit=0.55:attack=3:release=60:level=false",
                "-ar", "48000", "-ac", "2", W + "/mix.wav"], check=True)
print("audio ok", round(N / SR, 1), "s")
