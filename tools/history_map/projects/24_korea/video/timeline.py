import json,re,glob,difflib,unicodedata,subprocess,numpy as np
from faster_whisper import WhisperModel
M=WhisperModel('small',compute_type='int8')
D='/home/user/youtube_auto_pipeline/tools/history_map/projects/24_korea'
n=lambda x:re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFD',x.lower()).encode('ascii','ignore').decode())
PARTS={}
for p in range(1,6):
    f=glob.glob(f'p{p}/*.wav')[0]
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout,np.float32)
    hw=[(w.word.strip(),w.start,w.end) for s in M.transcribe(a,language='es',word_timestamps=True,condition_on_previous_text=False)[0] for w in s.words]
    paras=[q for q in open(f'{D}/p{p}.txt').read().split('\n\n') if q.strip()]
    toks=[(i,t) for i,q in enumerate(paras) for t in q.split()]
    sm=difflib.SequenceMatcher(None,[n(w) for w,_,_ in hw],[n(t) for _,t in toks],autojunk=False)
    T=[None]*len(toks);eq=0
    for tag,i1,i2,j1,j2 in sm.get_opcodes():
        if tag=='equal':
            eq+=j2-j1
            for k in range(j2-j1):T[j1+k]=(hw[i1+k][1],hw[i1+k][2])
        elif j2>j1:
            t0=hw[i1][1] if i1<len(hw) else hw[-1][2];t1=hw[i2-1][2] if i2>i1 else t0+.25*(j2-j1)
            for k in range(j2-j1):T[j1+k]=(t0+(t1-t0)*k/(j2-j1),t0+(t1-t0)*(k+1)/(j2-j1))
    print('part',p,'matched',eq,'/',len(toks))
    dur=len(a)/16000
    ws=[[(t,T[k][0],T[k][1]) for k,(i,t) in enumerate(toks) if i==q] for q in range(len(paras))]
    bounds=[0]+[(ws[q][-1][2]+ws[q+1][0][1])/2 for q in range(len(ws)-1)]+[dur]
    PARTS[p]=[(ws[q],max(bounds[q],ws[q][0][1]-.15),min(bounds[q+1],ws[q][-1][2]+.3)) for q in range(len(ws))]
order=[(1,i) for i in range(len(PARTS[1]))]+[(2,i) for i in range(len(PARTS[2]))]+[(3,i) for i in range(len(PARTS[3]))]+[(4,i) for i in range(4)]+[(5,i) for i in range(6)]+[(4,i) for i in range(4,len(PARTS[4]))]
words=[];paras=[];segs=[];t=.5
for k,(p,i) in enumerate(order):
    w,a,b=PARTS[p][i]
    segs.append([p,round(a,3),round(b,3),round(t,3)])
    for tx,s,e in w:words.append([tx,round(t+s-a,3),round(t+e-a,3),k])
    paras.append([round(t,3),round(t+b-a,3)])
    t+=b-a+1.6+(2.5 if (p,i) in [(1,0),(2,0),(2,4),(3,4),(3,8),(4,0),(4,5)] else 0)
    if k==0:t=max(t,20.2)
total=round(paras[-1][1]+5,2)
json.dump({'w':words,'p':paras,'segs':segs,'total':total},open('timeline.json','w'),ensure_ascii=False)
print('total',total,'paras',len(paras),'hook ends',paras[0][1],'next',paras[1][0])
for k,(s,e) in enumerate(paras):print(k,s,' '.join(x[0] for x in words if x[3]==k)[:60])
