"""History-map AI illustrations (stage 2): offline helpers, no network and no secrets.

  process_image(raw, aspect, out_path)  -> PNG at 1080x1920 (9:16) or 1920x1080 (16:9); trims the engraving
                                           border/caption margin first (FLUX adds fake lettering there)
  build_prompt(subject, aspect, style)  -> English FLUX prompt with composition for the aspect and safety clauses
  plan_from_story(story, max_images)    -> which story beats get an illustration (uses each beat's English `note`)

Generation itself stays in pipeline.cloudflare_ai (budget-checked, one image per call). Nothing here touches
the Remotion map engine; a plan is plain JSON (`images_plan.json`)."""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080)}
TRIM = 0.07           # fraction removed on every side before cropping (border + fake caption)

STYLES = {
    "engraving": "antique 18th-century copper engraving, sepia ink on aged parchment, fine hatching",
    "oil": "19th-century romantic oil painting, muted earth tones, dramatic light, visible brush strokes",
    "etching": "old black-and-white etching with cross-hatching, pale paper, high contrast",
}
COMPOSITION = {   # FLUX makes square images that are cropped later: keep ALL important content in the central column
    "9:16": ("tall vertical composition, the single main subject exactly in the centre of the frame, symmetrical, "
             "everything important within the middle 50% of the width, plain empty margins left and right"),
    "16:9": ("wide cinematic composition, the main subject in the centre, everything important within the middle 50% "
             "of the height, plain empty margins above and below"),
}
AVOID = "not a cartoon, not a comic, not 3D, not digital art, realistic proportions, historically plausible"
SAFETY = ("tiny distant figures only, no close-up faces, no portraits of real people, no text, no letters, "
          "no captions, no logos, no flags with writing, no modern objects")


def build_prompt(subject: str, aspect: str = "9:16", style: str = "engraving") -> str:
    if aspect not in SIZES:
        raise ValueError(f"aspect must be one of {sorted(SIZES)}")
    subject = " ".join(str(subject).split()).strip(" .")
    if not subject:
        raise ValueError("empty subject")
    p = f"{COMPOSITION[aspect]}. {STYLES.get(style, STYLES['engraving'])}: {subject}. {AVOID}. {SAFETY}"
    return p[:2048]


def process_image(raw: bytes, aspect: str, out_path, focus: tuple[float, float] = (0.5, 0.5), trim: float = TRIM) -> dict:
    """Decode any image bytes, trim margins, crop to the aspect around `focus` (0..1), resize, save PNG."""
    from PIL import Image
    tw, th = SIZES[aspect]
    im = Image.open(io.BytesIO(raw)); im.load(); im = im.convert("RGB")
    w, h = im.size
    dx, dy = int(w * trim), int(h * trim)
    im = im.crop((dx, dy, w - dx, h - dy)); w, h = im.size
    ratio = tw / th
    cw, ch = (int(h * ratio), h) if w / h > ratio else (w, int(w / ratio))
    fx, fy = min(1, max(0, focus[0])), min(1, max(0, focus[1]))
    x0 = int(round((w - cw) * fx)); y0 = int(round((h - ch) * fy))
    out = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((tw, th), Image.LANCZOS)
    out_path = Path(out_path); out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path, format="PNG", optimize=True)
    return {"path": str(out_path), "size": [tw, th], "source_crop": [cw, ch], "upscale": round(tw / cw, 2)}


def clean_note(note: str) -> str:
    """Beat notes are editor comments ('Hook 2: ...'); keep only the scene description."""
    return re.sub(r"^\s*(Hook\s*\d*|Finale|Note)\s*:\s*", "", str(note)).strip()


def plan_from_story(story: dict, max_images: int = 6, min_gap: float = 6.0, aspect: str = "9:16", style: str = "engraving") -> dict:
    """Pick up to `max_images` beats (spread over the video, >= min_gap s apart). Each beat's English `note`
    is the subject. Map-only beats are kept: an illustration is an insert, not a replacement for the map."""
    beats = [b for b in story.get("beats", []) if b.get("note") and (b.get("end") or 0) - b["start"] >= 2.0]
    dur = float(story.get("durationSec") or (beats[-1]["end"] if beats else 0))
    # skip the hook (first 4 s: the map must hook the viewer) and the last 2 s
    cand = [b for b in beats if b["start"] >= 4.0 and (b["end"] or dur) <= dur - 2.0]
    # prefer beats that name a place/year (bigText or pins) - they are the most illustratable moments
    score = lambda b: (2 if b.get("bigText") else 0) + (1 if b.get("pins") else 0) + (1 if b.get("mode") == "scene" else 0)
    chosen: list[dict] = []
    for b in sorted(cand, key=lambda b: (-score(b), b["start"])):
        if all(abs(b["start"] - c["start"]) >= min_gap for c in chosen):
            chosen.append(b)
        if len(chosen) >= max_images:
            break
    chosen.sort(key=lambda b: b["start"])
    items = []
    for i, b in enumerate(chosen, 1):
        subj = clean_note(b["note"])
        items.append({"id": f"img{i:02d}", "t0": round(b["start"], 2), "t1": round(min(b["end"], b["start"] + 4.0), 2),
                      "subject": subj, "prompt": build_prompt(subj, aspect, style), "aspect": aspect})
    return {"duration": dur, "aspect": aspect, "style": style, "count": len(items), "est_neurons": round(len(items) * 172.8, 1), "images": items}


if __name__ == "__main__":      # python -m pipeline.hm_images story.json [max] [9:16|16:9]
    import sys
    st = json.load(open(sys.argv[1]))
    print(json.dumps(plan_from_story(st, int(sys.argv[2]) if len(sys.argv) > 2 else 6, aspect=sys.argv[3] if len(sys.argv) > 3 else "9:16"), indent=1, ensure_ascii=False))
