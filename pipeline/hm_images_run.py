"""Stage 3: generate the illustrations of a plan with Cloudflare FLUX.1 schnell and save them as PNG.
Env: HM_PLAN (JSON: {"aspect": "9:16", "images": [{"id","prompt"}...]}), CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID.
Safety: <= MAX_IMAGES per run, one request per image (no retries), stops on quota/429, keys never printed.
Output: out/hm_images/<id>.png (+ <id>.raw.jpg) and report.json. Does not touch the video pipeline."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from . import hm_images as hi
from .cloudflare_ai import CloudflareAI, CloudflareError, QuotaError

MAX_IMAGES = 8
NEURONS_PER_IMAGE = 172.8      # measured on real runs (cf_budget.CALIBRATION)


def run(plan: dict, out: Path, cf=None) -> dict:
    aspect = plan.get("aspect", "9:16")
    items = plan.get("images") or []
    if aspect not in hi.SIZES:
        raise SystemExit(f"bad aspect {aspect!r}")
    if not 1 <= len(items) <= MAX_IMAGES:
        raise SystemExit(f"plan must have 1..{MAX_IMAGES} images, got {len(items)}")
    cf = cf or CloudflareAI.from_env(max_images=len(items))
    if cf is None:
        raise SystemExit("CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID missing")
    out.mkdir(parents=True, exist_ok=True)
    rep = {"aspect": aspect, "requested": len(items), "done": [], "failed": [], "stopped": None, "est_neurons": 0.0}
    for it in items:
        iid = "".join(c for c in str(it.get("id", "")) if c.isalnum() or c in "_-")[:40] or f"img{len(rep['done']) + 1:02d}"
        try:
            raw = cf.generate_image(it["prompt"], steps=4)
        except QuotaError as e:
            rep["stopped"] = f"quota: {e}"; break
        except (CloudflareError, KeyError) as e:
            rep["failed"].append({"id": iid, "error": str(e)[:200]}); continue
        rep["est_neurons"] += NEURONS_PER_IMAGE
        (out / f"{iid}.raw.jpg").write_bytes(raw)
        info = hi.process_image(raw, aspect, out / f"{iid}.png", focus=tuple(it.get("focus", (0.5, 0.5))))
        rep["done"].append({"id": iid, "png": f"{iid}.png", **{k: info[k] for k in ("size", "upscale")}})
    rep["est_neurons"] = round(rep["est_neurons"], 1)
    (out / "report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    return rep


if __name__ == "__main__":
    rep = run(json.loads(os.environ["HM_PLAN"]), Path("out/hm_images"))
    print(f"done={len(rep['done'])} failed={len(rep['failed'])} stopped={rep['stopped']} est_neurons={rep['est_neurons']}")
    sys.exit(0 if rep["done"] and not rep["failed"] else 1)
