"""Sentence-based subtitles for long videos: python3 build19.py <story.json> <script.txt> <tr_module> <out_name>"""
import sys, os, re, json, importlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from srtlib import ts, split_cue
story,script,mod,name=sys.argv[1:5]; U=importlib.import_module(mod).U
txt=' '.join(open(script,encoding='utf-8').read().split())
sents=re.findall(r'.+?[.?!…](?=\s|$)',txt); sents=[s.strip() for s in sents]
assert sum(u[0] for u in U)==len(sents),(sum(u[0] for u in U),len(sents))
if story=='-': sys.exit(print('sentences ok',len(sents)))
W=json.load(open(story))['words']; n=sum(len(s.split()) for s in sents); assert n==len(W),(n,len(W))
items=[]; i=k=0
for u in U:
    es=' '.join(sents[k:k+u[0]]); k+=u[0]; c=len(es.split()); items.append((W[i]['start'],W[i+c-1]['end'],(es,)+u[1:])); i+=c
d='/home/user/subs/out/'+name; os.makedirs(d,exist_ok=True)
for li,lang in enumerate(['es','en','ar','zh','ko','tr']):
    out=[]
    for j,(a,b,t) in enumerate(items):
        nx=items[j+1][0] if j+1<len(items) else b+1; out+=split_cue(a,min(b+.35,nx-.04),t[li],lang)
    assert all(x[0]<x[1] for x in out) and all(out[q][1]<=out[q+1][0]+1e-6 for q in range(len(out)-1)) and all(x[2].count('\n')<2 for x in out),lang
    with open(f'{d}/{name}.{lang}.srt','w',encoding='utf-8') as f:
        for q,(a,b,t) in enumerate(out,1): f.write(f"{q}\n{ts(a)} --> {ts(b)}\n{t}\n\n")
    print(lang,len(out),'cues OK')
