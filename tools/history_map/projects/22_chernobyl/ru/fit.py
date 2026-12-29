"""Place each Russian paragraph at the start of the matching Spanish paragraph → voice.wav, ru.srt"""
import json,re,difflib,subprocess,wave,pathlib,sys
import numpy as np
from faster_whisper import WhisperModel
P=pathlib.Path(sys.argv[1]);W=pathlib.Path(sys.argv[2]);sr=24000  # W holds p1..p4/Rasalgethi.mp3 (gh run download, ids in ru/runs.txt)
S=json.loads((P/'story.json').read_text());D=S['durationSec'];es=S['words']
src=(P/'join.py').read_text();NUM=eval(src[src.index('NUM=[')+4:src.index('\nD=S')])
T='\n'.join((P/f'p{i}.txt').read_text().strip() for i in(1,2,3,4))
for x,y in NUM:T=T.replace(x,y)
starts=[];k=0
for par in T.split('\n'):
    assert es[k]['w']==par.split()[0],(es[k],par[:30]);starts.append(es[k]['start']);k+=len(par.split())
assert k==len(es)
M=WhisperModel('small',compute_type='int8');N=lambda s:re.sub(r'[^а-я0-9]','',s.lower().replace('ё','е'))
segs=[];cues=[];n=0
for i in (1,2,3,4):
    f=W/f'p{i}'/'Rasalgethi.mp3'
    dec=lambda r:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',str(f),'-f','f32le','-ac','1','-ar',str(r),'-'],capture_output=True,check=True).stdout,np.float32)
    a=dec(sr);R=[w for s in M.transcribe(dec(16000),language='ru',word_timestamps=True,condition_on_previous_text=False)[0] for w in s.words]
    pars=(P/'ru'/f'p{i}.txt').read_text().strip().split('\n');toks=[t for p in pars for t in p.split() if N(t)]
    tm=[None]*len(toks);m=difflib.SequenceMatcher(None,[N(t) for t in toks],[N(w.word) for w in R],autojunk=False)
    for i0,j0,l in m.get_matching_blocks():
        for q in range(l):tm[i0+q]=(R[j0+q].start,R[j0+q].end)
    print('part',i,'matched',sum(x is not None for x in tm),'/',len(toks))
    known=[(j,x) for j,x in enumerate(tm) if x]
    xs=[j for j,_ in known];s_=np.interp(range(len(toks)),xs,[x[0] for _,x in known]);e_=np.interp(range(len(toks)),xs,[x[1] for _,x in known])
    # cut between paragraphs at the quietest 0.1 s inside the pause
    bounds=[0.0];c=0
    for p in pars[:-1]:
        c+=len([t for t in p.split() if N(t)]);lo,hi=e_[c-1]-.15,s_[c]+.15
        g=np.arange(lo,max(hi,lo+.12),.02);bounds.append(float(min(g,key=lambda t:np.abs(a[int(t*sr):int((t+.1)*sr)]).mean()))+.05)
    bounds.append(len(a)/sr);c=0
    for j,p in enumerate(pars):
        x=a[int(bounds[j]*sr):int(bounds[j+1]*sr)];loud=np.where(np.abs(x)>.012)[0];lead=max(0,loud[0]-int(.05*sr));x=x[lead:loud[-1]+int(.15*sr)]
        pt=[t for t in p.split() if N(t)];off=bounds[j]+lead/sr
        sent=[];acc=[]
        for q,t in enumerate(pt):
            acc.append(q)
            if t[-1] in '.?!' or len(' '.join(pt[z] for z in acc))>70 or q==len(pt)-1:sent.append(acc);acc=[]
        segs.append((x,[(s_[c+q[0]]-off,e_[c+q[-1]]-off,' '.join(pt[z] for z in q)) for q in sent]));c+=len(pt)
out=np.zeros(int(sr*D),np.float32);end=0.;worst=0
def tempo(x,f):
    r=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ac','1','-ar',str(sr),'-i','-','-af',f'atempo={f:.4f}','-f','f32le','-'],input=x.tobytes(),capture_output=True,check=True).stdout
    return np.frombuffer(r,np.float32)
for j,(x,sent) in enumerate(segs):
    nxt=starts[j+1] if j+1<len(starts) else D-.6;t0=max(starts[j],end+.2);room=nxt-t0-.2;d=len(x)/sr;f=max(1.,min(1.2,d/room))
    if f>1.005:x=tempo(x,f)
    i0=int(t0*sr);l=min(len(x),len(out)-i0);assert l>len(x)-sr//10,('cut off',j);out[i0:i0+l]+=x[:l];end=t0+len(x)/sr;worst=max(worst,t0-starts[j])
    cues+=[(t0+a_/f,t0+b_/f,s) for a_,b_,s in sent]
    print(j,'es',round(starts[j],1),'ru',round(t0,1),'tempo',round(f,2))
print('max late',round(worst,2),'end',round(end,1),'of',D)
w=wave.open(str(W/'voice.wav'),'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(out,-1,1)*32767).astype('<i2').tobytes());w.close()
ts=lambda t:'%02d:%02d:%02d,%03d'%(t//3600,t%3600//60,t%60,round(t*1000)%1000)
(W/'22_chernobyl.ru.srt').write_text(''.join(f'{i+1}\n{ts(a_)} --> {ts(max(a_+.6,min(b_+.15,cues[i+1][0] if i+1<len(cues) else D)))}\n{s}\n\n' for i,(a_,b_,s) in enumerate(cues)))
