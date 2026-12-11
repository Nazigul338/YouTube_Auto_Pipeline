"""Тереңдик модели жана 3 катмарга бөлүү — poultry'нун ӨЗ көчүрмөсү (негизги `pipeline` пакети менен байланыш жок: долбоорлор өзүнчө).
Булак: pipeline/depth_layers.py (2026-11-28, Depth Anything V2 Small ONNX, Apache-2.0) — кичине өзгөртүүлөр менен көчүрүлдү.
Модель HuggingFace'тен GitHub Actions'та гана жүктөлөт (бул контейнерде домен бөгөттөлгөн)."""
from __future__ import annotations

import os
from pathlib import Path

MODEL_URL = "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx"
MODEL_NAME = "depth-anything-v2-small (ONNX)"
CACHE = Path(os.environ.get("POULTRY_DEPTH_MODEL") or Path.home() / ".cache" / "poultry" / "depth_anything_v2_small.onnx")
SIZE = 518
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)


def ensure_model(log=print) -> Path | None:
    if CACHE.exists() and CACHE.stat().st_size > 10_000_000:
        return CACHE
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        tmp = CACHE.with_suffix(".part")
        urllib.request.urlretrieve(MODEL_URL, tmp)
        tmp.rename(CACHE)
        return CACHE
    except Exception as e:
        log(f"⚠️ тереңдик модели жүктөлгөн жок ({type(e).__name__}) — fallback тереңдик")
        return None


class DepthModel:
    def __init__(self, path: Path | None):
        self.path = path
        self.sess = None
        if path is not None:
            import onnxruntime as ort

            self.sess = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
            self.inp = self.sess.get_inputs()[0].name

    @property
    def kind(self) -> str:
        return MODEL_NAME if self.sess is not None else "fallback (эвристика)"

    def depth(self, rgb):
        """rgb: HxWx3 uint8 → HxW float32, 0..1 (1 = жакын)."""
        import cv2
        import numpy as np

        h, w = rgb.shape[:2]
        if self.sess is None:
            return fallback_depth(h, w)
        x = cv2.resize(rgb, (SIZE, SIZE), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
        x = (x - np.array(MEAN, np.float32)) / np.array(STD, np.float32)
        x = x.transpose(2, 0, 1)[None]
        d = self.sess.run(None, {self.inp: x})[0]
        d = np.squeeze(d).astype(np.float32)
        d = cv2.resize(d, (w, h), interpolation=cv2.INTER_CUBIC)
        lo, hi = np.percentile(d, 2), np.percentile(d, 98)
        return np.clip((d - lo) / max(1e-6, hi - lo), 0, 1)


def fallback_depth(h: int, w: int):
    import numpy as np

    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    ground = ys / h                                           # ылдый — жакыныраак
    centre = np.exp(-(((xs - w / 2) / (0.22 * w)) ** 2 + ((ys - h * 0.55) / (0.32 * h)) ** 2))
    return np.clip(0.55 * ground + 0.6 * centre, 0, 1)


def _feather(mask, px: int):
    import cv2

    k = max(3, px | 1)
    return cv2.GaussianBlur(mask.astype("float32"), (k, k), 0)


def _inpaint(rgb, mask, scale: float = 0.5):
    """Маска ичин курчап турган фон менен толтурат (кичирейтилип эсептелет — тез)."""
    import cv2
    import numpy as np

    h, w = mask.shape
    small = cv2.resize(rgb, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    m = cv2.resize((mask > 0).astype(np.uint8) * 255, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST)
    filled = cv2.inpaint(small, m, 9, cv2.INPAINT_TELEA)
    filled = cv2.resize(filled, (w, h), interpolation=cv2.INTER_CUBIC)
    out = rgb.copy()
    out[mask > 0] = filled[mask > 0]
    return out


def split(rgb, depth, near_q: float = 0.80, mid_q: float = 0.50) -> dict:
    """→ {"bg": rgb, "mid": rgba, "near": rgba, "coverage": {...}, "thresholds": [...]}"""
    import cv2
    import numpy as np

    t_near, t_mid = float(np.quantile(depth, near_q)), float(np.quantile(depth, mid_q))
    near = depth >= t_near
    mid = depth >= t_mid
    # ызы-чууну тазалоо: майда тактарды алып, четтерин жумшартуу
    kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    near = cv2.morphologyEx(near.astype(np.uint8), cv2.MORPH_OPEN, kern).astype(bool)
    mid = cv2.morphologyEx(mid.astype(np.uint8), cv2.MORPH_OPEN, kern).astype(bool)
    grow = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))
    near_d = cv2.dilate(near.astype(np.uint8), grow).astype(bool)
    mid_d = cv2.dilate(mid.astype(np.uint8), grow).astype(bool)
    bg = _inpaint(rgb, mid_d, scale=1.0)                      # алдыңкылар жылганда артында «тешик» жок
    mid_rgb = _inpaint(rgb, near_d, scale=1.0)
    # чет объекттин ИЧИНДЕ жана ичке (локалдык сынак: 21 px кенен чет так катмар менен бүдөмүк толтурулган фонду
    # аралаштырып, «кольцо» көрүндү) → 4 px ичке жылдырып, 7 px жумшартуу
    shrink = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    a_mid = np.clip(_feather(cv2.erode(mid.astype(np.uint8), shrink), 7) * 1.25, 0, 1)
    a_near = np.clip(_feather(cv2.erode(near.astype(np.uint8), shrink), 7) * 1.25, 0, 1)
    rgba = lambda c, a: np.dstack([c, (a * 255).astype(np.uint8)])
    return {"bg": bg, "mid": rgba(mid_rgb, a_mid), "near": rgba(rgb, a_near),
            "coverage": {"near": round(float(near.mean()), 3), "mid": round(float(mid.mean()), 3)},
            "thresholds": [round(t_mid, 3), round(t_near, 3)]}
