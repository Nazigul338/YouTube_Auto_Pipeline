"""AI-сүрөттөр (Gemini API, СЫНАК режими): сценарийдин маанисине жараша оригиналдуу 16:9 сүрөттөр.

Принциптер:
  - Gemini API СҮРӨТ гана жаратат (Veo/видео колдонулбайт).
  - Негизги материал — Pixabay/Pexels видеолору. AI-сүрөт сток туура келбеген (AI баасы ≤2/5) же
    маанилүү (сахнанын биринчи) кадрларга гана коюлат; катар эки AI-сүрөт болбойт (слайд-шоу болбосун).
  - Ар видеонун өз визуалдык стили (`STYLES`) — мурунку видеонукун кайталабайт.
  - Чыгым көзөмөлү: бир видеого ≤ YTA_AI_IMAGE_MAX сүрөт жана ≤ YTA_AI_IMAGE_BUDGET доллар; ар сүрөттүн баасы
    `PRICE_USD` боюнча эсептелет, отчет `clips/ai_images.json`.
  - Кэш: Drive `AI_Images/` + `_ai_images.json` индекси. Ошол эле видеону кайра иштеткенде сүрөт кайра
    ЖАРАТЫЛБАЙТ (акча кетпейт). Башка видеонун сүрөтү колдонулбайт (кайталанбасын).
  - Ката/квота (429, billing жок, 5xx) → AI-сүрөттөр токтойт, кадрлар сток бойдон калат. Видео токтобойт.
  - Ачкыч GitHub Secrets'теги GOOGLE_API_KEY гана; логго жазылбайт.

Режим: `YTA_AI_IMAGES=1` + cinematic СЫНАК режими (YouTube_Auto_TEST). Production'да өчүк.

Провайдер (2026-11-28, колдонуучунун чечими): `YTA_AI_IMAGE_PROVIDER=cloudflare` → Cloudflare Workers AI
FLUX.1 [schnell] (акысыз neuron лимитинин ичинде):
  - Pixabay/Pexels'тен туура видео ТАБЫЛБАГАН кадрларга гана (AI баасы ≤2 — бардык алмаштыруу айлампаларынан кийин);
  - бир видеого ≤72 сүрөт (чек, максат эмес) — керектүүсү гана жаратылат;
  - ар сүрөттөн МУРУН күнүмдүк журнал текшерилет: 9 000 neuron'го (10 000 − 10% резерв) жетпей токтойт;
  - акы төлөнүүчү модель/режим колдонулбайт (Lucid Origin/Phoenix — колдонуучунун уруксаты менен гана);
  - колдор/манжалар жакын планда, документтер, жазуу көп сахналар суралбайт; 1:1 сүрөт 16:9'га «акылдуу» кесилет.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

FOLDER = "AI_Images"
INDEX = "_ai_images.json"

# Gemini API баалары (USD / 1 сүрөт, 2026-11; ai.google.dev/pricing). Белгисиз модель — эң кымбаты менен эсептелет.
PRICE_USD = {
    "gemini-2.5-flash-image": 0.039,
    "gemini-2.5-flash-image-preview": 0.039,
    "gemini-3-pro-image-preview": 0.134,
    "imagen-4.0-fast-generate-001": 0.02,
    "imagen-4.0-generate-001": 0.04,
}
UNKNOWN_PRICE = 0.134
DEFAULT_MODELS = ("gemini-2.5-flash-image",)
CF_MODEL = "@cf/black-forest-labs/flux-1-schnell"
CF_MAX = 72                 # бир 8 мүн видеого эң көп (колдонуучу 2026-11-28) — максат эмес
CF_STEPS = 4
CF_LICENSE = "AI-generated — FLUX.1 [schnell] (Apache-2.0) via Cloudflare Workers AI"
CF_LICENSE_URL = "https://huggingface.co/black-forest-labs/FLUX.1-schnell"
AI_SOURCES = ("gemini", "cloudflare")


def is_ai(source) -> bool:
    """Кадр AI менен жаратылганбы (Gemini же Cloudflare)."""
    return source in AI_SOURCES


def provider() -> str:
    return "cloudflare" if os.environ.get("YTA_AI_IMAGE_PROVIDER", "").strip().lower() == "cloudflare" else "gemini"


def source_of(model: str) -> str:
    return "cloudflare" if model.startswith("@cf/") else "gemini"
DEFAULT_MAX = 12
DEFAULT_BUDGET = 0.50

LICENSE = "AI-generated — Google Gemini API (Generative AI Additional Terms; SynthID watermark)"
LICENSE_URL = "https://ai.google.dev/gemini-api/terms"

# Ар видеонун визуалдык тили (тандоо видео ID'ге жараша, мурунку видеонукунан айырмаланат)
STYLES = [
    "cinematic photograph, anamorphic lens, shallow depth of field, soft natural light, subtle film grain",
    "moody chiaroscuro photograph, deep shadows, single warm light source, dramatic contrast",
    "soft dreamy photograph, morning haze, pastel tones, gentle bokeh, calm atmosphere",
    "epic wide landscape photograph, golden hour, volumetric light rays, sense of scale",
    "minimalist fine-art photograph, negative space, muted palette, symbolic composition",
    "documentary-style photograph, candid moment, natural colors, realistic textures",
]

PROMPT_RULES = (
    "Write ONE English prompt per item for an image generator. The image must visually express the MEANING "
    "of the narration (a concrete visual metaphor or a scene), not illustrate words literally. Rules: "
    "widescreen 16:9 composition; keep the lower third calm and uncluttered (subtitles go there); "
    "NO text, letters, numbers, captions, logos, watermarks, brands; NO celebrities, NO real or identifiable "
    "people, NO famous places that could mislead; anonymous people only from behind, in silhouette or far away; "
    "no violence, no gore, nothing sexual, nothing shocking (YouTube advertiser-friendly). "
    "Prefer realistic cinematic documentary photography. AVOID close-ups of hands or fingers, documents, papers, "
    "books, screens, signs or anything with readable writing (image models render them badly). Keep the main "
    "subject in the vertical middle of the frame with some space above and below (the image may be cropped). "
    "Each prompt 25-45 words, ends with the given visual style. Return JSON array of objects "
    '{"i": <item number>, "prompt": "..."} only.'
)


def requested() -> bool:
    return os.environ.get("YTA_AI_IMAGES", "").strip() in ("1", "true", "yes")


def enabled(store=None) -> bool:
    from . import cinematic

    # СЫНАК гана: production'го өткөрүлгөн жок (billing жок — колдонуучунун чечими 2026-11-19)
    return requested() and cinematic.enabled(store) and cinematic.is_test_root(store)


def price(model: str) -> float:
    if model == CF_MODEL:
        return 0.0              # акысыз neuron лимитинин ичинде гана (cf_budget чектейт)
    return PRICE_USD.get(model, UNKNOWN_PRICE)


def models() -> list[str]:
    if provider() == "cloudflare":
        return [CF_MODEL]       # акы төлөнүүчү Leonardo моделдери бул жерден эч качан тандалбайт
    env = os.environ.get("YTA_AI_IMAGE_MODELS", "").strip()
    return [m.strip() for m in env.split(",") if m.strip()] if env else list(DEFAULT_MODELS)


# ---------------------------------------------------------------- бюджет
@dataclass
class Budget:
    max_images: int = DEFAULT_MAX
    max_usd: float = DEFAULT_BUDGET
    spent: float = 0.0
    generated: int = 0
    cached: int = 0
    failed: int = 0
    stopped: str = ""
    items: list = field(default_factory=list)
    cf: Any = None              # CloudflareGen (provider=cloudflare)

    @classmethod
    def from_env(cls) -> "Budget":
        def num(name, default, cast):
            try:
                return cast(os.environ.get(name, "") or default)
            except ValueError:
                return default
        if provider() == "cloudflare":
            return cls(max_images=min(CF_MAX, num("YTA_AI_IMAGE_MAX", CF_MAX, int)), max_usd=0.0)
        return cls(max_images=num("YTA_AI_IMAGE_MAX", DEFAULT_MAX, int),
                   max_usd=num("YTA_AI_IMAGE_BUDGET", DEFAULT_BUDGET, float))

    def can(self, model: str) -> bool:
        if self.stopped:
            return False
        if self.generated + self.cached >= self.max_images:
            return False
        return self.spent + price(model) <= self.max_usd + 1e-9

    def add(self, model: str) -> None:
        self.generated += 1
        self.spent = round(self.spent + price(model), 4)

    def report(self) -> dict:
        out = {"generated": self.generated, "cached": self.cached, "failed": self.failed,
               "cost_usd": round(self.spent, 4), "max_images": self.max_images, "budget_usd": self.max_usd,
               "stopped": self.stopped, "items": self.items}
        if self.cf is not None:
            out["cloudflare"] = self.cf.report()
        return out


# ---------------------------------------------------------------- стиль жана кадр тандоо
def pick_style(video_id: str, registry: dict) -> str:
    """Видеонун стили: ID боюнча туруктуу, бирок акыркы видеонукунан башка."""
    prev = [v.get("ai_style") for k, v in sorted((registry.get("videos") or {}).items())
            if k != video_id and v.get("ai_style")]
    own = ((registry.get("videos") or {}).get(video_id) or {}).get("ai_style")
    if own in STYLES:
        return own
    start = int(hashlib.md5(video_id.encode()).hexdigest(), 16) % len(STYLES)
    for k in range(len(STYLES)):
        s = STYLES[(start + k) % len(STYLES)]
        if not prev or s != prev[-1]:
            return s
    return STYLES[start]


def select_slots(shots: list[dict], scores: dict[int, int], limit: int, low: int = 2,
                 only_missing: bool = False) -> list[int]:
    """AI-сүрөт коюла турган кадрлар: (1) сток мааниге туура келбеген (баа ≤ low) — эң начары биринчи;
    (2) калган орунга — баасы 3 болгон сахнанын биринчи кадрлары (only_missing=True болсо — ЖОК: Cloudflare
    сүрөтү туура видео табылбаган кадрга гана). Кошуна эки кадр AI болбойт, бир сахнада ≤2."""
    if limit <= 0:
        return []
    first = {sh["i"] for k, sh in enumerate(shots) if k == 0 or shots[k - 1]["scene"] != sh["scene"]}
    bad = sorted((i for i, s in scores.items() if s <= low), key=lambda i: (scores[i], i))
    mid = [] if only_missing else sorted(i for i, s in scores.items() if s == low + 1 and i in first)
    scene_of = {sh["i"]: sh["scene"] for sh in shots}
    chosen: list[int] = []
    per_scene: dict = {}
    for i in bad + mid:
        if len(chosen) >= limit:
            break
        if any(abs(i - j) <= 1 for j in chosen):
            continue
        sc = scene_of.get(i)
        if per_scene.get(sc, 0) >= 2:
            continue
        chosen.append(i)
        per_scene[sc] = per_scene.get(sc, 0) + 1
    return sorted(chosen)


def write_prompts(gemini, items: list[tuple[int, str]], style: str) -> dict[int, str]:
    """{кадр: prompt} — бир Gemini текст суроосу менен (бардык кадрлар бирге — арзан)."""
    if not items:
        return {}
    lines = [f"Item {i}: narration (Russian): {text[:400]}" for i, text in items]
    prompt = f"{PROMPT_RULES}\nVisual style for ALL prompts: {style}\n\n" + "\n".join(lines)
    data = gemini.json(prompt, purpose="ai_image_prompts", temperature=0.8)
    out = {}
    for d in data if isinstance(data, list) else []:
        try:
            i, p = int(d["i"]), str(d["prompt"]).strip()
        except (KeyError, TypeError, ValueError):
            continue
        if p:
            out[i] = p if style.split(",")[0] in p else f"{p}, {style}"
    return out


def cache_key(model: str, prompt: str) -> str:
    return hashlib.sha1(f"{model}|{prompt}".encode()).hexdigest()[:16]


def TEST_MAX() -> int:
    """TEST папкасында бир иштетүүгө эң көп жаңы AI-сүрөт (колдонуучу 2026-11-30: «2–3 сүрөттөн ашпасын»)."""
    try:
        return max(0, min(3, int(os.environ.get("YTA_AI_IMAGE_TEST_MAX", "3") or 3)))
    except ValueError:
        return 3


def scene_key(video_id: str, scene_text: str) -> str:
    """Маани боюнча ачкыч: бир видеонун бир сахнасы (prompt тексти эмес — Gemini ар жолу башкача жазат,
    ошондон s5'ти кайра иштеткенде сүрөттөр кайра жаратылып, neuron бекер кетчү)."""
    norm = " ".join((scene_text or "").lower().split())
    return "scene_" + hashlib.sha1(f"{video_id}|{norm}".encode()).hexdigest()[:16]


def reuse_scene(cache: "Cache", sk: str, video_id: str, dest_dir: Path):
    """Ушул видеонун ушул сахнасына мурун жаратылган сүрөт бар болсо → (Asset, jpg); жок болсо None.
    Башка видеонукун ЭЧ КАЧАН колдонбойт (оригиналдуулук)."""
    e = cache.index.get(sk)
    if not e or e.get("video_id") != video_id:
        return None
    out = Path(dest_dir) / e["file"]
    if not out.exists() and not cache.get(sk, video_id, out):
        return None
    return make_asset(e.get("key", sk), e.get("model", CF_MODEL), e.get("prompt", "")), out


def remember_scene(cache: "Cache", sk: str, file_name: str, video_id: str) -> None:
    """Сахна ачкычын ошол эле файлга байлайт (файл кайра жүктөлбөйт — индексте гана жазуу)."""
    base = next((v for v in cache.index.values() if v.get("file") == file_name and v.get("video_id") == video_id), {})
    cache.index[sk] = {**{k: v for k, v in base.items() if k in ("model", "prompt", "usd", "created")},
                       "video_id": video_id, "file": file_name, "semantic": True,
                       "key": next((k for k, v in cache.index.items() if v is base), sk)}


# ---------------------------------------------------------------- кэш (Drive AI_Images/)
class Cache:
    def __init__(self, store, log: Callable[[str], None] = print):
        self.store = store
        self.log = log
        self.index: dict = {}
        if store is not None:
            try:
                raw = store.read_text(FOLDER, INDEX)
                self.index = json.loads(raw) if raw else {}
            except Exception as e:
                self.log(f"   ⚠️ AI-сүрөт индекси окулган жок ({type(e).__name__}) — жаңысы түзүлөт")

    def owner(self, key: str) -> str | None:
        return (self.index.get(key) or {}).get("video_id")

    def get(self, key: str, video_id: str, dest: Path) -> bool:
        """Ошол эле видеонун мурун жаратылган сүрөтү гана кайра колдонулат."""
        e = self.index.get(key)
        if not e or e.get("video_id") != video_id or self.store is None:
            return False
        try:
            return bool(self.store.fetch(FOLDER, e["file"], dest))
        except Exception:
            return False

    def put(self, key: str, video_id: str, path: Path, meta: dict) -> None:
        self.index[key] = {"video_id": video_id, "file": path.name, "created": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                                              time.gmtime()), **meta}
        if self.store is not None:
            self.store.publish(FOLDER, path, path.name)

    def save(self, tmp: Path) -> None:
        if self.store is None:
            return
        p = tmp / INDEX
        p.write_text(json.dumps(self.index, ensure_ascii=False, indent=1), encoding="utf-8")
        self.store.publish(FOLDER, p, INDEX)


