import json,os,textwrap,sys
sys.path.insert(0,'/home/user/subs')
from tr_data import D
NAMES={'12':'12_haiti_rd','13':'13_rio_de_la_plata','14':'14_polonia','15':'15_caballo_de_troya','16':'16_el_dorado','17':'17_colon_1492'}
LANGS=['es','en','ar','zh','ko','tr']
src=json.load(open('/home/user/subs/cues_src.json'))
def ts(t):
    t=max(0,t); h=int(t//3600); m=int(t%3600//60); s=t%60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s-int(s))*1000)):03d}".replace(',1000',',999')
def wrap(text,lang):
    w=16 if lang=='zh' else (20 if lang=='ko' else 38)
    if lang=='zh':
        return [text[i:i+w] for i in range(0,len(text),w)]
    return textwrap.wrap(text,w) or [text]
def split_cue(a,b,text,lang):
    lines=wrap(text,lang)
    if len(lines)<=2: return [(a,b,'\n'.join(lines))]
    # split into 2 time chunks at line boundary near half
    k=(len(lines)+1)//2; t1=' '.join(lines[:k]) if lang!='zh' else ''.join(lines[:k]); t2=' '.join(lines[k:]) if lang!='zh' else ''.join(lines[k:])
    tot=len(t1)+len(t2); m=a+(b-a)*len(t1)/tot
    return split_cue(a,m,t1,lang)+split_cue(m,b,t2,lang)
def rng(r):
    a,*b=r.split('-'); a=int(a); return a,int(b[0]) if b else a
os.makedirs('/home/user/subs/out',exist_ok=True)
rep=[]
for v,units in D.items():
    cues=src[v]; base='13' if False else v
    for lang in LANGS:
        items=[]
        for u in units:
            a,b=rng(u[0]); st=cues[a]['start']; en=cues[b]['end']
            srcText=' '.join(c['text'] for c in cues[a:b+1])
            if v=='13':
                t={'es':u[1],'ar':u[2],'zh':u[3],'ko':u[4],'tr':u[5],'en':srcText}[lang]
            else:
                t={'es':srcText,'en':u[1],'ar':u[2],'zh':u[3],'ko':u[4],'tr':u[5]}[lang]
            items.append([st,en,t])
        for i in range(len(items)):   # small hold, never overlap next
            nxt=items[i+1][0] if i+1<len(items) else items[i][1]+1
            items[i][1]=min(items[i][1]+0.35,nxt-0.04)
        out=[]
        for st,en,t in items: out+=split_cue(st,en,t,lang)
        d=f'/home/user/subs/out/{NAMES[v]}'; os.makedirs(d,exist_ok=True)
        with open(f'{d}/{NAMES[v]}.{lang}.srt','w',encoding='utf-8') as f:
            for i,(a,b,t) in enumerate(out,1): f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n\n")
        rep.append((v,lang,len(out)))
print(rep[:3],len(rep))
