import json,subprocess,re,difflib,sys
from concurrent.futures import ThreadPoolExecutor as P
L=json.load(open('script.json'))['lines'];n=lambda x:re.sub(r"[^a-z0-9' ]",' ',x.lower()).split()
def f(l):
    r=subprocess.run(['curl','-s','-X','POST','https://api.deepgram.com/v1/listen?model=nova-3&smart_format=false','-H','Authorization: Token proxy','-H','Content-Type: audio/wav','--data-binary','@voice/'+l['id']+'.wav'],capture_output=True,text=True).stdout
    try: t=json.loads(r)['results']['channels'][0]['alternatives'][0]['transcript']
    except Exception: t='ERR '+r[:80]
    return l['id'],difflib.SequenceMatcher(None,n(l['text']),n(t)).ratio(),l['text'],t
for i,q,a,b in P(8).map(f,L):
    x,y=n(a),n(b)
    if q<.9 or x[0]!=y[0] or x[-1]!=y[-1]: print(i,round(q,2),'\n  ',a,'\n  ',b)
print('checked',len(L))
