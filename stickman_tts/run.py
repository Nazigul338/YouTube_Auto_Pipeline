"""Stickman видеолору үчүн Gemini TTS: script.json'дун ар сабы үчүн өз үнү/эмоциясы менен mp3.
Колдонуу: python -m stickman_tts.run stickman_tts/<name>  -> <dir>/out/<id>.mp3 + report.json
Секреттердин маанилери эч качан басылбайт."""
import json
import subprocess
import sys
import time
from pathlib import Path

from pipeline.config import load_config
from pipeline.gemini import from_config


def main(d: str) -> int:
    base = Path(d)
    script = json.loads((base / "script.json").read_text())
    out = base / "out"
    out.mkdir(exist_ok=True)
    gem = from_config(load_config())
    report, fails = [], 0
    for l in script["lines"]:
        f = out / f"{l['id']}.mp3"
        if f.exists() and f.stat().st_size > 1000:
            continue
        # Gemini TTS: «Say <стиль>:» + таза текст (нускама окулуп калбасын деп кыска жана табигый)
        prompt = f"Say in a {l['style']} voice: {l['text']}"
        try:
            pcm, rate = gem.tts(prompt, voice=l["voice"], style=l["style"], variant=2, lang="English")
            raw = out / f"{l['id']}.pcm"
            raw.write_bytes(pcm)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", str(raw),
                            "-c:a", "libmp3lame", "-q:a", "2", str(f)], check=True)
            raw.unlink()
            report.append({"id": l["id"], "voice": l["voice"], "ok": True, "sec": round(len(pcm) / 2 / rate, 2)})
            print(f"✅ {l['id']} {l['voice']} {report[-1]['sec']}s")
        except Exception as e:  # noqa: BLE001
            fails += 1
            report.append({"id": l["id"], "ok": False, "error": str(e)[:300]})
            print(f"❌ {l['id']}: {str(e)[:200]}")
            time.sleep(3)
    (out / "report.json").write_text(json.dumps(report, indent=1))
    print(f"бүттү: {len(report) - fails} ийгиликтүү, {fails} ката")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
