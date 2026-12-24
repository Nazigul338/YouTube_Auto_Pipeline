import json,re,sys
def cues(story):
    ws=json.load(open(story))['words']; out=[]; cur=[]
    for w in ws:
        cur.append(w)
        if re.search(r'[.!?…:]["»)]?$',w['w']) or len(cur)>=14:
            out.append(cur); cur=[]
    if cur: out.append(cur)
    return [dict(start=round(c[0]['start'],2),end=round(c[-1]['end'],2),text=' '.join(x['w'] for x in c)) for c in out]
if __name__=='__main__':
    P={'12':'hispaniola','13':'plata','14':'polonia','15':'troya','16':'dorado','17':'colon'}
    A={}
    for k,v in P.items(): A[k]=cues(f'/home/user/map-{v}/public/story.json')
    json.dump(A,open('cues_src.json','w'),ensure_ascii=False,indent=1)
    for k,c in A.items():
        print('==',k,len(c))
        for i,x in enumerate(c): print(i,x['start'],x['end'],x['text'])
