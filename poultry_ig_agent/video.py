"""AI жана реалдуу видео өндүрүшү: кадрлар → (Veo | сиздин файлдар) → диктор → субтитр → 9:16 монтаж.

Чындык эрежеси:
- Сиздин реалдуу видео/сүрөттөрүңүз assets/real/ папкасынан алынат; жетишпесе агент ЖАЛГАН «реал» жасабайт.
- AI кадрларына экранда жазуу + caption'го ачыктоо автоматтык кошулат.
- content_type=real_farm болсо AI кадр ЭЧ КАЧАН колдонулбайт.
ЧЫНЫГЫ Veo/TTS API менен али текшерилген эмес (тесттер жасалма провайдер менен). Модель аттары config'те.
"""
import base64
import glob
import json
import os
import re
import subprocess
import tempfile
import textwrap
import time
import urllib.error
import urllib.request
import wave

from . import config, llm, log, safety, settings

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
VID_EXT = (".mp4", ".mov", ".m4v", ".webm")
IMG_EXT = (".jpg", ".jpeg", ".png")


class VideoError(RuntimeError):
    pass


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise VideoError("ffmpeg ката: " + r.stderr[-400:])
    return r.stdout


def duration(path):
    return float(_run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())


# ---------------- провайдерлер ----------------
class VeoProvider:
    """Gemini API (Veo) — long-running операция. Модель: POULTRY_VEO_MODEL."""

    def __init__(self, model=None, poll=10, timeout=600):
        self.model = model or os.environ.get("POULTRY_VEO_MODEL", config.VEO_MODEL)
        self.poll, self.timeout = poll, timeout

    def generate(self, prompt, seconds, out_path):
        key = llm.api_key()
        h = {"Content-Type": "application/json", "x-goog-api-key": key}
        body = json.dumps({"instances": [{"prompt": prompt}], "parameters": {"aspectRatio": "9:16"}}).encode()
        req = urllib.request.Request(f"{config.API_BASE}/models/{self.model}:predictLongRunning", body, h)
        op = json.load(urllib.request.urlopen(req, timeout=60))["name"]
        t0 = time.time()
        while True:
            st = json.load(urllib.request.urlopen(urllib.request.Request(f"{config.API_BASE}/{op}", headers=h), timeout=60))
            if st.get("done"):
                break
            if time.time() - t0 > self.timeout:
                raise VideoError("Veo: күтүү убактысы бүттү")
            time.sleep(self.poll)
        try:
            uri = st["response"]["generateVideoResponse"]["generatedSamples"][0]["video"]["uri"]
        except (KeyError, IndexError):
            raise VideoError("Veo: видео кайтарылган жок (коопсуздук чыпкасы же ката): " + json.dumps(st)[:200])
        with urllib.request.urlopen(urllib.request.Request(uri, headers=h), timeout=300) as r, open(out_path, "wb") as f:
            f.write(r.read())
        return out_path


class GeminiTTS:
    """Gemini TTS → wav. Кыргызча айтылыш сапаты ASR (Whisper) менен текшерилиши керек, же башка провайдер алмаштырылат."""

    STYLES = {
        "plain": None,
        "warm": ("Read the following Kyrgyz text aloud in a warm, natural, conversational tone, like an experienced "
                 "farmer kindly explaining to a friend. Use clear, correct Kyrgyz pronunciation (including ө, ү, ң), "
                 "natural pauses and lively intonation. Read ONLY the text after 'TEXT:', never these instructions.\nTEXT:\n"),
    }

    def __init__(self, voice=None, tries=3, wait=4, style=None, allow_fallback=True):
        self.voice = voice or os.environ.get("POULTRY_TTS_VOICE", "Kore")
        self.tries, self.wait = tries, wait
        # False: эскирээк запас моделге (кыргызча начарыраак) ЖАШЫРЫН өтпөйт — квота бүтсө ката берет
        self.models = config.TTS_MODELS if allow_fallback else config.TTS_MODELS[:1]
        self.style = style or "plain"
        self.last_model = None

    def synth(self, text, out_path):
        key = llm.tts_api_key()          # TTS өз долбоорунун ачкычы (POULTRY_TTS_API_KEY)
        prefix = self.STYLES.get(self.style) or ""
        body = json.dumps({"contents": [{"parts": [{"text": prefix + text}]}], "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": self.voice}}}}}).encode()
        errors = []
        for m in self.models:
            for attempt in range(self.tries):
                try:
                    llm.USAGE["tts"] += 1
                    req = urllib.request.Request(f"{config.API_BASE}/models/{m}:generateContent", body,
                                                 {"Content-Type": "application/json", "x-goog-api-key": key})
                    data = json.load(urllib.request.urlopen(req, timeout=120))
                    cand = (data.get("candidates") or [{}])[0]
                    parts = (cand.get("content") or {}).get("parts") or []
                    if not parts or "inlineData" not in parts[0]:
                        # аудиосуз жооп (finishReason=OTHER ж.б.) — кокус болот, кайра аракет
                        raise VideoError(f"аудио жок (finishReason={cand.get('finishReason')})")
                    pcm = base64.b64decode(parts[0]["inlineData"]["data"])
                    with wave.open(out_path, "wb") as w:
                        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
                    self.last_model = m
                    log.get().info("TTS ✅ модель=%s үн=%s стиль=%s аракет=%d%s", m, self.voice, self.style, attempt + 1,
                                   f" (мурунку каталар: {errors})" if errors else "")
                    return out_path
                except urllib.error.HTTPError as e:  # ачкыч логго чыкпайт
                    errors.append(f"{m}#{attempt + 1}: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:120]}")
                    if e.code not in (429, 500, 503):
                        break
                except Exception as e:
                    errors.append(f"{m}#{attempt + 1}: {type(e).__name__}: {str(e)[:120]}")
                time.sleep(self.wait * (attempt + 1))
        quota = any("HTTP 429" in e for e in errors)
        raise VideoError(("TTS квотасы бүттү (эртең кайра аракет кылыңыз). " if quota else "TTS ишке ашкан жок: ")
                         + " | ".join(errors)[:600])


