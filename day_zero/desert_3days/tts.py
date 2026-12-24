import json, os, urllib.request
V = {'narrator': 'aura-2-orpheus-en', 'nadia': 'aura-2-andromeda-en', 'sami': 'aura-2-luna-en', 'ortiz': 'aura-2-orion-en'}
os.makedirs('voice', exist_ok=True)
for l in json.load(open('script.json'))['lines']:
    req = urllib.request.Request(f"https://api.deepgram.com/v1/speak?model={V[l['who']]}&encoding=mp3", data=json.dumps({'text': l['text']}).encode(),
        headers={'Authorization': 'Token ' + os.environ.get('DEEPGRAM_API_KEY', 'proxy'), 'Content-Type': 'application/json'})
    open(f"voice/{l['id']}.mp3", 'wb').write(urllib.request.urlopen(req, timeout=60).read())