# ---------------------------------------------------------------- генерация
def generate_bytes(client, model: str, prompt: str) -> bytes:
    """Бир сүрөт (PNG/JPEG байттары). 16:9 модельдин өзүнө айтылат."""
    from google.genai import types

    if model.startswith("imagen"):
        r = client.models.generate_images(model=model, prompt=prompt, config=types.GenerateImagesConfig(
            number_of_images=1, aspect_ratio="16:9"))
        imgs = r.generated_images or []
        if not imgs:
            raise ValueError("сүрөт келген жок (коопсуздук чыпкасы же бош жооп)")
        return imgs[0].image.image_bytes
    cfg = types.GenerateContentConfig(response_modalities=["IMAGE"],
                                      image_config=types.ImageConfig(aspect_ratio="16:9"))
    r = client.models.generate_content(model=model, contents=prompt, config=cfg)
    for cand in r.candidates or []:
        for part in (getattr(cand.content, "parts", None) or []):
            data = getattr(getattr(part, "inline_data", None), "data", None)
            if data:
                return data
    raise ValueError("сүрөт келген жок (коопсуздук чыпкасы же бош жооп)")


def _gray(raw: Path, n: int = 256):
    import numpy as np

    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(raw), "-vf", f"scale={n}:{n},format=gray",
                        "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, timeout=60)
    if r.returncode != 0 or len(r.stdout) != n * n:
        return None
    return np.frombuffer(r.stdout, dtype=np.uint8).reshape(n, n).astype(float)


