"""Күлкүлүү (диалог) Reels үчүн ресурстар: ар бир фраза өз үнү/стили менен Gemini TTS → wav,
керек болсо Pixabay клиптери. Монтаж өзүнчө (tools/comedy_montage.py) жасалат.
Колдонуу: python -m poultry_ig_agent.tools.comedy_assets <deliveries/папка>  (ичинде comedy.json)"""
import json
import os
import sys
import time

from .. import video
from ..pexels import excluded_ids
from ..pixabay import make_stock

STYLE_PREFIX = "Read ONLY the text after 'TEXT:' aloud in Kyrgyz, never these instructions. Use correct Kyrgyz pronunciation (ө, ү, ң). "


def main(folder):
    cfg = json.load(open(os.path.join(folder, "comedy.json"), encoding="utf-8"))
    os.makedirs(os.path.join(folder, "audio"), exist_ok=True)
    for ln in cfg["lines"]:
        key = f"comedy_{ln['id']}"
        video.GeminiTTS.STYLES[key] = STYLE_PREFIX + ln["direction"] + "\nTEXT:\n"
        t = video.GeminiTTS(ln["voice"], style=key, allow_fallback=False)
        out = os.path.join(folder, "audio", f"{ln['id']}.wav")
        if os.path.exists(out) and not ln.get("redo"):      # мурунку run'да даяр болгону кайра жасалбайт (квота)
            print("TTS бар:", ln["id"]); continue
        for attempt in range(3):                           # бекер квота: мүнөтүнө аз суроо — 429 болсо күтөбүз
            try:
                t.synth(ln["tts_text"], out); break
            except video.VideoError as e:
                if "квота" not in str(e) or attempt == 2:
                    raise
                print("квота (429) — 65 сек күтөбүз"); time.sleep(65)
        print("TTS", ln["id"], ln["voice"], round(video.duration(out), 2), "сек")
        time.sleep(25)
    lic = []
    if cfg.get("stock"):
        os.makedirs(os.path.join(folder, "stock"), exist_ok=True)
        st = make_stock()
        st.used = set(st.used) | set(excluded_ids()) | set(cfg.get("exclude_stock_ids", []))
        for s in cfg["stock"]:
            for cand in range(s.get("candidates", 2)):
                try:
                    _, l = st.fetch(s["query"][0], 4, os.path.join(folder, "stock", f"{s['id']}_{cand}.mp4"),
                                    query=s["query"], require=s.get("require"))
                    lic.append({"shot": s["id"], "candidate": cand, **l})
                except Exception as e:   # табылбаса — монтажда колдонуучунун сүрөтү калат
                    print("сток жок:", s["id"], e)
                    break
        json.dump(lic, open(os.path.join(folder, "stock", "licenses.json"), "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main(sys.argv[1])