class ElevenLabsTTS:
    """Клондолгон/тандалган ElevenLabs үнү. Ачкыч: POULTRY_ELEVENLABS_API_KEY (GitHub Secret).
    Үн ээсинин уруксаты settings.json → voice.owner_consent_confirmed=true болмоюнча ИШТЕБЕЙТ.
    Кыргызча сапаты модельге жараша (default eleven_v3) — чыныгы API менен текшерилген эмес."""

    API = "https://api.elevenlabs.io/v1/text-to-speech"

    def __init__(self, voice_id, model="eleven_v3", consent=False):
        if not consent:
            raise VideoError("Үн ээсинин уруксаты тастыкталган эмес (settings.json → voice.owner_consent_confirmed)")
        if not voice_id:
            raise VideoError("voice.elevenlabs_voice_id коюлган эмес")
        self.voice_id, self.model = voice_id, model

    def synth(self, text, out_path):
        key = os.environ.get("POULTRY_ELEVENLABS_API_KEY")
        if not key:
            raise VideoError("POULTRY_ELEVENLABS_API_KEY коюлган эмес")
        body = json.dumps({"text": text, "model_id": self.model}).encode()
        req = urllib.request.Request(f"{self.API}/{self.voice_id}?output_format=mp3_44100_128", body,
                                     {"Content-Type": "application/json", "xi-api-key": key, "Accept": "audio/mpeg"})
        mp3 = out_path + ".mp3"
        with urllib.request.urlopen(req, timeout=180) as r, open(mp3, "wb") as f:
            f.write(r.read())
        _run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", "24000", "-ac", "1", out_path])
        return out_path


class KaniTTS:
    """Kani TTS (NineNineSix, Apache-2.0) — бекер, кыргызча модель. Модель бир жолу жүктөлөт.
    Оор китепканалар (torch, nemo) керек: requirements-kani.txt. ref_audio берилсе (kani-tts-2) үн клондолот —
    үн ээсинин уруксаты менен гана."""

    def __init__(self, model="nineninesix/kani-tts-400m-ky", ref_audio=None, consent=False, loader=None):
        if ref_audio and not consent:
            raise VideoError("Клон үчүн үн ээсинин уруксаты тастыкталган эмес (voice.owner_consent_confirmed)")
        self.model_name, self.ref = model, ref_audio
        self._loader, self._model, self._emb = loader, None, None

    def _load(self):
        if self._model is None:
            if self._loader:
                self._model = self._loader(self.model_name)
            else:
                try:
                    from kani_tts import KaniTTS as _K
                except ImportError:
                    raise VideoError("kani-tts орнотулган эмес: pip install -r poultry_ig_agent/requirements-kani.txt")
                self._model = _K(self.model_name)
                if self.ref:
                    from kani_tts import SpeakerEmbedder
                    self._emb = SpeakerEmbedder(device="cpu").embed_audio_file(self.ref)
        return self._model

    def synth(self, text, out_path):
        m = self._load()
        kw = {"speaker_emb": self._emb} if self._emb is not None else {}
        audio, _ = m(text, **kw)
        raw = out_path + ".kani.wav"
        m.save_audio(audio, raw)
        _run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-ar", "24000", "-ac", "1", out_path])
        return out_path


def drive_direct(url):
    """Google Drive бөлүшүү шилтемесин түз жүктөө шилтемесине айлантат."""
    import re
    m = re.search(r"/file/d/([\w-]+)", url) or re.search(r"[?&]id=([\w-]+)", url)
    if "drive.google.com" in url and m:
        return f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    return url


class FileTTS:
    """Даяр үн файлы (мис. Akylai'да клондолгон үн менен жасалган mp3/wav). Текстти өзү окубайт —
    файл ушул Reel'дин voiceover.txt текстинен жасалган болушу керек. Файл репозиторийге САКТАЛБАЙТ."""

    def __init__(self, source, consent=False):
        if not consent:
            raise VideoError("Үн ээсинин уруксаты тастыкталган эмес (settings.json → voice.owner_consent_confirmed)")
        if not source:
            raise VideoError("Үн файлынын шилтемеси/жолу берилген жок")
        self.source = source

    def synth(self, text, out_path):
        src = self.source
        if src.startswith("http"):
            raw = out_path + ".src"
            req = urllib.request.Request(drive_direct(src), headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=180) as r, open(raw, "wb") as f:
                data = r.read()
                if data[:15].lower().startswith((b"<!doctype", b"<html")):
                    raise VideoError("Шилтеме аудио эмес, HTML берди: Drive'да «Шилтемеси бар бардык адамдар» уруксатын коюңуз")
                f.write(data)
            src = raw
        _run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ar", "24000", "-ac", "1", out_path])
        return out_path


def tts_from_settings(cfg=None, voice_file=None):
    if voice_file:
        v = (cfg or settings.load_settings())["voice"]
        return FileTTS(voice_file, v.get("owner_consent_confirmed", False))
    """settings.json'догу voice.provider боюнча диктор тандалат (дайыма бир эле үн)."""
    v = (cfg or settings.load_settings())["voice"]
    if v.get("provider") == "kani":
        return KaniTTS(v.get("kani_model", "nineninesix/kani-tts-400m-ky"), v.get("kani_ref_audio"),
                       v.get("owner_consent_confirmed", False))
    if v.get("provider", "gemini") == "gemini":
        t = GeminiTTS(v.get("gemini_voice"), style=v.get("gemini_style"),
                      allow_fallback=v.get("allow_tts_fallback", False))
        ref = v.get("reference_sample")
        if ref:
            ref = ref if os.path.isabs(ref) else os.path.join(os.path.dirname(__file__), ref)
            if os.path.exists(ref):
                return ConsistentTTS(t, ref, v.get("consistency_tolerance", 0.10))
        return t
    if v.get("provider") == "elevenlabs":
        return ElevenLabsTTS(v.get("elevenlabs_voice_id"), v.get("elevenlabs_model", "eleven_v3"),
                             v.get("owner_consent_confirmed", False))
    return GeminiTTS()