def crop_y(raw: Path, width: int, height: int) -> int:
    """16:9 кесүүнүн жогорку чеги (оригинал пикселде). FLUX 1:1 берет → бийиктиктин 44%ы кесилет.
    (1) моделдин өзү тарткан кара «кино» тилкелерин (run #46146415239, №2) алып салат;
    (2) калган бөлүктөн майда деталдар (градиент энергиясы) эң көп болгон 16:9 терезени тандайт, борборго
    жакынын артык көрөт — маанилүү деталь жоголбосун. Ката болсо — борбор."""
    import numpy as np

    win = round(width * 9 / 16)
    center = max(0, (height - win) // 2)
    if height <= win:
        return 0
    g = _gray(raw)
    if g is None:
        return center
    n = g.shape[0]
    rows_dark = (g.mean(axis=1) < 14) & (g.std(axis=1) < 8)
    top = 0
    while top < n and rows_dark[top]:
        top += 1
    bot = n
    while bot > top and rows_dark[bot - 1]:
        bot -= 1
    w = round(n * win / height)
    lo, hi = top, bot - w
    if hi < lo:                                  # мазмун терезеден кичине — мазмундун борбору
        return int(np.clip(((top + bot) / 2 - w / 2) * height / n, 0, height - win))
    energy = np.abs(np.diff(g, axis=0)).sum(axis=1)
    energy = np.append(energy, energy[-1])
    cs = np.concatenate([[0.0], np.cumsum(energy)])
    mid = min(max((top + bot) / 2 - w / 2, lo), hi)       # мазмундун борбору
    if cs[-1] < 1e-6:                                     # деталь жок — борбор
        return int(round(mid * height / n))
    best, best_y = -1.0, lo
    span = max(1.0, (hi - lo) / 2)
    for y in range(lo, hi + 1):
        d = abs(y - mid) / span
        e = (cs[y + w] - cs[y]) / cs[-1] * (1.0 - 0.35 * d) - 1e-9 * d     # борборго жакыны артык
        if e > best:
            best, best_y = e, y
    return int(round(best_y * height / n))


def to_frame(raw: Path, out: Path) -> Path:
    """1920×1080 JPEG (кесилип толтурулат — кара тилке жок). 16:9'дан бийик сүрөт «акылдуу» кесилет."""
    vf = "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,setsar=1"
    try:
        from . import media

        st = next(x for x in media.probe(raw)["streams"] if x.get("codec_type") == "video")
        w, h = int(st["width"]), int(st["height"])
        if h * 16 > w * 9 + 16:
            y = crop_y(raw, w, h)
            vf = f"crop={w}:{round(w * 9 / 16)}:0:{y},scale=1920:1080:flags=lanczos,setsar=1"
    except Exception:
        pass
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-vf", vf,
                        "-frames:v", "1", "-q:v", "2", str(out)], capture_output=True, text=True, timeout=120)
    if r.returncode != 0 or not out.exists():
        raise ValueError(f"сүрөт ачылган жок: {r.stderr[-200:]}")
    return out


