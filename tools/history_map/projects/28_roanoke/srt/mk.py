import json
L=json.load(open('../cues.json'));W=json.load(open('../timeline.json'))['w'];i=0;C=[]
for l in L:
    k=len(l.split());assert [w[0] for w in W[i:i+k]]==l.split(),l;C.append([W[i][1],W[i+k-1][2]]);i+=k
assert i==len(W)
for a,b in zip(C,C[1:]):a[1]=min(a[1]+.35,b[0]-.02)
f=lambda t:'%02d:%02d:%02d,%03d'%(t//3600,t//60%60,t%60,round(t*1000)%1000)
for g in ('es','en','ar','zh','ko','tr'):
    X=L if g=='es' else open(g+'.txt').read().strip().split('\n');assert len(X)==len(C),g
    open(f'../28_roanoke_{g}.srt','w').write('\n'.join(f'{n}\n{f(a)} --> {f(b)}\n{x}\n' for n,((a,b),x) in enumerate(zip(C,X),1)))
print('ok',len(C),min(b-a for a,b in C))
