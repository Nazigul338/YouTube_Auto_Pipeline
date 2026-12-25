"""Joins the narration parts and gives every script word its time. Script = truth for spelling, whisper = truth for time.
out/base (p1–p3) + out/p4 (four extra passages) → voice.wav, words.json, script.txt"""
import json,re,difflib,unicodedata,wave,pathlib
import numpy as np
h=pathlib.Path(__file__).parent;o=h/'out'
def rd(p):
    w=wave.open(str(p));a=np.frombuffer(w.readframes(w.getnframes()),'<i2');return a,w.getframerate()
A,sr=rd(o/'base/voice.wav');B,_=rd(o/'p4/voice.wav')
wa=json.loads((o/'base/words.json').read_text())['words'];wb=json.loads((o/'p4/words.json').read_text())['words']
def quiet(x,a,b):  # middle of the longest quiet stretch in [a,b]
    k=int(.02*sr);i0=int(a*sr);e=[np.abs(x[i:i+k].astype(float)).mean() for i in range(i0,int(b*sr)-k,k)];q=[v<max(60,min(e)*3) for v in e];best=(0,0);s=None
    for i,v in enumerate(q+[False]):
        if v and s is None:s=i
        if not v and s is not None:
            if i-s>best[0]:best=(i-s,(s+i)/2)
            s=None
    assert best[0],(a,b);return a+best[1]*.02
INS=[(81.9,82.9),(177.6,178.4),(353.8,354.9),(373.8,374.9)]
ca=[quiet(A,*r) for r in INS];cb=[0]+[quiet(B,*r) for r in((17.7,19.1),(32.6,33.4),(51.5,52.5))]+[len(B)/sr]
out=[];W=[];pos=0.;gap=np.zeros(int(.12*sr),'<i2')
def put(x,ws,a,b):
    global pos
    seg=x[int(a*sr):int(b*sr)].copy();n=min(240,len(seg)//2);r=np.linspace(0,1,n);seg[:n]=seg[:n]*r;seg[-n:]=seg[-n:]*r[::-1]
    for w in ws:
        if a<=(w['start']+w['end'])/2<b:W.append(dict(w=w['w'],start=pos+w['start']-a,end=pos+w['end']-a))
    out.extend([seg,gap]);pos+=(len(seg)+len(gap))/sr
p=0.
for i,c in enumerate(ca):put(A,wa,p,c);put(B,wb,cb[i],cb[i+1]);p=c
put(A,wa,p,len(A)/sr);out.append(np.zeros(int(1.6*sr),'<i2'))
v=np.concatenate(out);w=wave.open(str(h/'voice.wav'),'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(v.tobytes());w.close()
P=[(h/f'p{i}.txt').read_text().strip() for i in(1,2,3)];X=(h/'p4.txt').read_text().strip().split('\n');S='\n'.join(P)
for key,x in zip(('Juan Sebastián Elcano.\n','un tercio del planeta.\n','ellos nunca vieron.\n','cumplir una promesa.\n'),X):assert S.count(key)==1,key;S=S.replace(key,key+x+'\n')
(h/'script.txt').write_text(S+'\n')
NUM={'mil cuatrocientos noventa y cuatro':'1494','mil quinientos diecinueve':'1519','mil quinientos veintiuno':'1521','mil quinientos veintidós':'1522','mil quinientos veinte':'1520','doscientos cuarenta':'240','trescientos sesenta':'360','treinta y uno':'31','treinta y cinco':'35','veintiséis':'26','veinticuatro':'24','veintiuno':'21','veintiocho':'28','veintisiete':'27','El veinte de':'El 20 de','El ocho de':'El 8 de','El seis de':'El 6 de','El treinta':'El 30','quince grados':'15 grados','diecinueve':'19','dieciocho':'18','Carlos Primero':'Carlos I'}
D=S
for a,b in NUM.items():D=D.replace(a,b).replace(a.capitalize(),b)
toks=D.split();N=lambda s:re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode())
a=[N(t) for t in toks];b=[N(x['w']) for x in W];T=[None]*len(toks);bad=0
for op,i0,i1,j0,j1 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
    if op=='equal':
        for i,j in zip(range(i0,i1),range(j0,j1)):T[i]=(W[j]['start'],W[j]['end'])
    elif op in('replace','delete') and i1>i0:
        s=W[j0]['start'] if j1>j0 else W[max(0,j0-1)]['end'];e=W[j1-1]['end'] if j1>j0 else s+.05*(i1-i0);L=np.cumsum([0]+[len(x)+1 for x in a[i0:i1]]);L=L/L[-1]
        for k,i in enumerate(range(i0,i1)):T[i]=(s+(e-s)*L[k],s+(e-s)*L[k+1])
        print(op,toks[i0:i1],[x['w'] for x in W[j0:j1]])
    else:print('extra',[(x['w'],round(x['start'],1)) for x in W[j0:j1]])
json.dump(dict(words=[dict(w=t,start=round(s,3),end=round(e,3)) for t,(s,e) in zip(toks,T)],duration=len(v)/sr),open(h/'words.json','w'),ensure_ascii=False,indent=0)
print(len(v)/sr,len(toks))
