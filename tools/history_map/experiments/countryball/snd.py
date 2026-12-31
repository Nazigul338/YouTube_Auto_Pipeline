import numpy as np,wave,json,subprocess
sr=48000;TL=json.load(open('timeline.json'));D=TL['total'];n=int(sr*D);rng=np.random.default_rng(5);P=[p[0] for p in TL['p']]
T=lambda d:np.arange(int(d*sr))/sr
def put(x,s,y):
    i=int(s*sr);l=min(len(y),n-i)
    if l>0 and i>=0:x[i:i+l]+=y[:l]
def noise(d,k):c=np.cumsum(rng.standard_normal(int(d*sr)+k));return (c[k:]-c[:-k])/k
def save(nm,x):
    f=wave.open(nm,'wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes());f.close()
a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','p1/Puck.wav','-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True,check=True).stdout,np.float32)
v=np.zeros(n)
for p,s,e,t in TL['segs']:put(v,t,a[int(s*sr):int(e*sr)])
save('voice.wav',v);x=np.zeros(n);hz=lambda m:440*2**((m-69)/12)
def note(t,m,a,d=.18,dec=14):q=T(d);put(x,t,a*(np.sin(2*np.pi*hz(m)*q)+.4*np.sin(4*np.pi*hz(m)*q))*np.exp(-q*dec))
b=60/132
for i in range(int(D/b)):   # bouncy bass and plucks
    t=i*b;r=[45,45,50,52][(i//4)%4]
    note(t,r,.14,.3,9);note(t+b/2,r+[12,16,19,16][i%4],.06)
    q=T(.08);put(x,t+b/2,.05*noise(.08,2)[:len(q)]*np.exp(-q*60))
def pop(t):q=T(.12);put(x,t,.3*np.sin(2*np.pi*(380*q+2600*q*q))*np.exp(-q*30))
def slam(t):q=T(.9);put(x,t,.6*(np.sin(2*np.pi*55*q*(1-q*.3))*np.exp(-q*6)+3*noise(.9,50)[:len(q)]*np.exp(-q*9)))
def whoosh(t):q=T(.35);put(x,t,.5*noise(.35,10)[:len(q)]*np.sin(np.pi*q/.35)**2)
def clang(t):q=T(.6);put(x,t,.14*sum(np.sin(2*np.pi*f*q) for f in (1180,1735,2610,3920))*np.exp(-q*9))
def scratch(t,d):q=T(d);put(x,t,.16*noise(d,3)[:len(q)]*(.4+.6*np.abs(np.sin(2*np.pi*7*q))))
scratch(.05,1.8);pop(1.8)
for t in P[1:]:whoosh(t-.15)
slam(P[1]+.45)
for i in range(17):pop(P[2]+i*.06)
for i in range(3):pop(P[2]+1.7+i*.1)
for i in range(6):q=T(.06);put(x,P[3]+.5+i*.48,.2*noise(.06,4)[:len(q)]*np.exp(-q*50))
for k in range(3):clang(P[4]+.35+k*.55)
slam(P[5]+1.1);slam(P[5]+2.2)
for i,ok in enumerate((1,1,0)):
    t=P[6]+.5+i*.55
    if ok:note(t,88,.18,.5,6);note(t+.09,95,.15,.5,6)
    else:q=T(.45);put(x,t,.16*np.sign(np.sin(2*np.pi*120*q))*np.exp(-q*4))
save('music.wav',x*np.minimum(1,(D-T(D)[:n])/.6).clip(0))
