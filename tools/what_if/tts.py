"""What If дикторунун үнү (Gemini TTS). Бөлүм боюнча; натыйжа run'дын artifact'ы гана."""
import json
import os
import sys
import time
from pathlib import Path

from pipeline.history_map_tts import pcm_to_wav, synth

HERE = Path(__file__).parent / os.environ.get("EPISODE", "wi10")
key = os.environ.get("HISTORY_MAP_GEMINI_API_KEY", "").strip()
want = (HERE / "tts_request.txt").read_text().split()
sections = json.loads((HERE / "narration.json").read_text(encoding="utf-8"))
out = Path("out/what_if_tts")
out.mkdir(parents=True, exist_ok=True)
failed = []
for n in map(int, want):
    for attempt in range(3):
        try:
            pcm, model = synth(sections[n]["text"], "Algenib", "", key, ["gemini-3.8-flash-tts"])
            (out / f"s{n}.wav").write_bytes(pcm_to_wav(pcm))
            print(f"✅ {n}: {len(pcm) / 48000:.1f} s ({model})", flush=True)
            break
        except Exception as e:
            print(f"⚠️ {n}: {str(e)[:400]}", flush=True)
            if attempt == 2:
                failed.append(n)
            else:
                time.sleep(45)
    time.sleep(20)
print("failed:", failed)
sys.exit(1 if failed else 0)
