"""Joins the four Gemini TTS parts (out/p1..p4.mp3) and gives every script word its time. Script = truth for spelling,
whisper = truth for time → voice.wav, words.json, script.txt"""
import json,re,difflib,unicodedata,wave,pathlib,subprocess
import numpy as np
from faster_whisper import WhisperModel
h=pathlib.Path(__file__).parent;o=h/'out';sr=24000
M=WhisperModel('small',compute_type='int8');W=[];out=[];pos=0.
for i in (1,2,3,4):
    dec=lambda r:subprocess.run(['ffmpeg','-v','error','-i',str(o/f'p{i}.mp3'),'-f','f32le','-ac','1','-ar',str(r),'-'],capture_output=True,check=True).stdout
    a=np.frombuffer(dec(sr),np.float32);b=np.frombuffer(dec(16000),np.float32)
    for s in M.transcribe(b,language='es',word_timestamps=True,condition_on_previous_text=False)[0]:
        W+=[dict(w=w.word.strip(),start=pos+float(w.start),end=pos+float(w.end)) for w in s.words]
    gap=np.zeros(int(sr*.45),np.float32);out+=[a,gap];pos+=(len(a)+len(gap))/sr
out.append(np.zeros(int(sr*1.8),np.float32));v=np.concatenate(out)
w=wave.open(str(h/'voice.wav'),'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(v,-1,1)*32767).astype('<i2').tobytes());w.close()
S='\n'.join((h/f'p{i}.txt').read_text().strip() for i in(1,2,3,4));(h/'script.txt').write_text(S+'\n')
NUM=[('mil novecientos ochenta y seis','1986'),('mil novecientos ochenta y siete','1987'),('dos mil dieciséis','2016'),('dos mil veinticinco','2025'),('el año dos mil','el año 2000'),
 ('las doce y veintiocho','las 00:28'),('La una, veintitrés minutos y cuatro segundos','Las 01:23:04'),('La una, veintitrés minutos y cuarenta segundos','Las 01:23:40'),
 ('Ciento treinta y cuatro','134'),('Veintiocho murieron','28 murieron'),('Veinticinco de abril','25 de abril'),('Veintiséis de abril','26 de abril'),('veintisiete de abril','27 de abril'),('veintiocho de abril','28 de abril'),('cuatro mil muertes','4.000 muertes')]
D=S
for x,y in NUM:assert x in D,x;D=D.replace(x,y)
toks=D.split();N=lambda s:re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode())
a=[N(t) for t in toks];b=[N(x['w']) for x in W];T=[None]*len(toks)
for op,i0,i1,j0,j1 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
    if op=='equal':
        for i,j in zip(range(i0,i1),range(j0,j1)):T[i]=(W[j]['start'],W[j]['end'])
    elif i1>i0:
        s=W[j0]['start'] if j1>j0 else W[max(0,j0-1)]['end'];e=W[j1-1]['end'] if j1>j0 else s+.05*(i1-i0);L=np.cumsum([0]+[len(x)+1 for x in a[i0:i1]]);L=L/L[-1]
        for k,i in enumerate(range(i0,i1)):T[i]=(s+(e-s)*L[k],s+(e-s)*L[k+1])
        print(op,toks[i0:i1],[x['w'] for x in W[j0:j1]])
    else:print('extra',[(x['w'],round(x['start'],1)) for x in W[j0:j1]])
# whisper can skip a short sentence in a long pass (part 2: «El techo desaparece»): re-time crushed words from a short window
def nw(x):return N(x)
i=0
while i<len(toks):
    if T[i][1]-T[i][0]<.08:
        j=i
        while j<len(toks) and T[j][1]-T[j][0]<.25:j+=1
        if j-i>=3:
            lo,hi=max(0,i-4),min(len(toks)-1,j+4);t0,t1=T[lo][0],T[hi][1]
            x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(t0),'-to',str(t1),'-i',str(h/'voice.wav'),'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout,np.float32)
            R=[w for s_ in M.transcribe(x,language='es',word_timestamps=True,condition_on_previous_text=False)[0] for w in s_.words]
            m=difflib.SequenceMatcher(None,a[lo:hi+1],[nw(w.word) for w in R],autojunk=False)
            for i0,j0,n_ in m.get_matching_blocks():
                for k in range(n_):T[lo+i0+k]=(t0+float(R[j0+k].start),t0+float(R[j0+k].end))
            print('retimed',toks[lo:hi+1],m.ratio())
        i=max(j,i+1)
    else:i+=1
json.dump(dict(words=[dict(w=t,start=round(float(s),3),end=round(float(e),3)) for t,(s,e) in zip(toks,T)],duration=len(v)/sr),open(h/'words.json','w'),ensure_ascii=False,indent=0)
print(len(v)/sr,len(toks))