def voice_signature(path):
    """Үндүн жөнөкөй 'колу': (F0 медианасы Гц, спектрдик центроид Гц). Бир эле үн экенин болжолдуу салыштыруу үчүн."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(float)
    sr, fr, f0, cent = 16000, 640, [], []
    win = np.hanning(fr); freqs = np.fft.rfftfreq(fr, 1 / sr)
    for i in range(0, len(x) - fr, fr // 2):
        s = x[i:i + fr] - x[i:i + fr].mean()
        if np.sqrt((s ** 2).mean()) < 900:
            continue
        w = s * win
        ac = np.correlate(w, w, "full")[fr - 1:]
        lo, hi = int(sr / 400), int(sr / 60)
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.45 * ac[0]:
            f0.append(sr / k)
        X = np.abs(np.fft.rfft(w)); cent.append(float((X * freqs).sum() / X.sum()))
    if not f0 or not cent:
        return None
    return float(np.median(f0)), float(np.median(cent))


def signature_distance(a, b):
    """Салыштырмалуу айырма (0 = окшош). Тембр (центроид) — негизги белги; F0 интонацияга жараша көбүрөөк
    өзгөрөт, ошондуктан анын салмагы жарым. Калибровка (2026-11-20, колдонуучунун кулагы): 1/3 ✓ 6.5%,
    2/3 ✓ 9.5%, 3/3 ✗ 13.8% (башка үн угулган)."""
    return max(abs(a[1] - b[1]) / b[1], 0.5 * abs(a[0] - b[0]) / b[0])


class ConsistentTTS:
    """TTS'ти орой үлгүгө салыштырат: айырма чоң болсо кайра чыгарат, эң жакынын тандайт.
    Gemini'нин стиль нускамасы ар бир чыгарылышта үндүн тембрин бир аз өзгөртүшү мүмкүн."""

    def __init__(self, tts, reference, tolerance=0.10, max_tries=3):
        self.tts, self.ref_path, self.tol, self.max_tries = tts, reference, tolerance, max_tries
        self.voice, self.style = getattr(tts, "voice", None), getattr(tts, "style", None)
        self.last_model, self.report = None, []

    def synth(self, text, out_path):
        ref = voice_signature(self.ref_path)
        best = None
        for i in range(self.max_tries):
            cand = f"{out_path}.try{i}.wav"
            self.tts.synth(text, cand)
            self.last_model = getattr(self.tts, "last_model", None)
            sig = voice_signature(cand)
            d = signature_distance(sig, ref) if (sig and ref) else 0.0
            self.report.append({"try": i + 1, "f0": round(sig[0]) if sig else None,
                                "centroid": round(sig[1]) if sig else None, "distance": round(d, 3)})
            log.get().info("Үн шайкештиги %d: F0=%s центроид=%s айырма=%.0f%% (чек %.0f%%)", i + 1,
                           self.report[-1]["f0"], self.report[-1]["centroid"], d * 100, self.tol * 100)
            if best is None or d < best[0]:
                best = (d, cand)
            if d <= self.tol:
                break
        os.replace(best[1], out_path)
        for i in range(self.max_tries):
            p = f"{out_path}.try{i}.wav"
            if os.path.exists(p):
                os.remove(p)
        if best[0] > self.tol:
            log.get().warning("Үн үлгүдөн %.0f%% айырмаланат — эң жакыны алынды, кулак менен текшериңиз", best[0] * 100)
        return out_path


# ---------------- кадрларды чечмелөө ----------------
def list_real_assets(assets_dir):
    files = sorted(f for f in glob.glob(os.path.join(assets_dir, "real", "*")) if f.lower().endswith(VID_EXT + IMG_EXT))
    return files


def resolve_shots(post, assets_dir, allow_ai_fallback=False):
    """Ар кадрга булак ыйгарат. Кайтарат (shots, missing_real). Реалдуу файл жок болсо AI'ге ЖАШЫРЫН алмаштырбайт."""
    real_only = post.get("content_type") == "real_farm"
    pool = list_real_assets(assets_dir)
    used, out, missing = set(), [], []
    for s in post["shots"]:
        s = dict(s)
        if s.get("source") == "photo":           # колдонуучу берген сүрөт (репо ичинде)
            path = s.get("file", "")
            path = path if os.path.isabs(path) else os.path.join(os.path.dirname(__file__), path)
            if os.path.exists(path):
                s["file"] = path; out.append(s)
            else:
                missing.append(s["n"]); out.append(s)
            continue
        if s.get("source") == "stock":          # мурунку build'дин сток кадры — кайра сток/реал изделет, AI'ге ӨТПӨЙТ
            s["source"] = "real"
            s.pop("file", None); s.pop("stock", None)
        want_real = real_only or s.get("source") == "real"
        if want_real:
            f = next((p for p in pool if p not in used), None)
            if f:
                used.add(f); s.update(source="real", file=f)
            elif allow_ai_fallback and not real_only:
                s["source"] = "ai"
            else:
                s["source"] = "real"; missing.append(s["n"])
        else:
            s["source"] = "ai"
        out.append(s)
    return out, missing


