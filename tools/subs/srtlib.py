import textwrap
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
