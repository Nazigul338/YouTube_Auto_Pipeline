import numpy as np,wave,subprocess,glob,json,re,unicodedata
sr=48000;TL=json.load(open('timeline.json'));D=TL['total'];n=int(sr*D);rng=np.random.default_rng(26)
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
A={p:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',glob.glob(f'p{p}/*.wav')[0],'-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True,check=True).stdout,np.float32) for p in range(1,10)}
v=np.zeros(n)
for p,a,b,t in TL['segs']:
    s=A[p][int(a*sr):int(b*sr)].copy();k=int(.01*sr);s[:k]*=np.linspace(0,1,k);s[-k:]*=np.linspace(1,0,k);put(v,t,s)
save('voice.wav',v)
x=np.zeros(n);hz=lambda m:440*2**((m-69)/12)
T=lambda d:np.arange(int(d*sr))/sr
def noise(d,k):c=np.cumsum(rng.standard_normal(int(d*sr)+k));return (c[k:]-c[:-k])/k
def pluck(m,a,dec=5):q=T(1.2);return a*(np.sin(2*np.pi*hz(m)*q)+.35*np.sin(4*np.pi*hz(m)*q))*np.exp(-q*dec)*np.minimum(1,q/.004)
# mediterranean colour: davul, reed-like lead with vibrato over a low drone
def reed(m,d,a):
    q=T(d);ph=2*np.pi*hz(m)*q+ .9*np.sin(2*np.pi*5.4*q)*np.minimum(1,q*2)
    return a*(np.sin(ph)+.4*np.sin(2*ph)+.22*np.sin(3*ph))*np.minimum(1,np.minimum(q/.05,(q[-1]-q)/.12)).clip(0)
def davul(t,a,hi=False):q=T(.35);put(x,t,a*(np.sin(2*np.pi*(150 if hi else 66)*q*(1-q*.6))+.5*noise(.35,8 if hi else 40)[:len(q)]*(3 if hi else 1))*np.exp(-q*(20 if hi else 11)))
M=[(0,50,76,[0,1,4,5,7,5,4,1],.22),(P[1],55,60,[0,4,7,5,4,0,2,4],.05),(P[3],48,84,[0,0,3,5,7,5,3,0],.14),(P[6],45,100,[0,1,4,1,0,8,7,4],.3),(P[8],50,66,[0,3,5,7,8,7,5,3],.08),
 (P[9],45,108,[0,1,0,4,5,4,1,0],.34),(P[12],47,96,[0,5,7,8,7,5,4,1],.3),(P[17],43,52,[0,0,3,2,0,0,1,0],0),(P[19],52,92,[0,4,7,12,11,7,9,7],.24),(P[21],50,58,[0,3,7,5,3,2,0,2],0),(P[23],52,70,[0,4,5,7,9,7,5,4],.12),(D,0,60,[0],0)]
for (a,root,bpm,notes,drum),(b,*_) in zip(M,M[1:]):
    s=a;i=0;beat=60/bpm
    while s<b-.05:
        fade=min(1,(s-a)/1.0+.4,(b-s)/1.2+.3)
        if i%16<12:put(x,s,reed(root+12+notes[i%8],beat*(1.9 if i%4==3 else .95),.028*fade))
        if drum:
            if i%4==0:davul(s,drum*fade)
            if i%4==2:davul(s+beat*.5,drum*.6*fade)
            if i%2==1:davul(s,drum*.25*fade,True)
        if i%8==0:
            q=T(min(beat*8,b-s))
            if len(q)>10:put(x,s,.03*np.minimum(1,np.minimum(q/.7,(q[-1]-q)/.7)).clip(0)*sum(np.sin(2*np.pi*hz(root+c)*q)+.3*np.sin(4*np.pi*hz(root+c)*q) for c in (-12,-5,0)))
        s+=beat;i+=1
def cannon(t,a=.34):q=T(1.6);put(x,t,a*(np.sin(2*np.pi*48*q*(1-q*.25))*np.exp(-q*3.5)+4*noise(1.6,60)[:len(q)]*np.exp(-q*5))*np.minimum(1,q/.004))
def bell(t,a=.12,f=420):q=T(3.0);put(x,t,a*(np.sin(2*np.pi*f*q)+.6*np.sin(2*np.pi*f*2.4*q)*np.exp(-q*1.5)+.3*np.sin(2*np.pi*f*4.2*q)*np.exp(-q*3))*np.exp(-q*1.2))
def waves(t,d,a=.12):q=T(d);put(x,t,a*noise(d,60)[:len(q)]*3*(.6+.4*np.sin(2*np.pi*.35*q))*np.minimum(1,np.minimum(q,d-q)).clip(0))
def whoosh(t):q=T(.7);put(x,t,.55*noise(.7,14)[:len(q)]*np.sin(np.pi*q/.7)**2)
for ph in ['a cambio','había pasado','almacena grano','las velas','Los otomanos tienen','El objetivo','Los cañones','llevan soldados','Se cuenta','Los defensores, hombres','Los malteses escuchan','La comida escasea','Algunos aconsejan','El ocho de','En mil quinientos sesenta y seis']:whoosh(at(ph)-.1)
for t,d in [(0,8),(at('las velas')-1,8),(at('llevan soldados'),6),(at('levantan el asedio'),7),(P[24],D-P[24])]:waves(t,d)
for k in range(int((P[12]-P[9])/3.4)):cannon(P[9]+1+k*3.4,.2)
for t in [at('explosión de'),at('cae',P[11]),at('cañones rompen'),at('volar las'),at('cavan sus propios')+2,at('la caballería de Mdina')+2.6]:cannon(t)
for k in range(5):bell(at('El ocho de')+k*.8,.1,420 if k%2 else 315)
bell(at('halcón'),.07,880);bell(at('La Valeta'),.1,315)
t=T(D)[:n];x=x[:n]*np.minimum(1,np.minimum(t/.1,(D-t)/3)).clip(0);x=x/np.abs(x).max()*.72
save('music.wav',x)
