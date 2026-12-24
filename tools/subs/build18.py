import sys,os
sys.path.insert(0,'/home/user/subs')
from cues import cues
from tr_data18 import U
from srtlib import ts,split_cue
def rng(r):
    a,*b=r.split('-'); a=int(a); return a,int(b[0]) if b else a
C=cues('/home/user/map-gripe/public/story.json')
n='18_gripe_espanola'; d='/home/user/subs/out/'+n; os.makedirs(d,exist_ok=True)
for lang in ['es','en','ar','zh','ko','tr']:
    items=[]
    for u in U:
        a,b2=rng(u[0]); st=C[a]['start']; en=C[b2]['end']; src=' '.join(c['text'] for c in C[a:b2+1])
        t={'es':src,'en':u[1],'ar':u[2],'zh':u[3],'ko':u[4],'tr':u[5]}[lang]; items.append([st,en,t])
    for i in range(len(items)):
        nxt=items[i+1][0] if i+1<len(items) else items[i][1]+1
        items[i][1]=min(items[i][1]+0.35,nxt-0.04)
    out=[]
    for st,en,t in items: out+=split_cue(st,en,t,lang)
    with open(f'{d}/{n}.{lang}.srt','w',encoding='utf-8') as f:
        for i,(a,b3,t) in enumerate(out,1): f.write(f"{i}\n{ts(a)} --> {ts(b3)}\n{t}\n\n")
    print(lang,len(out))
