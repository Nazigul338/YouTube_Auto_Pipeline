"""script.txt → narration.json: ар бөлүм бир TTS суроосу; [эмоция] белгилери Gemini тегдерине айланат."""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
TAGS = {"calm": "[calm]", "warm": "[warm]", "playful": "[playfully]", "slowly": "[slowly]", "excited": "[excited]",
        "quieter": "[quietly]", "focused": "[curious]", "very quietly": "[whispers]", "urgent": "[urgent]",
        "low": "[low voice]", "breaking": "[voice breaking]", "firm, soft": "[softly]", "whisper": "[whispers]",
        "gentle": "[gently]", "smiling through tears": "[tearfully]", "last line, soft": "[softly]"}

sections, cur = [], None
for line in (HERE / "script.txt").read_text(encoding="utf-8").splitlines():
    m = re.match(r"=== \d+\. (.+) ===", line)
    if m:
        cur = {"name": m[1], "lines": []}
        sections.append(cur)
        continue
    line = line.strip()
    if cur is None or not line or line == "END" or line.startswith("("):
        continue
    if line.startswith("["):
        cur["pending"] = TAGS[line.strip("[]")]
        continue
    tag = cur.pop("pending", "")
    cur["lines"].append(f"{tag} {line}".strip())

out = [{"name": s["name"], "text": "\n".join(s["lines"])} for s in sections]
(HERE / "narration.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print([(s["name"], len(s["text"])) for s in out])
