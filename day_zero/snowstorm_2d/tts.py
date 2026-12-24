"""Narration with Deepgram Aura (one file per line). Key: DEEPGRAM_API_KEY (any value behind a key-injecting proxy)."""
import json, os, sys, urllib.request, wave
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
key = os.environ.get('DEEPGRAM_API_KEY', 'proxy')
durations = {}
for line in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'script.json'))):
    f = os.path.join(out, line['id'] + '.wav')
    req = urllib.request.Request('https://api.deepgram.com/v1/speak?model=aura-2-arcas-en&encoding=linear16&container=wav&sample_rate=48000',
        data=json.dumps({'text': line['text']}).encode(), headers={'Authorization': 'Token ' + key, 'Content-Type': 'application/json'})
    data = urllib.request.urlopen(req, timeout=60).read()
    open(f, 'wb').write(data)
    # streamed WAV headers carry no real length, so measure the payload
    pos = data.find(b'data') + 8
    with wave.open(f) as w: rate, width, ch = w.getframerate(), w.getsampwidth(), w.getnchannels()
    durations[line['id']] = round((len(data) - pos) / (rate * width * ch), 3)
json.dump(durations, open(os.path.join(out, 'durations.json'), 'w'))
print(durations, 'total', round(sum(durations.values()), 1))
