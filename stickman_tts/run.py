"""Stickman видеолору үчүн Gemini TTS (күнүмдүк квотаны үнөмдөө үчүн ТОПТОЛГОН):
script.json'дун сүйлөмдөрү каармандын үнү боюнча топтолот (ар топто <= CHUNK сап), ар топ = 1 суроо.
Чыгышы: <dir>/out/<voice>_<n>.wav + chunks.json (кайсы сап кайсы топто). Сапка бөлүү кийин (Deepgram убакыт белгилери).
Текст таза берилет (TTS нускамасы окулуп калбасын) — эмоция үн тандоосунан. Ачкыч маанилери басылбайт."""
import json
import sys
import wave
from pathlib import Path

from pipeline.config import load_config
from pipeline.gemini import from_config

CHUNK = 12


def main(d: str) -> int:
    base = Path(d)
    data = json.loads((base / "script.json").read_text())
    lines = data["lines"]
    models = data.get("models")  # милдеттүү эмес: бир үндүн топтору бир моделден чыксын
    out = base / "out"
    out.mkdir(exist_ok=True)
    groups: dict[str, list[dict]] = {}
    for l in lines:
        groups.setdefault(l["voice"], []).append(l)
    chunks = []
    for v, ls in groups.items():
        for i in range(0, len(ls), CHUNK):
            part = ls[i:i + CHUNK]
            chunks.append({"file": f"{v}_{i // CHUNK + 1}.wav", "voice": v, "ids": [x["id"] for x in part],
                           "text": " ".join(x["text"] for x in part)})
    (out / "chunks.json").write_text(json.dumps(chunks, indent=1))
    gem = from_config(load_config())
    fails = 0
    for c in chunks:
        f = out / c["file"]
        if f.exists() and f.stat().st_size > 5000:
            continue
        try:
            pcm, rate = gem.tts(c["text"], voice=c["voice"], style="", variant=2, lang="English", models=models)
            with wave.open(str(f), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(pcm)
            print(f"✅ {c['file']} {c['voice']} {len(pcm) / 2 / rate:.1f}s ({len(c['ids'])} сап)")
        except Exception as e:  # noqa: BLE001
            fails += 1
            print(f"❌ {c['file']}: {str(e)[:200]}")
    print(f"бүттү: {len(chunks) - fails}/{len(chunks)} топ")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
