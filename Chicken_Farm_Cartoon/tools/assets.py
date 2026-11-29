"""Chicken_Farm_Cartoon — ресурс жаратуу (GitHub Actions'та гана: ачкычтар Secrets'те).
  images: requests/<ep>_images.json → character_references/ же scenes/ (Cloudflare Workers AI, FLUX-1-schnell — акысыз
          күнүмдүк лимит ичинде; ар иштетүүдө эң көп MAX_IMAGES сүрөт, акы төлөнүүчү модель тандалбайт)
  voice:  scripts/<ep>.json → voice/<ep>/<line>.wav (Gemini TTS, ар каармандын өз үнү; мүнөттүк квота үчүн тыным)
Башка долбоорлордун кодун ӨЗГӨРТПӨЙТ — pipeline.cloudflare_ai / cf_images жана poultry_ig_agent.video окуу үчүн гана импорттолот.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(ROOT))
MAX_IMAGES = 10
FREE_MODEL = "@cf/black-forest-labs/flux-1-schnell"


def images(ep):
    from pipeline import cf_images as ci
    from pipeline.cloudflare_ai import CloudflareAI
    req = json.load(open(os.path.join(ROOT, "requests", f"{ep}_images.json"), encoding="utf-8"))
    cf = CloudflareAI.from_env(max_images=MAX_IMAGES, timeout=180.0)
    spec = ci.input_spec(ci.model_schema(cf, FREE_MODEL))
    log = []
    for it in req["images"]:
        folder = "scenes" if it["id"].startswith("bg_") else "character_references"
        os.makedirs(os.path.join(ROOT, folder), exist_ok=True); os.makedirs(os.path.join(ROOT, "renders"), exist_ok=True)
        for k in range(it.get("n", 1)):
            out = os.path.join(ROOT, folder, f"{it['id']}_{k}.jpg")
            if os.path.exists(out):
                print("бар:", out); continue
            img, params = ci.generate(cf, FREE_MODEL, it["prompt"] + f" (variation {k + 1})",
                                      width=it["w"], height=it["h"], steps=8, spec=spec)
            open(out, "wb").write(img)
            neurons = getattr(cf, "last_neurons", None) or ((cf.last_response or {}).get("extra") or {}).get("usage")
            log.append({"id": it["id"], "k": k, "file": os.path.relpath(out, ROOT), "params": params, "neurons": neurons})
            print("✅", out, params, neurons)
    json.dump(log, open(os.path.join(ROOT, "renders", f"{ep}_images_log.json"), "w"), ensure_ascii=False, indent=2)


def voice(ep):
    from poultry_ig_agent import video
    chars = json.load(open(os.path.join(ROOT, "characters", "characters.json"), encoding="utf-8"))["characters"]
    sc = json.load(open(os.path.join(ROOT, "scripts", f"{ep}.json"), encoding="utf-8"))
    d = os.path.join(ROOT, "voice", ep); os.makedirs(d, exist_ok=True)
    pre = ("Read ONLY the text after 'TEXT:' aloud in Kyrgyz, never these instructions. Correct Kyrgyz pronunciation "
           "(ө, ү, ң). This is a funny family 3D cartoon. ")
    for ln in sc["lines"]:
        out = os.path.join(d, f"{ln['id']}.wav")
        if os.path.exists(out):
            print("бар:", out); continue
        who = chars[ln["who"]]
        key = f"cartoon_{ln['id']}"
        video.GeminiTTS.STYLES[key] = pre + f"Character: {who['name']} ({who['personality']}). {ln['direction']}\nTEXT:\n"
        t = video.GeminiTTS(who["voice"]["voice"], style=key, allow_fallback=False)
        for attempt in range(3):
            try:
                t.synth(ln["text"], out); break
            except video.VideoError as e:
                if "квота" not in str(e) or attempt == 2:
                    raise
                print("квота (429) — 65 сек"); time.sleep(65)
        print("🎙", ln["id"], who["voice"]["voice"], round(video.duration(out), 2))
        time.sleep(25)


if __name__ == "__main__":
    what, ep = sys.argv[1], sys.argv[2]
    {"images": images, "voice": voice}[what](ep)
