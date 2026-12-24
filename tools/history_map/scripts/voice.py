"""Tidy a narration and time its words: python scripts/voice.py raw.mp3 outdir [tempo] [pause]
Shortens pauses to `pause` seconds, sets -16 LUFS, writes outdir/voice.wav and outdir/words.json (faster-whisper)."""
import json,re,subprocess,sys
import numpy as np
raw,out=sys.argv[1:3];tempo=float(sys.argv[3]) if len(sys.argv)>3 else 1.04;keep=float(sys.argv[4]) if len(sys.argv)>4 else .38
o=subprocess.run(['ffmpeg','-hide_banner','-i',raw,'-af','silencedetect=n=-38dB:d=0.25','-f','null','-'],capture_output=True,text=True).stderr
h,m,s=re.search(r'Duration: (\d+):(\d+):([\d.]+)',o).groups();D=int(h)*3600+int(m)*60+float(s)
st=[float(x) for x in re.findall(r'silence_start: (-?[\d.]+)',o)];en=[float(x) for x in re.findall(r'silence_end: ([\d.]+)',o)]+[D]
seg=[];p=0
for a,b in zip(st,en):
    if a<.05: p=max(0,b-.05);continue
    if b>=D-.05: D=a+.12;break
    k=min(b-a,keep);seg.append((p,a+k/2));p=b-k/2
seg.append((p,D))
f=[f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={b-a-.008:.3f}:d=0.008[a{i}]" for i,(a,b) in enumerate(seg)]
f.append(''.join(f'[a{i}]' for i in range(len(seg)))+f"concat=n={len(seg)}:v=0:a=1,atempo={tempo},highpass=f=70,loudnorm=I=-16:TP=-2:LRA=9[o]")
subprocess.run(['ffmpeg','-y','-v','error','-i',raw,'-filter_complex',';'.join(f),'-map','[o]','-ar','48000','-ac','1',f'{out}/voice.wav'],check=True)
from faster_whisper import WhisperModel
pcm=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{out}/voice.wav','-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout,np.float32)
g,_=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=3).transcribe(pcm,language='es',word_timestamps=True,condition_on_previous_text=False)
w=[dict(w=x.word.strip(),start=round(float(x.start),3),end=round(float(x.end),3)) for q in g for x in q.words]
json.dump(dict(words=w,duration=len(pcm)/16000),open(f'{out}/words.json','w'),ensure_ascii=False,indent=0)
print(len(pcm)/16000);print(' '.join(f"{x['w']}[{x['start']}]" for x in w))
