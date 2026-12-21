"""Cloudflare FLUX.1 schnell: ONE historical illustration test (separate from cf_probe; ar suroo = 1 image, max 1).
Env: CF_PROMPT (optional). Output out/cf_history_test/{hist.jpg,hist.png,crop_916.png,crop_169.png,meta.json}. No secrets printed."""
import io, json, os
from pathlib import Path
from PIL import Image
from .cloudflare_ai import CloudflareAI

PROMPT = os.environ.get("CF_PROMPT") or (
    "Antique 18th-century naval engraving, sepia ink on aged parchment: a fleet of wooden sailing warships "
    "approaching a fortified Caribbean harbour at dawn, stone fortress with cannons on a hill, dramatic cloudy sky, "
    "tiny distant figures only, no close-up faces, no text, no letters, no logos, no flags with writing")
out = Path("out/cf_history_test"); out.mkdir(parents=True, exist_ok=True)
cf = CloudflareAI.from_env(max_images=1)
if cf is None:
    raise SystemExit("CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID missing")
data = cf.generate_image(PROMPT, steps=4)
kind = "png" if data[:8] == b"\x89PNG\r\n\x1a\n" else "jpeg" if data[:3] == b"\xff\xd8\xff" else "unknown"
im = Image.open(io.BytesIO(data)); im.load(); im = im.convert("RGB"); w, h = im.size
(out / "hist.jpg").write_bytes(data)
im.save(out / "hist.png", optimize=True)
im.crop(((w - 576) // 2, 0, (w - 576) // 2 + 576, h)).resize((1080, 1920), Image.LANCZOS).save(out / "crop_916.png")
im.crop((0, (h - 576) // 2, w, (h - 576) // 2 + 576)).resize((1920, 1080), Image.LANCZOS).save(out / "crop_169.png")
json.dump({"prompt": PROMPT, "native_format": kind, "size": [w, h], "bytes": len(data), "est_neurons": 172.8}, open(out / "meta.json", "w"), indent=1)
print(f"OK native={kind} size={w}x{h} bytes={len(data)}")
