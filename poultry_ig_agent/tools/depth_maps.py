"""Статикалык сүрөттөрдүн тереңдик карталары (2.5D параллакс үчүн). GitHub Actions'та гана (модель HuggingFace'тен жүктөлөт).
Колдонуу: python -m poultry_ig_agent.tools.depth_maps <папка>  → ар <аты>.png жанына <аты>_depth.png (8 бит, 255 = жакын).
Модель: pipeline.depth_layers (Depth Anything V2 Small, ONNX, Apache-2.0). Жүктөлбөсө — эвристика (отчетто көрсөтүлөт)."""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def main(folder):
    import numpy as np
    from PIL import Image
    from poultry_ig_agent import depthlib as dl
    path = dl.ensure_model()
    model = dl.DepthModel(path)
    info = {"model": model.kind, "files": []}
    for p in sorted(glob.glob(os.path.join(folder, "*.png"))):
        if p.endswith("_depth.png"):
            continue
        rgb = np.asarray(Image.open(p).convert("RGB"))
        d = model.depth(rgb)
        Image.fromarray((np.clip(d, 0, 1) * 255).astype("uint8")).save(p[:-4] + "_depth.png")
        info["files"].append(os.path.basename(p))
        print("✅", os.path.basename(p), rgb.shape, model.kind)
    json.dump(info, open(os.path.join(folder, "depth_report.json"), "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main(sys.argv[1])
