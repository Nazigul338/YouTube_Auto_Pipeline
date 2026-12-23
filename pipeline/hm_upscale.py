"""4× upscale of small archive crops (history-map videos) with a free ONNX ESRGAN model (4xNomosWebPhoto, CPU, tiled).

Model: https://huggingface.co/nesaorg/4xNomosWebPhoto_esrgan_fp32_opset17 (downloaded once to ~/.cache/yta/hm/).
Output is resized to `target_w` (default 1620 px, i.e. 1.5× the 1080 px screen width) with Lanczos.
Usage: python -m pipeline.hm_upscale in.png out.png [target_w]
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

MODEL_URL = "https://huggingface.co/nesaorg/4xNomosWebPhoto_esrgan_fp32_opset17/resolve/main/4xNomosWebPhoto_esrgan_fp32_opset17.onnx"
MODEL = Path.home() / ".cache" / "yta" / "hm" / "nomos4x.onnx"


def ensure_model() -> Path:
    if MODEL.exists() and MODEL.stat().st_size > 50_000_000:
        return MODEL
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(MODEL_URL, MODEL)
    return MODEL


def upscale(img_path: Path, out_path: Path, target_w: int = 1620, tile: int = 128, pad: int = 12) -> tuple[int, int]:
    import cv2
    import numpy as np
    import onnxruntime as ort

    sess = ort.InferenceSession(str(ensure_model()), providers=["CPUExecutionProvider"])
    name = sess.get_inputs()[0].name
    bgr = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"сүрөт ачылган жок: {img_path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    h, w = rgb.shape[:2]
    out = np.zeros((h * 4, w * 4, 3), np.float32)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            y0, x0 = max(0, y - pad), max(0, x - pad)
            y1, x1 = min(h, y + tile + pad), min(w, x + tile + pad)
            t = rgb[y0:y1, x0:x1].transpose(2, 0, 1)[None]
            r = sess.run(None, {name: t})[0][0].transpose(1, 2, 0)
            ys, xs = (y - y0) * 4, (x - x0) * 4
            ye, xe = ys + min(tile, h - y) * 4, xs + min(tile, w - x) * 4
            out[y * 4:y * 4 + (ye - ys), x * 4:x * 4 + (xe - xs)] = r[ys:ye, xs:xe]
    out = (np.clip(out, 0, 1) * 255).astype(np.uint8)
    nh = round(out.shape[0] * target_w / out.shape[1])
    out = cv2.resize(out, (target_w, nh), interpolation=cv2.INTER_AREA if out.shape[1] > target_w else cv2.INTER_CUBIC)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
    return out.shape[1], out.shape[0]


if __name__ == "__main__":
    a, b = Path(sys.argv[1]), Path(sys.argv[2])
    print(upscale(a, b, int(sys.argv[3]) if len(sys.argv) > 3 else 1620))
