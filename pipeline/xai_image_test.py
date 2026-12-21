"""xAI Image Generation: one test illustration -> PNG. Never prints the API key.
Env: XAI_API_KEY (secret), XAI_MODEL, XAI_PROMPT, XAI_ASPECT, XAI_RES, XAI_QUALITY. Output: out/xai_image_test/."""
import base64, io, json, os, sys, urllib.request, urllib.error

ENDPOINT = "https://api.x.ai/v1/images/generations"
KEY = os.environ.get("XAI_API_KEY", "").strip().strip("\"'").strip()  # secret sometimes pasted with newline/quotes
if not KEY:
    sys.exit("XAI_API_KEY is empty: add it in GitHub -> Settings -> Secrets -> Actions")
MODEL = os.environ.get("XAI_MODEL") or "grok-imagine-image-2.0"
PROMPT = os.environ.get("XAI_PROMPT") or (
    "Historical illustration in the style of an aged 19th-century engraving: a wooden sailing fleet approaching a "
    "fortified harbour at dawn, warm sepia tones, dramatic sky, no people in close-up, no text, no logos.")
body = {"model": MODEL, "prompt": PROMPT, "n": 1, "response_format": "b64_json"}
for k, e in (("aspect_ratio", "XAI_ASPECT"), ("resolution", "XAI_RES"), ("quality", "XAI_QUALITY")):
    if os.environ.get(e): body[k] = os.environ[e]
os.makedirs("out/xai_image_test", exist_ok=True)


def call(b):
    req = urllib.request.Request(ENDPOINT, data=json.dumps(b).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "history-map-test/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def safe(s):  # never let the key appear in any output
    return str(s).replace(KEY, "***")


try:
    try:
        resp = call(body)
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")[:600]
        print("HTTP", e.code, safe(txt))
        if e.code == 400 and "response_format" in txt:  # fall back to the URL form
            body.pop("response_format"); resp = call(body)
        else:
            sys.exit(1)
except urllib.error.URLError as e:
    sys.exit("network error: " + safe(e))
d = resp["data"][0] if "data" in resp else resp
print("response keys:", sorted(d.keys()), "model:", resp.get("model", MODEL))
if d.get("b64_json"):
    raw = base64.b64decode(d["b64_json"]); src = "b64_json"
elif d.get("url"):
    with urllib.request.urlopen(d["url"], timeout=120) as r: raw = r.read()
    src = "url"
else:
    sys.exit("no image in response: " + safe(json.dumps(resp)[:300]))
kind = "png" if raw[:8] == b"\x89PNG\r\n\x1a\n" else "jpeg" if raw[:3] == b"\xff\xd8\xff" else "webp" if raw[8:12] == b"WEBP" else "unknown"
print(f"received via {src}: {len(raw)} bytes, native format = {kind}")
from PIL import Image
im = Image.open(io.BytesIO(raw)); im.load()
print("size:", im.size, "mode:", im.mode)
open(f"out/xai_image_test/native.{kind if kind != 'unknown' else 'bin'}", "wb").write(raw)
im.convert("RGB").save("out/xai_image_test/test.png", format="PNG", optimize=True)
chk = Image.open("out/xai_image_test/test.png"); chk.verify()
print("PNG saved OK:", os.path.getsize("out/xai_image_test/test.png"), "bytes")
json.dump({"model": MODEL, "endpoint": ENDPOINT, "native_format": kind, "size": im.size, "request_params": {k: v for k, v in body.items() if k != "prompt"}},
          open("out/xai_image_test/report.json", "w"), indent=1)
