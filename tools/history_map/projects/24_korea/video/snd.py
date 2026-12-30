import numpy as np,wave,subprocess,glob,json,re,unicodedata
sr=48000;TL=json.load(open('timeline.json'));D=TL['total'];n=int(sr*D);rng=np.random.default_rng(24)
P=[p[0] for p in TL['p']]
nz=lambda s:re.sub(r'[^a-z0-9 ]','',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode())
W=[nz(w[0]) for w in TL['w']]
def at(ph,after=0):
    q=nz(ph).split()
    for i in range(len(W)):
        if TL['w'][i][1]>=after and W[i:i+len(q)]==q:return TL['w'][i][1]
    raise KeyError(ph)
def save(name,x):
    f=wave.open(name,'wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes());f.close()
def put(x,s,y):
    i=int(s*sr);l=min(len(y),n-i)
    if l>0 and i>=0:x[i:i+l]+=y[:l]
A={p:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',glob.glob(f'p{p}/*.wav')[0],'-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True,check=True).stdout,np.float32) for p in range(1,6)}
v=np.zeros(n)
for p,a,b,t in TL['segs']:
    s=A[p][int(a*sr):int(b*sr)].copy();k=int(.01*sr);s[:k]*=np.linspace(0,1,k);s[-k:]*=np.linspace(1,0,k);put(v,t,s)
save('voice.wav',v)
x=np.zeros(n);hz=lambda m:440*2**((m-69)/12)
T=lambda d:np.arange(int(d*sr))/sr
def noise(d,k):c=np.cumsum(rng.standard_normal(int(d*sr)+k));return (c[k:]-c[:-k])/k
def pluck(m,a,dec=5):q=T(1.2);return a*(np.sin(2*np.pi*hz(m)*q)+.35*np.sin(4*np.pi*hz(m)*q))*np.exp(-q*dec)*np.minimum(1,q/.004)
# mood per chapter: (start, root, bpm, notes, drum, pad)
M=[(0,57,108,[0,7,12,7,3,7,15,12],.22,[0,7,15]),(P[1],53,72,[0,3,7,10,12,10,7,3],0,[0,3,7]),(P[7],45,96,[0,0,1,0,0,0,3,1],.34,[0,1,7]),
 (P[11],50,60,[0,0,7,0,3,0,0,0],0,[0,3,10]),(P[16],60,100,[0,4,7,11,12,11,7,4],.2,[0,4,7]),(P[20],55,112,[0,7,12,16,19,16,12,7],.24,[0,7,16]),
 (P[25],62,104,[0,7,10,14,12,7,5,3],.2,[0,7,14]),(P[31],46,66,[0,0,3,0,0,0,2,0],.08,[0,3,8]),(P[33],57,76,[0,4,7,12,16,12,7,4],0,[0,4,11]),
 (P[35],60,104,[0,7,12,14,16,14,12,7],.2,[0,7,16]),(P[37],53,66,[0,3,7,0,10,0,7,0],0,[0,3,10]),(P[38],57,80,[0,4,7,12,16,19,16,12],.1,[0,4,7]),(D,0,60,[0],0,[0])]
for (a,root,bpm,notes,drum,chord),(b,*_) in zip(M,M[1:]):
    s=a;i=0;beat=60/bpm
    while s<b-.05:
        fade=min(1,(s-a)/1.0+.4,(b-s)/1.2+.3)
        put(x,s,pluck(root+notes[i%len(notes)],.075*fade))
        if drum and i%2==0:q=T(.3);put(x,s,drum*fade*np.sin(2*np.pi*55*q)*np.exp(-q*14))
        if drum:put(x,s+beat/2,noise(.05,2)*np.exp(-T(.05)*90)*drum*.2*fade)
        if i%8==0:
            q=T(min(beat*8,b-s));put(x,s,.02*np.minimum(1,np.minimum(q/.5,(q[-1]-q)/.5)).clip(0)*sum(np.sin(2*np.pi*hz(root-12+c)*q) for c in chord))
        s+=beat;i+=1
def whoosh(t,a=.22,d=.7):q=T(d);put(x,t,noise(d,24)[:len(q)]*np.sin(np.pi*q/d)**2*a*2)
def pop(t):q=T(.18);put(x,t,.2*np.sin(2*np.pi*(300*q+1600*q*q))*np.exp(-q*18))
for p in P[1:]:whoosh(p-.5)
for ph,af in [('desde Tokio',0),('Daegu',P[2]),('junio',0),('nace POSCO',0),('viaja',0),('Panamá',0),('rumbo',0),('chaebol',0),('crisis',0),('compra un',0),('armisticio',0),('paralelo',0),('Londres',P[21]),('Ecuador',0)]:pop(at(ph,af))
def boom(t,a=.3):q=T(1.6);put(x,t,a*np.sin(2*np.pi*(48-8*q)*q)*np.exp(-q*3)+noise(1.6,40)[:len(q)]*np.exp(-q*5)*a)
for ph in ['cruza','un desembarco','China entra','destrozado','el suelo tiembla']:boom(at(ph,P[7] if ph!='el suelo tiembla' else P[31]))
for t in np.arange(at('Las tapas',P[14]),at('Las tapas',P[14])+1.2,.13):q=T(.3);put(x,t,noise(.3,2)[:len(q)]*np.exp(-q*22)*.2)
for t in np.arange(P[19],TL['p'][19][1]+1,.5):q=T(.2);put(x,t,noise(.2,6)[:len(q)]*np.exp(-q*14)*.6)
for t in np.arange(at('entregan'),at('pero el gesto'),.42):q=T(.4);put(x,t,.05*(np.sin(2*np.pi*2100*q)+np.sin(2*np.pi*3150*q))*np.exp(-q*14))
q=T(3);put(x,at('Ningún gigante'),.16*sum(np.sin(2*np.pi*hz(m)*q) for m in (69,73,76))*np.exp(-q*1.4)/2)
t=T(D)[:n];x=x[:n]*np.minimum(1,np.minimum(t/.1,(D-t)/3)).clip(0);x=x/np.abs(x).max()*.75
save('music.wav',x)
