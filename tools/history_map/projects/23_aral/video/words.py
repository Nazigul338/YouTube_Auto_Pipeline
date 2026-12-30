import json,subprocess,glob
import numpy as np
from faster_whisper import WhisperModel
M=WhisperModel('small',compute_type='int8')
out=[];parts=[]
for i in range(1,5):
    f=glob.glob(f'p{i}/*.mp3')[0]
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout,np.float32)
    W=[(w.word.strip(),round(w.start,2),round(w.end,2)) for s in M.transcribe(a,language='es',word_timestamps=True,condition_on_previous_text=False)[0] for w in s.words]
    out.append(W);parts.append(len(a)/16000)
json.dump({'w':out,'dur':parts},open('words.json','w'),ensure_ascii=False)
# align script sentences to words
import re,difflib,unicodedata
norm=lambda s:re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode())
S=[]
for i in range(4):
    text=open(f'/home/user/youtube_auto_pipeline/tools/history_map/projects/23_aral/p{i+1}.txt').read()
    paras=[p for p in text.split('\n\n') if p.strip()]
    sents=[(pi,s) for pi,p in enumerate(paras) for s in re.split(r'(?<=[.?!])\s+',p.strip())]
    toks=[(k,norm(t)) for k,(_,s) in enumerate(sents) for t in s.split()]
    hw=[norm(w) for w,_,_ in out[i]]
    m=difflib.SequenceMatcher(None,[t for _,t in toks],hw,autojunk=False)
    hit={}
    for a0,b0,n in m.get_matching_blocks():
        for j in range(n): hit[a0+j]=b0+j
    print(f'part {i+1}: matched {len(hit)}/{len(toks)}')
    off=sum(parts[:i])
    for k,(pi,s) in enumerate(sents):
        ids=[x for x,(kk,_) in enumerate(toks) if kk==k]
        h=[hit[x] for x in ids if x in hit]
        S.append({'part':i,'para':pi,'text':s,'a':out[i][h[0]][1] if h else None,'b':out[i][h[-1]][2] if h else None})
json.dump({'s':S,'dur':parts},open('sent.json','w'),ensure_ascii=False,indent=0)
pk=None
for s in S:
    if (s['part'],s['para'])!=pk: pk=(s['part'],s['para']);print('--',pk)
    print(s['a'],s['b'],s['text'][:50])
