import json, os, subprocess, urllib.request
V = {'narrator': 'aura-2-zeus-en', 'marta': 'aura-2-athena-en', 'leo': 'aura-2-apollo-en', 'dana': 'aura-2-thalia-en'}
for l in json.load(open('script.json'))['lines']:
    out = f"voice/{l['id']}.mp3"
    if os.path.exists(out): continue
    req = urllib.request.Request(f"https://api.deepgram.com/v1/speak?model={V[l['who']]}&encoding=mp3", data=json.dumps({'text': l['text']}).encode(),
        headers={'Authorization': 'Token ' + os.environ.get('DEEPGRAM_API_KEY', 'proxy'), 'Content-Type': 'application/json'})
    open('voice/raw.tmp', 'wb').write(urllib.request.urlopen(req, timeout=90).read())
    pad = .65 if l['who'] == 'narrator' else .45
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'mp3', '-i', 'voice/raw.tmp', '-af', f'silenceremove=start_periods=1:start_threshold=-50dB,apad=pad_dur={pad}', '-q:a', '2', out], check=True)
    os.remove('voice/raw.tmp')
