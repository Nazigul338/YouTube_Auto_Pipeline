import numpy as np,wave,json,subprocess
sr=48000;TL=json.load(open('timeline.json'));D=TL['total'];n=int(sr*D);rng=np.random.default_rng(5);P=[p[0] for p in TL['p']]
T=lambda d:np.arange(int(d*sr))/sr
def put(x,s,y):
    i=int(s*sr);l=min(len(y),n-i)
    if l>0 and i>=0:x[i:i+l]+=y[:l]
def noise(d,k):c=np.cumsum(rng.standard_normal(int(d*sr)+k));return (c[k:]-c[:-k])/k
def save(nm,x):
    f=wave.open(nm,'wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes());f.close()
a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','p1/Leda.wav','-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True,check=True).stdout,np.float32)
v=np.zeros(n)
for p,s,e,t in TL['segs']:put(v,t,a[int(s*sr):int(e*sr)])
save('voice.wav',v);x=np.zeros(n);hz=lambda m:440*2**((m-69)/12)
def note(t,m,a,d=.18,dec=14):q=T(d);put(x,t,a*(np.sin(2*np.pi*hz(m)*q)+.4*np.sin(4*np.pi*hz(m)*q))*np.exp(-q*dec))

b=60/100;SC=[0]+P[1:]
for i in range(int(D/b)):   # warm marimba arpeggio, soft bass, shaker
    t=i*b;r=[50,46,53,48][(i//4)%4]
    if i%4==0:note(t,r-12,.16,1.6,2.2);q=T(b*4);put(x,t,.018*sum(np.sin(2*np.pi*hz(r+k)*q) for k in (0,7,12,16))*np.sin(np.pi*q/(b*4)))
    for j,k in enumerate((12,19,24,16)):note(t+j*b/4,r+k,.035 if j else .055,.3,11)
    q=T(.06);put(x,t+b/2,.035*noise(.06,2)[:len(q)]*np.exp(-q*70))
def whoosh(t,a=.45):q=T(.55);put(x,t,a*noise(.55,14)[:len(q)]*np.sin(np.pi*q/.55)**2)
def pop(t):q=T(.12);put(x,t,.22*np.sin(2*np.pi*(380*q+2600*q*q))*np.exp(-q*30))
def boom(t):q=T(1.1);put(x,t,.4*(np.sin(2*np.pi*50*q)*np.exp(-q*4)+2*noise(1.1,60)[:len(q)]*np.exp(-q*5)))
for t in P[1:]+[P[2]+1.6,P[3]+2.4,P[5]+1.7]:whoosh(t-.25)
for t in (0.05,.4,.9,3.7,P[2]+3.2,P[3]+3.5,P[4]+1.4,P[5]+2.6,P[6]+.7,P[6]+2.6):pop(t)
for t in (P[4]+.4,P[4]+2.4):boom(t)
for k in range(6):note(P[5]+1.8+k*.22,[74,78,81,86,81,86][k],.12,1,3)
save('music.wav',x*np.minimum(1,(D-T(D)[:n])/.8).clip(0))
