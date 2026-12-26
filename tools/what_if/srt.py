"""Англисче субтитр: текст — сценарийден, убакыт — Deepgram сөздөрүнөн. Колдонуу: srt.py <workdir> <out.srt>"""
import difflib
import json
import os
import re
import sys

W = sys.argv[1]
data = json.load(open(W + "/words.json"))
nar = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wi10/narration.json")))
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
cues = []
for i, sec in enumerate(nar[: len(data["words"])]):
    text = re.sub(r"\[[^\]]*\]", " ", sec["text"])
    words = text.split()
    heard = data["words"][i]
    times = [None] * len(words)
    sm = difflib.SequenceMatcher(a=[norm(w) for w in words], b=[norm(h[0]) for h in heard], autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = heard[b + k][1:]
    for k in range(len(words)):
        if times[k] is None:
            before = next((times[j][1] for j in range(k - 1, -1, -1) if times[j]), data["offs"][i])
            after = next((times[j][0] for j in range(k + 1, len(words)) if times[j]), before + .4)
            times[k] = [before, max(before + .15, min(after, before + .5))]
    line = []
    for k, w in enumerate(words):
        line.append((w, *times[k]))
        size = sum(len(x[0]) + 1 for x in line)
        if k == len(words) - 1 or size > 70 or (re.search(r'[.?!]["”]?$', w) and size > 25) or (times[k + 1][0] - times[k][1] > .7):
            cues.append([line[0][1], line[-1][2] + .15, " ".join(x[0] for x in line)])
            line = []
for a, b in zip(cues, cues[1:]):
    a[1] = min(a[1], b[0])
ts = lambda t: f"{int(t // 3600):02}:{int(t // 60 % 60):02}:{int(t % 60):02},{int(t * 1000 % 1000):03}"
with open(sys.argv[2], "w") as f:
    for n, (a, b, s) in enumerate(cues, 1):
        f.write(f"{n}\n{ts(a)} --> {ts(b)}\n{s}\n\n")
print(len(cues), "cues")