def _split_even(words, max_words):
    """Узун сүйлөмдү теңдей бөлүктөргө бөлөт; бөлүү чекити үтүр/чекиттүү үтүргө (±2 сөз) жакын болсо — ошол жерге."""
    n = len(words)
    if n <= max_words:
        return [words]
    k = -(-n // max_words)
    cuts, prev = [], 0
    for j in range(1, k):
        target = round(j * n / k)
        lo, hi = max(prev + 2, target - 2), min(n - 2, target + 2)
        cands = [q for q in range(lo, hi + 1) if words[q - 1].endswith((",", ";", ":"))]
        q = min(cands, key=lambda c: abs(c - target)) if cands else max(prev + 2, min(n - 2, target))
        cuts.append(q); prev = q
    edges = [0] + cuts + [n]
    return [words[edges[i]:edges[i + 1]] for i in range(len(edges) - 1) if edges[i + 1] > edges[i]]


def split_phrases(text, max_words=6):
    """Субтитр бөлүктөрү. Сүйлөм ЭЧ качан башка сүйлөмдүн сөзү менен аралашпайт: адегенде сүйлөмдөргө бөлүнөт;
    узун сүйлөм (> max_words) теңдей бөлүктөргө бөлүнөт, чек мүмкүн болушунча үтүрдөн кийин."""
    out = []
    for sent in re.split(r"(?<=[.!?…])\s+", " ".join(text.split())):
        words = sent.split()
        if words:
            out += [" ".join(part) for part in _split_even(words, max_words)]
    return out or [""]


def _ts(x):
    ms = int(round(x * 1000))
    return f"{ms // 3600000:02}:{ms % 3600000 // 60000:02}:{ms % 60000 // 1000:02},{ms % 1000:03}"


def cues_to_srt(cues):
    return "\n".join(f"{i}\n{_ts(a)} --> {_ts(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues, 1))


def paragraph_cues(text, start, speech_len, silences_in=()):
    """Бир абзацтын субтитрлери: бөлүктөрдүн убакыты тамга санына пропорционал, бирок үндөгү чыныгы
    тыным (silences_in — абзацтын башынан салыштырмалуу [(башы, аягы)]) жакын болсо — ошол жерге жылдырылат."""
    ph = split_phrases(text)
    w = [max(len(x), 1) for x in ph]
    tot, acc, bounds = sum(w), 0.0, []
    for wi in w[:-1]:
        acc += wi
        bounds.append(speech_len * acc / tot)
    mids = [(a + b) / 2 for a, b in silences_in]
    used = set()
    for i, e in enumerate(bounds):
        best = None
        for j, m in enumerate(mids):
            if j not in used and abs(m - e) <= 0.6 and (best is None or abs(m - e) < abs(mids[best] - e)):
                best = j
        if best is not None:
            used.add(best); bounds[i] = mids[best]
    bounds = sorted(bounds)
    edges = [0.0] + bounds + [speech_len]
    return [(start + edges[i], start + edges[i + 1], ph[i]) for i in range(len(ph))]


def srt(voiceover, total):
    """Үн убактысы белгисиз болсо: бардык текст total убакытка тамга санына пропорционал бөлүнөт (сүйлөм бүтүн)."""
    return cues_to_srt(paragraph_cues(voiceover, 0.0, total))


# ---------------- монтаж ----------------
def _escape(p):
    return p.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


MOTIONS = ("in", "out", "left", "right", "up", "down")


def kenburns(motion, seconds, fps=30):
    """Сүрөткө акырын камера кыймылы (zoompan). Сүрөт адегенде 2x чоңойтулат — кыймыл жылмакай болсун."""
    n = max(1, int(seconds * fps))
    z = {"in": f"1+0.12*on/{n}", "out": f"1.12-0.12*on/{n}"}.get(motion, "1.10")
    x = {"left": f"(iw-iw/zoom)*(1-on/{n})", "right": f"(iw-iw/zoom)*on/{n}"}.get(motion, "(iw-iw/zoom)/2")
    y = {"up": f"(ih-ih/zoom)*(1-on/{n})", "down": f"(ih-ih/zoom)*on/{n}"}.get(motion, "(ih-ih/zoom)/2")
    return ["scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos", "crop=2160:3840",
            f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s=1080x1920:fps={fps}", "unsharp=5:5:0.6"]


TEXT_STYLES = {   # (тамга түсү, фон) — ар видео өз стилин тандай алат
    "dark": ("white", "black@0.55"),
    "cream": ("0x3b2a14", "0xfff4dc@0.88"),
    "yellow": ("0x8b1a1a", "0xffe27a@0.95"),
    "ice": ("white", "0x1f4e79@0.88"),          # кыш темасы: муздак көк фондо ак жазуу
    "amber": ("0x2b1a00", "0xffb347@0.92"),       # жылуу кызгылт сары фондо кара жазуу (инкубатор темасы)
    "mint": ("white", "0x1e6b3a@0.90"),           # жашыл фондо ак жазуу (бройлер/ферма темасы)
    "berry": ("white", "0x7a1f3d@0.90"),          # кочкул кызыл фондо ак жазуу (порода тааныштыруу)
    "plum": ("white", "0x4a2a6b@0.90"),           # кызгылт көк фондо ак жазуу (тизме/рейтинг)
    "teal": ("white", "0x0b5563@0.90"),           # көгүлтүр-жашыл фондо ак жазуу (түшүндүрмө/маалымат)
}


def normalize(src, seconds, out, onscreen="", label="", tmp=".", motion=None, fade=0.0, text_style="dark"):
    is_img = src.lower().endswith(IMG_EXT)
    card = is_img and motion == "card"
    if card:
        vf = []          # негизи filter_complex'те (төмөндө), бул жерге fade/жазуулар гана кошулат
    elif is_img and motion in MOTIONS:
        vf = kenburns(motion, seconds) + ["setsar=1"]
    else:
        vf = ["scale=1080:1920:force_original_aspect_ratio=increase", "crop=1080:1920", "fps=30", "setsar=1"]
    for i, (text, y0, size) in enumerate([(onscreen, 0.12, 64), (label, 0.04, 36)]):
        # DejaVu шрифтинде жок эмодзилер (🥚 👇 ...) видеодо □ болуп чыгат — алып салабыз
        text = " ".join("".join(ch for ch in (text or "") if ord(ch) < 0x1F000).split())
        if not text:
            continue
        letters = [c for c in text if c.isalpha()]
        upper = letters and sum(c.isupper() for c in letters) / len(letters) > 0.6
        for j, line in enumerate(textwrap.wrap(text, 18 if upper else 20)[:4]):   # БАС тамгалар кененирээк   # ар сап өзүнчө: ffmpeg 7+ '\n'ди □ кылып көрсөтөт
            tf = os.path.join(tmp, f"t_{os.path.basename(out)}_{i}_{j}.txt")
            with open(tf, "w", encoding="utf-8") as f:
                f.write(line)
            y = f"h*{y0}+{j * int(size * 1.45)}"
            fg, bg = TEXT_STYLES.get(text_style, TEXT_STYLES["dark"]) if i == 0 else TEXT_STYLES["dark"]
            vf.append(f"drawtext=fontfile={FONT}:textfile={tf}:fontsize={size}:fontcolor={fg}:box=1:"
                      f"boxcolor={bg}:boxborderw=14:x=(w-text_w)/2:y={y}")
    if fade and seconds > 2 * fade + 0.2:      # жылмакай өтүү: ар кадр караңгыдан чыгып, караңгыга кирет
        vf += [f"fade=t=in:st=0:d={fade}", f"fade=t=out:st={seconds - fade:.2f}:d={fade}"]
    pre = ["-loop", "1"] if is_img else ["-stream_loop", "-1"]
    if card:
        # «карта»: сүрөт ортодо акырын чоңоёт, артында ошол сүрөттүн бүдөмүк/караңгы фону (кичине сүрөттөр үчүн)
        fc = (f"[0:v]fps=30,split=2[a][b];"
              f"[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:3,"
              f"eq=brightness=-0.18:saturation=0.85[bg];"
              f"[b]scale=w='980*(1+0.06*t/{seconds:.2f})':h=-2:eval=frame:flags=lanczos[fg];"
              # unsharp туруктуу өлчөмдө гана (өлчөмү өзгөргөн fg'де ffmpeg segfault берет)
              f"[bg][fg]overlay=x=(W-w)/2:y=(H-h)/2-60:eval=frame,unsharp=5:5:0.4,setsar=1[v]")
        # 2 кадам: ffmpeg 6.1 'overlay eval=frame' + drawtext бир графта segfault берет (код −11)
        base = out + ".card.mp4"
        _run(["ffmpeg", "-y", "-v", "error", *pre, "-i", src, "-t", f"{seconds:.2f}", "-an", "-filter_complex", fc,
              "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", base])
        if vf:
            _run(["ffmpeg", "-y", "-v", "error", "-i", base, "-an", "-vf", ",".join(vf),
                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out])
            os.remove(base)
        else:
            os.replace(base, out)
        return out
    _run(["ffmpeg", "-y", "-v", "error", *pre, "-i", src, "-t", f"{seconds:.2f}", "-an", "-vf", ",".join(vf),
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out])
    return out


def assemble(clips, voice, srt_path, out, music=None):
    work = os.path.dirname(out)
    lst = os.path.join(work, "concat.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(c)}'\n" for c in clips)
    joined = os.path.join(work, "joined.mp4")
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    total = duration(joined)
    style = "FontName=DejaVu Sans,Bold=1,FontSize=11,PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,BorderStyle=1,Outline=2,Alignment=2,MarginV=78"  # 288-масштаб: ≈520px ылдыйдан — Instagram'дын caption/баскыч аймагынан жогору (y<1440)
    vf = f"subtitles='{_escape(srt_path)}':force_style='{style}'"
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", joined, "-i", voice]
    if music:
        cmd += ["-stream_loop", "-1", "-i", music]
        # музыка диктор сүйлөгөндө автоматтык акырындайт (sidechain ducking)
        fc = ("[1:a]aresample=44100,asplit=2[v][vs];[2:a]aresample=44100,volume=0.30[m0];"
              "[m0][vs]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=500[m];"
              "[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5[a]")
    else:
        fc = "[1:a]aresample=44100,loudnorm=I=-16:TP=-1.5[a]"
    cmd += ["-filter_complex", fc, "-vf", vf, "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out]
    _run(cmd)
    return out


def fill_stock(shots, missing, stock, work):
    """Өз видеосу жок кадрларды стоктон толуктайт (real_farm эмес посттор үчүн гана чакырылат)."""
    lics, still = [], []
    for s in shots:
        if s["n"] in missing:
            try:
                path, lic = stock.fetch(s.get("visual", ""), float(s.get("duration", 4)), os.path.join(work, f"stock_{s['n']}.mp4"),
                                        query=s.get("stock_query"), require=s.get("stock_require"))
                s.update(source="stock", file=path, stock=lic)
                lics.append({"shot": s["n"], **lic})
            except Exception as e:
                fb = s.get("fallback_photo")
                fb = fb if not fb or os.path.isabs(fb) else os.path.join(os.path.dirname(__file__), fb)
                if fb and os.path.exists(fb):        # сток жок болсо — колдонуучунун сүрөтү (запас), AI'ге өтпөйт
                    log.get().warning("Кадр %s: сток табылган жок (%s) → запас сүрөт %s", s["n"], e, os.path.basename(fb))
                    s.update(source="photo", file=fb, motion=s.get("motion") or "card")
                    continue
                log.get().warning("Кадр %s үчүн сток табылган жок: %s", s["n"], e)
                still.append(s["n"])
    return lics, still


def clean_voice(path, head_ms=10, fade_in_ms=8, fade_out_ms=25):
    """Gemini TTS кемчилигин тазалайт (өлчөнгөн: Reels 14): башында ~0.3 мс жалган үлгүлөр, аягында ≤100 мс толук күчтөгү «чуу»
    (алдында санарип тынчтык) — бириктиргенде «чырт» болуп угулат. Аягындагы «чуу» эң акыркы ≥8 мс нөлдүк тынчтыктан кийин,
    ≤150 мс жана RMS>0.25 болсо кесилет. Анан баш/аягына кичине fade. Файл ордунда жазылат; башка түзүлүштү өзгөртпөйт."""
    import numpy as np
    with wave.open(path, "rb") as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        raw = np.frombuffer(w.readframes(n), "<i2")
    if ch != 1 or len(raw) < sr // 4:
        return False
    x = raw.astype(np.float32) / 32768
    x = x[int(sr * head_ms / 1000):]
    # аягындагы «чуу» (бир нече болушу мүмкүн, ортосунда нөлдүк тынчтык): акыркы 250 мс ичинде эң акыркы ≥8 мс нөлдүк тынчтык [r0, r1);
    # андан кийинкиси (≤150 мс, RMS>0.25) — жалган үн → кесилет; калбай калганга чейин (≤5 жолу) кайталанат.
    min_run = int(sr * 0.008)
    for _ in range(5):
        win = min(int(sr * 0.25), len(x))
        off = len(x) - win
        z = np.abs(x[off:]) < 1.5e-3                       # тынчтык: −56 дБ ичинде (толук нөл эмес, ызы-чуусу болушу мүмкүн)
        run, i = None, len(z) - 1
        while i >= 0:
            if z[i]:
                j = i
                while j >= 0 and z[j]:
                    j -= 1
                if i - j >= min_run:
                    run = (off + j + 1, off + i + 1)
                    break
                i = j
            else:
                i -= 1
        if run is None:
            break
        junk = x[run[1]:]
        if 0 < len(junk) <= int(sr * 0.15) and float(np.sqrt(np.mean(junk ** 2))) > 0.25:
            x = x[:run[0]]
        else:
            break
    fi, fo = int(sr * fade_in_ms / 1000), int(sr * fade_out_ms / 1000)
    if fi and len(x) > fi:
        x[:fi] *= np.linspace(0, 1, fi)
    if fo and len(x) > fo:
        x[-fo:] *= np.linspace(1, 0, fo)
    out = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(out.tobytes())
    return True


def synth_paragraphs(tts, text, work, gap=0.45, pause=30, cache_dir=None):
    """Ар абзацты өзүнчө TTS кылып, четтеги тынчтыкты кесип, бирдей тыныгуу менен бириктирет.
    Кайтарат (voice.wav, [ар абзацтын узундугу + тыныгуу]) — кадрлар ушул так узундукка коюлат.
    Квотаны үнөмдөө (бекер TTS: мүнөттүк чек): ConsistentTTS'тин кайра аракеттери КОЛДОНУЛБАЙТ (кыска абзацта тембр
    өлчөмү ишенимсиз, ар абзац 3 суроо жеп салат) — ар абзац бир жолу; тембр бириккен үндө текшерилип отчетко жазылат.
    429 болсо 65 сек күтүп 2 жолу кайра аракет."""
    inner = getattr(tts, "tts", tts)                      # ConsistentTTS ичиндеги чыныгы TTS
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    parts, lens = [], []
    for i, ptxt in enumerate(paras):
        raw = os.path.join(work, f"par{i:02d}_raw.wav")
        cached = None
        if cache_dir:                                           # жазылган абзац — кийинки аракеттерде кайра жазылбайт
            import hashlib, shutil
            key = hashlib.sha1(f"{getattr(inner, 'voice', '')}|{getattr(inner, 'style', '')}|{ptxt}".encode("utf-8")).hexdigest()[:16]
            cached = os.path.join(cache_dir, key + ".wav")
            os.makedirs(cache_dir, exist_ok=True)
        if cached and os.path.exists(cached):
            shutil.copy(cached, raw)
            log.get().info("Абзац %d: кэштен (TTS суроосу жок)", i + 1)
            hit = True
        else:
            hit = False
            for attempt in range(3):
                try:
                    inner.synth(ptxt, raw); break
                except VideoError as e:
                    if "квота" not in str(e) or attempt == 2:
                        raise
                    log.get().warning("TTS 429 (абзац %d) — 65 сек күтүп кайра аракет", i + 1); time.sleep(65)
            wc = len(ptxt.split())
            if wc >= 3 and duration(raw) / wc > 0.85:           # TTS кемчилиги: сөз кайталанды/узак тыным (норма ≈0.5 сек/сөз)
                log.get().warning("Абзац %d: %.2f сек/сөз — TTS кайталаган/созгон болушу мүмкүн, 1 жолу кайра жазылат", i + 1, duration(raw) / wc)
                alt = raw + ".retry.wav"
                try:
                    inner.synth(ptxt, alt)
                    if duration(alt) < duration(raw):
                        os.replace(alt, raw)
                except VideoError:
                    pass
                if os.path.exists(alt):
                    os.remove(alt)
            if cached:
                shutil.copy(raw, cached)
        clean_voice(raw)                                   # Gemini'нин башы/аягындагы «чырт» кемчилиги
        out = os.path.join(work, f"par{i:02d}.wav")
        af = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,"
              f"areverse,aresample=24000,apad=pad_dur={gap if i < len(paras) - 1 else 0.05}")
        _run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", af, "-ac", "1", out])
        parts.append(out); lens.append(duration(out))
        if i < len(paras) - 1 and pause and not hit:
            time.sleep(pause)
    lst = os.path.join(work, "par_list.txt")
    with open(lst, "w") as f:
        f.write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    voice = os.path.join(work, "voice.wav")
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-ar", "24000", "-ac", "1", voice])
    if hasattr(tts, "ref_path"):                          # бириккен үндү эталонго салыштыруу (тембр дрейфи)
        ref, sig = voice_signature(tts.ref_path), voice_signature(voice)
        d = signature_distance(sig, ref) if (sig and ref) else 0.0
        tts.report.append({"try": 1, "f0": round(sig[0]) if sig else None, "centroid": round(sig[1]) if sig else None,
                           "distance": round(d, 3), "mode": "paragraphs"})
        tts.last_model = getattr(inner, "last_model", None)
        log.get().info("Үн шайкештиги (бириккен, %d абзац): айырма=%.0f%% (чек %.0f%%)", len(paras), d * 100, tts.tol * 100)
        if d > tts.tol:
            log.get().warning("Үн эталондон %.0f%% айырмаланат — кулак менен текшериңиз", d * 100)
    return voice, lens


def silences(voice, min_silence=0.25):
    """Үндөгү тыныгуулар [(башы, аягы)] (ffmpeg silencedetect)."""
    import re
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", voice, "-af", f"silencedetect=n=-38dB:d={min_silence}", "-f", "null", "-"],
                       capture_output=True, text=True)
    st = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", r.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r.stderr)]
    return [(x, y) for x, y in zip(st, en) if x > 0.3]


def paragraph_breaks(voice, n_breaks, expected=None, vlen=None):
    """Абзацтардын чеги (тыныгуулардын ортосу), убакыт ирети менен. expected (сөз санынан болжолдонгон чектер)
    берилсе — ар чекке ага эң жакын, узунураак тыныгуу тандалат (сүйлөмдүн ичиндеги узун тыным абзац чеги
    болуп калбасын); болбосо эң узун n_breaks тыныгуу. Табылбаса None."""
    sil = silences(voice)
    if len(sil) < n_breaks:
        return None
    if not expected:
        best = sorted(sorted(sil, key=lambda x: x[1] - x[0], reverse=True)[:n_breaks])
        return [(x + y) / 2 for x, y in best]
    out, i0 = [], 0
    win = max(2.5, (vlen or 60) * 0.06)
    for k, e in enumerate(expected):
        left = n_breaks - k - 1                                # кийинки чектерге калтыруу керек болгон тыныгуулар
        cand = [(j, x, y) for j, (x, y) in enumerate(sil) if j >= i0 and j < len(sil) - left]
        if not cand:
            return None
        j, x, y = min(cand, key=lambda c: abs((c[1] + c[2]) / 2 - e) / win - 1.2 * min(c[2] - c[1], 1.0))
        out.append((x + y) / 2); i0 = j + 1
    return out


def align_to_paragraphs(shots, voice, vlen, pad=0.5):
    """Кадрлардын «seg» (абзац номери) талаасы болсо: ар абзацтын кадрлары ошол абзац үнү менен бирге башталат.
    Чектер — үндөгү тыныгуулар (сөз санынан болжолдонгон убакытка жакыны). Ишенимсиз болсо False (анда fit_durations)."""
    if not shots or any("seg" not in s for s in shots):
        return False
    segs = sorted({s["seg"] for s in shots})
    if segs != list(range(len(segs))):
        return False
    expected = None
    if all(s.get("words") for s in shots):
        wseg = [sum(s["words"] for s in shots if s["seg"] == g) for g in segs]
        acc, expected = 0, []
        for w in wseg[:-1]:
            acc += w; expected.append(vlen * acc / sum(wseg))
    br = paragraph_breaks(voice, len(segs) - 1, expected, vlen) if len(segs) > 1 else []
    if br is None:
        return False
    edges = [0.0] + br + [vlen + pad]
    if expected:                       # текшерүү: абзацтын узундугу сөз санынан 2 эседен ашык айырмаланбасын
        exp_edges = [0.0] + expected + [vlen + pad]
        for g in segs:
            exp = exp_edges[g + 1] - exp_edges[g]; got = edges[g + 1] - edges[g]
            if not (0.5 * exp <= got <= 2.0 * exp):
                log.get().warning("Абзац %d: %.1f сек (күтүлгөн ~%.1f) — тегиздөө ишенимсиз, fit_durations колдонулат", g, got, exp)
                return False
    for g in segs:
        mine = [s for s in shots if s["seg"] == g]
        L = edges[g + 1] - edges[g]
        w = [float(s.get("weight", 1)) for s in mine]
        for s, wi in zip(mine, w):
            s["duration"] = round(max(L * wi / sum(w), 0.8), 3)
    log.get().info("Кадрлар абзацтарга тегизделди: чектер %s", [round(x, 2) for x in br])
    return True


def fit_durations(shots, voice_seconds, pad=0.5, max_shot=8.0):
    """Кадрлардын узундугун диктордун узундугуна пропорционалдуу тууралайт (акыркы кадр гана узарбасын)."""
    plan = sum(float(s.get("duration", 3)) for s in shots) or 1
    target = voice_seconds + pad
    if plan > target + 1.0:                       # план узун болсо — пропорционалдуу кыскартуу (үнсүз аяк болбосун)
        k = target / plan
        for s in shots:
            s["duration"] = round(max(float(s.get("duration", 3)) * k, 1.5), 2)
        return shots
    if target > plan:
        k = target / plan
        for s in shots:
            s["duration"] = round(min(float(s.get("duration", 3)) * k, max_shot), 2)
        rest = target - sum(s["duration"] for s in shots)
        if rest > 0.05:
            shots[-1]["duration"] = round(shots[-1]["duration"] + rest, 2)
    return shots


def build(post, post_dir, veo, tts, assets_dir, allow_ai_fallback=False, niche=None, stock=None):
    """Толук Reel. Кайтарат dict: status = ready | needs_footage | failed."""
    L = log.get()
    cfg = settings.load_settings()["video"]
    lang = post.get("lang", "ky")
    shots, missing = resolve_shots(post, assets_dir, allow_ai_fallback)
    licenses = []
    if missing and stock is not None and post.get("content_type") != "real_farm":
        work0 = os.path.join(post_dir, "work")
        os.makedirs(work0, exist_ok=True)
        licenses, missing = fill_stock(shots, missing, stock, work0)
    if missing:
        L.warning("Реалдуу видео жетишпейт: кадр %s → assets/real/ ичине файл кошуңуз", missing)
        return {"status": "needs_footage", "missing_real_shots": missing, "shots": shots}
    os.makedirs(post_dir, exist_ok=True)
    work = os.path.join(post_dir, "work")
    os.makedirs(work, exist_ok=True)
    try:
        par_cues = None
        per_par = post.get("tts_per_paragraph") and shots and all("seg" in s_ for s_ in shots)
        if per_par:
            voice, par_len = synth_paragraphs(tts, post["voiceover"], work, float(post.get("paragraph_gap", 0.45)),
                                              float(os.environ.get("POULTRY_TTS_PAUSE", "30")),
                                              os.environ.get("POULTRY_TTS_CACHE") or None)
        else:
            voice, par_len = tts.synth(post["voiceover"], os.path.join(work, "voice.wav")), None
        tempo = float(post.get("voice_tempo") or 1.0)
        if abs(tempo - 1.0) > 0.01:                # үндүн ылдамдыгы (тону өзгөрбөйт)
            fast = os.path.join(work, "voice_tempo.wav")
            _run(["ffmpeg", "-y", "-v", "error", "-i", voice, "-filter:a", f"atempo={tempo}", fast])
            voice = fast
        vlen = duration(voice)
        if par_len and len(par_len) == len({s_["seg"] for s_ in shots}):
            k_ = vlen / sum(par_len)                       # voice_tempo өзгөрткөн болсо — пропорция
            for g, L in enumerate(par_len):
                mine = [s_ for s_ in shots if s_["seg"] == g]
                for s_ in mine:
                    s_["duration"] = round(L * k_ / len(mine) + (0.5 / len(mine) if g == len(par_len) - 1 else 0), 3)
            log.get().info("Кадрлар абзацтардын так узундугуна коюлду (ар абзац өзүнчө TTS): %s", [round(x * k_, 2) for x in par_len])
            par_cues = []
            gap_ = float(post.get("paragraph_gap", 0.45))
            t_ = 0.0
            for g_, (ptxt_, L_) in enumerate(zip([x for x in post["voiceover"].split("\n\n") if x.strip()], par_len)):
                Lk = L_ * k_
                speech = max(Lk - (gap_ * k_ if g_ < len(par_len) - 1 else 0.05 * k_), 0.5)
                pf = os.path.join(work, f"par{g_:02d}.wav")
                sil = [(x * k_, y * k_) for x, y in silences(pf, 0.15) if y < speech / k_ - 0.05] if os.path.exists(pf) else []
                par_cues += paragraph_cues(ptxt_, t_, speech, sil)
                t_ += Lk
        elif not align_to_paragraphs(shots, voice, vlen):
            fit_durations(shots, vlen)
        clips = []
        style = niche.style_bible if niche else ""
        kinetic_mode = post.get("template") in ("kinetic", "living", "remotion")
        for s in ([] if kinetic_mode else shots):
            sec = float(s.get("duration", 3))
            if s["source"] == "ai":
                src = veo.generate(f"{style} Scene: {s['visual']}", sec, os.path.join(work, f"ai_{s['n']}.mp4"))
            else:
                src = s["file"]
            label = cfg["ai_label"][lang] if s["source"] == "ai" else ""
            clips.append(normalize(src, sec, os.path.join(work, f"c{s['n']}.mp4"), s.get("onscreen", ""), label, work,
                                   motion=s.get("motion"), fade=float(post.get("fade", 0) or 0),
                                   text_style=post.get("text_style", "dark")))
        total = sum(float(s.get("duration", 3)) for s in shots)
        sp = os.path.join(work, "subs.srt")
        with open(sp, "w", encoding="utf-8") as f:
            f.write(cues_to_srt(par_cues) if par_cues else srt(post["voiceover"], total))
        music = next(iter(sorted(glob.glob(os.path.join(assets_dir, "music", "*.mp3")) + glob.glob(os.path.join(assets_dir, "music", "*.wav")))), None)
        music_info = {"source": "file", "path": os.path.basename(music)} if music else None
        mode = post.get("music", settings.load_settings()["video"].get("music", "generated"))
        if not music and mode == "generated":       # өз обонубуз: лицензия таза, ар видеого башка
            from . import music_gen
            music = os.path.join(work, "music.wav")
            music_info = music_gen.generate(music, total + 1, post.get("id") or post.get("voiceover", ""), post.get("music_mood", "warm"))
        if kinetic_mode:
            cues = par_cues or paragraph_cues(post["voiceover"].replace("\n\n", " "), 0.0, total)
            if post.get("template") == "remotion":
                from . import remotion_reel
                out = remotion_reel.render(shots, cues, voice, music, os.path.join(post_dir, "final.mp4"), work)
            elif post.get("template") == "living":
                from . import living
                out = living.render(shots, cues, voice, music, os.path.join(post_dir, "final.mp4"), work)
            else:
                from . import kinetic
                out = kinetic.render(shots, cues, voice, music, os.path.join(post_dir, "final.mp4"), work)
        else:
            out = assemble(clips, voice, sp, os.path.join(post_dir, "final.mp4"), music)
    except Exception as e:
        L.error("Видео жасоо ката: %s", e)
        return {"status": "failed", "error": str(e)}
    with open(os.path.join(post_dir, "shots.json"), "w", encoding="utf-8") as f:
        json.dump(shots, f, ensure_ascii=False, indent=2)
    if licenses:
        with open(os.path.join(post_dir, "licenses.json"), "w", encoding="utf-8") as f:
            json.dump(licenses, f, ensure_ascii=False, indent=2)
    post["music_info"] = music_info
    return {"status": "ready", "path": out, "tts_model": getattr(tts, "last_model", None), "music": music_info,
            "ai_shots": sum(s["source"] == "ai" for s in shots),
            "stock_shots": sum(s["source"] == "stock" for s in shots), "shots": shots, "licenses": licenses}