def make_asset(key: str, model: str, prompt: str):
    from .stock import Asset

    src = source_of(model)
    lic, url = (CF_LICENSE, CF_LICENSE_URL) if src == "cloudflare" else (LICENSE, LICENSE_URL)
    return Asset(source=src, kind="image", id=f"{src}:{key}", url="", width=1920, height=1080,
                 duration=0.0, page_url="", author=f"AI-generated ({model})", license=lic,
                 license_url=url, tags=prompt[:300], query=prompt[:200],
                 extra={"model": model, "prompt": prompt})


class CloudflareGen:
    """FLUX.1 [schnell] генератору + күнүмдүк акысыз neuron журналы (`cf_budget`, Drive Logs/ — бардык
    Cloudflare колдонуулары үчүн бирдей). Ар сүрөттөн МУРУН чек текшерилет (9 000 = 10 000 − 10% резерв)."""

    def __init__(self, client, ledger, log: Callable[[str], None] = print):
        from . import cf_budget as cb

        self.client, self.ledger, self.log = client, ledger, log
        self.budget = cb.Budget(ledger.load())
        self.est = cb.estimate_neurons(1024, 1024, CF_STEPS)
        self.made = 0
        self.spec = None

    @classmethod
    def from_env(cls, store, tmp: Path, log: Callable[[str], None] = print) -> "CloudflareGen | None":
        from . import cf_budget as cb
        from .cloudflare_ai import CloudflareAI

        client = CloudflareAI.from_env(max_images=CF_MAX)
        if client is None:
            return None
        drive = getattr(store, "drive", None)
        return cls(client, cb.LedgerStore(drive, "YouTube_Auto", Path(tmp) / cb.LEDGER_NAME), log)

    def capacity(self) -> int:
        """Бүгүн чекке жетпей дагы канча сүрөт болот (журнал боюнча)."""
        from . import cf_budget as cb

        hard = cb.DAILY_LIMIT * (1 - cb.SAFETY_RESERVE)
        return max(0, int((hard - self.budget.used()) // self.est))

    def generate(self, prompt: str) -> bytes:
        from . import cf_images as ci

        if self.spec is None:
            self.spec = ci.input_spec(ci.model_schema(self.client, CF_MODEL))
        img, _ = ci.generate(self.client, CF_MODEL, prompt, steps=CF_STEPS, spec=self.spec,
                             budget=self.budget, est=self.est)       # BudgetExceeded → суроо жиберилбейт
        self.made += 1
        return img

    def save(self) -> None:
        try:
            self.ledger.save(self.budget.to_json())
        except Exception as e:
            self.log(f"   ⚠️ Cloudflare журналы сакталган жок ({type(e).__name__})")

    def report(self) -> dict:
        from . import cf_budget as cb

        return {"model": CF_MODEL, "images": self.made, "neurons_per_image_estimate": self.est,
                "neurons_this_video_estimate": round(self.made * self.est, 1),
                "day_used_estimate": round(self.budget.used(), 1),
                "day_hard_limit": cb.DAILY_LIMIT * (1 - cb.SAFETY_RESERVE),
                "source": "баалоо (жарыяланган баа; токенде Analytics: Read жок — колдонуучунун чечими)"}


def call_cloudflare(model: str, prompt: str, budget: Budget, log: Callable[[str], None] = print) -> bytes | None:
    """Бир FLUX суроосу, кайра аракетсиз. Чек/квота → бардык AI-сүрөт токтойт (сток калат)."""
    from .cf_budget import BudgetExceeded
    from .cloudflare_ai import CloudflareError, QuotaError

    cf = budget.cf
    if cf is None:
        budget.stopped = "Cloudflare ачкычтары жок (CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID)"
        return None
    try:
        return cf.generate(prompt)
    except BudgetExceeded as e:
        budget.stopped = f"Cloudflare күнүмдүк коопсуз чеги: {e}"
    except QuotaError as e:
        budget.stopped = f"Cloudflare акысыз лимит: {e} — акы төлөнүүчү режимге өтүлбөйт"
    except CloudflareError as e:
        budget.failed += 1
        log(f"   ⚠️ FLUX сүрөтү жаратылган жок: {e}")
        if budget.failed >= 3:
            budget.stopped = "Cloudflare: катар 3 ката"
    return None


def call_image(gemini, model: str, prompt: str, budget: Budget,
               log: Callable[[str], None] = print) -> bytes | None:
    """Бир сүрөт суроосу, ката боюнча чечим (узак күтүү ЖОК — сүрөт милдеттүү эмес, сток бар):
    429 + күнүмдүк/«limit: 0»/billing → бардык AI-сүрөт токтойт; 429 мүнөттүк → ≤60 сек күтүп 1 жолу кайра;
    5xx/тармак → 2 жолу кайра; 400 (коопсуздук чыпкасы ж.б.) → ушул кадр гана өткөрүлөт."""
    if model.startswith("@cf/"):
        return call_cloudflare(model, prompt, budget, log)
    from .gemini import _code, quota_info

    sleep = getattr(gemini, "sleep", time.sleep)
    for attempt in range(3):
        try:
            data = generate_bytes(gemini.client, model, prompt)
            if hasattr(gemini, "usage"):
                gemini.usage.append({"purpose": "ai_image", "model": model})
            return data
        except Exception as e:
            code, text = _code(e), str(e)
            short = f"{type(e).__name__} [{code}]: {text[:160]}"
            if code == 429:
                q = quota_info(e)
                hard = q["per_day"] or "limit: 0" in text
                if hard or attempt >= 1:
                    budget.failed += 1
                    budget.stopped = ("квота/billing (429): акысыз ачкычта сүрөт квотасы жок же бүттү — "
                                      "AI-сүрөттөр токтоду, сток калат")
                    log(f"   ⚠️ AI-сүрөт ({model}): {short}")
                    return None
                sleep(min(60.0, (q["delay"] or 20.0) + 2))
                continue
            if (code is None or code >= 500) and attempt < 2:
                sleep(10.0 * (attempt + 1))
                continue
            budget.failed += 1
            if budget.failed >= 3:
                budget.stopped = f"катар каталар ({type(e).__name__})"
            log(f"   ⚠️ AI-сүрөт ({model}) жаратылган жок: {short}")
            return None
    return None


def produce(gemini, cache: Cache, budget: Budget, video_id: str, prompt: str, dest_dir: Path,
            log: Callable[[str], None] = print) -> tuple[Any, Path] | None:
    """Бир кадр үчүн AI-сүрөт: кэштен же жаңы. (Asset, jpg) же None (бюджет/ката → сток калат)."""
    for model in models():
        key = cache_key(model, prompt)
        out = dest_dir / f"{source_of(model)}_{key}.jpg"
        if cache.get(key, video_id, out):
            budget.cached += 1
            budget.items.append({"key": key, "model": model, "usd": 0.0, "cached": True})
            return make_asset(key, model, prompt), out
        if cache.owner(key) not in (None, video_id):        # башка видеонуку — кайталабайбыз
            prompt = prompt + ", alternative composition"
            key = cache_key(model, prompt)
            out = dest_dir / f"{source_of(model)}_{key}.jpg"
        if not budget.can(model):
            if not budget.stopped and budget.spent + price(model) > budget.max_usd:
                budget.stopped = f"бюджет чеги ${budget.max_usd:.2f}"
            return None
        raw = dest_dir / f"{source_of(model)}_{key}.raw"
        data = call_image(gemini, model, prompt, budget, log)
        if data is None:
            if budget.stopped:
                return None
            continue
        raw.write_bytes(data)
        try:
            to_frame(raw, out)
        finally:
            raw.unlink(missing_ok=True)
        budget.add(model)
        budget.items.append({"key": key, "model": model, "usd": price(model), "cached": False})
        cache.put(key, video_id, out, {"model": model, "prompt": prompt, "usd": price(model)})
        return make_asset(key, model, prompt), out
    return None
