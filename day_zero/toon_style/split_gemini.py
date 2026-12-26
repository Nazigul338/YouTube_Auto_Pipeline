# split grouped Gemini TTS wavs into one mp3 per line, using word timestamps
import numpy as np, json, re, difflib, subprocess, sys, os, urllib.request
src, dst = sys.argv[1], sys.argv[2]
script = {l['id']: l['text'] for l in json.load(open(os.path.join(dst, '..', 'script.json')))['lines']}
who = {l['id']: l['who'] for l in json.load(open(os.path.join(dst, '..', 'script.json')))['lines']}
norm = lambda s: re.findall(r'[a-z0-9]+', s.lower())
bad = []
for c in json.load(open(os.path.join(src, 'chunks.json'))):
    f = os.path.join(src, c['file'])
    if not os.path.exists(f): bad.append(('missing', c['file'])); continue
    req = urllib.request.Request('https://api.deepgram.com/v1/listen?model=nova-3&smart_format=false&numerals=false', data=open(f, 'rb').read(), headers={'Authorization': 'Token proxy', 'Content-Type': 'audio/wav'})
    words = json.load(urllib.request.urlopen(req, timeout=120))['results']['channels'][0]['alternatives'][0]['words']
    got, gi = [], []
    for k, w in enumerate(words):
        for t in norm(w['word']): got.append(t); gi.append(k)
    ref, owner = [], []
    for i in c['ids']:
        for t in norm(script[i]): ref.append(t); owner.append(i)
    m = {}
    for a, b, n in difflib.SequenceMatcher(None, ref, got, autojunk=False).get_matching_blocks():
        for k in range(n): m[a + k] = gi[b + k]
    span = {}
    for i in c['ids']:
        idx = [m[k] for k in range(len(ref)) if owner[k] == i and k in m]
        total = owner.count(i)
        if len(idx) < total * .6: bad.append(('weak', i, len(idx), total))
        if idx: span[i] = [words[min(idx)]['start'], words[max(idx)]['end'], words[max(idx)]['start']]
    ids = [i for i in c['ids'] if i in span]
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]))
    # cut in the quietest long pause between two lines (word ends from the recogniser run into the next word)
    pcm = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout, '<i2') / 32768
    h = 160; e = np.array([np.sqrt(np.mean(pcm[k:k + h] ** 2)) for k in range(0, len(pcm) - h, h)])
    def cut(a, b):
        lo, hi = int((span[a][2] + .08) * 100), int((span[b][0] + .22) * 100); best = (0, 0); k = lo
        while k < min(hi, len(e)):
            j = k
            while j < len(e) and e[j] < 10 ** (-40 / 20): j += 1
            if j - k > best[0]: best = (j - k, (k + j) / 2)
            k = max(j, k) + 1
        if best[0] < 8: bad.append(('no pause', a, b)); return (span[a][1] + span[b][0]) / 2
        return best[1] / 100
    cuts = [0] + [cut(a, b) for a, b in zip(ids, ids[1:])] + [dur]
    for n, i in enumerate(ids):
        pad = .65 if who[i] == 'narrator' else .45
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f, '-ss', f'{cuts[n]:.3f}', '-to', f'{cuts[n+1]:.3f}', '-af',
            f'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur={pad}', '-q:a', '2', os.path.join(dst, i + '.mp3')], check=True)
print('lines written:', len([x for x in os.listdir(dst) if x.endswith('.mp3')]), 'of', len(script)); print('problems:', bad)
