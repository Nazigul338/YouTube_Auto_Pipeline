import numpy as np,wave,json,glob,subprocess
K=np.array(json.load(open('warp.json')));N=lambda t:float(np.interp(t,K[:,1],K[:,0]))
sr=48000;D=48;n=sr*D;x=np.zeros(n);R=np.random.default_rng(29)
T=lambda d:np.arange(int(d*sr))/sr
def put(t,y):
    i=int(t*sr);l=min(len(y),n-i)
    if l>0:x[i:i+l]+=y[:l]
hz=lambda m:440*2**((m-69)/12)
def nz(d,k):c=np.cumsum(R.standard_normal(int(d*sr)+k));return (c[k:]-c[:-k])[:int(d*sr)]/k**.5
def pl(t,m,a,d=1.2,dec=4):q=T(d);put(t,a*(np.sin(2*np.pi*hz(m)*q)+.4*np.sin(4*np.pi*hz(m)*q)*np.exp(-4*q))*np.exp(-q*dec))
def boom(t,a):q=T(3);put(t,a*(np.sin(2*np.pi*(38*q+5*(1-np.exp(-q*8))))*np.exp(-q*2)+.5*nz(3,60)*np.exp(-q*2.2)))
def wh(t,d,a,k=20):q=T(d);put(t,a*nz(d,k)*np.sin(np.pi*q/d)**2)
# playful pizzicato / tense drone / curious walk
def piz(a,b,ch,bp=.27,v=.07):
    i=0;t=a
    while t<b:
        r=ch[(i//8)%len(ch)];pl(t,r+[0,12,7,12,4,12,7,16][i%8],v,.5,9)
        if i%4==0:pl(t,r-12,v*1.3,.8,5)
        t+=bp;i+=1
piz(.3,N(9.5),[60,57,65,67]);piz(N(20.6),N(37.3),[57,62,55,60],.25,.06)
for t0,d,ch in[(N(9.5),N(11.1)-N(9.5),(38,39,45)),(N(14),N(20.5)-N(14),(38,45,50,53)),(N(37.5),4.8,(45,52,57,60))]:
    q=T(d);e=np.minimum(1,q/.5)*np.minimum(1,(d-q)/.5)
    for m in ch:put(t0,.035*e*(np.sin(2*np.pi*hz(m)*q)+.5*np.sin(2*np.pi*hz(m)*1.004*q)))
wh(N(9.5),2.1,.16,8);boom(N(11.1),.6);wh(N(11.1),2.6,.2,10);wh(N(14),1.75,.16,8);boom(N(15.3),.65)
for s in(6,14,20.5,26,37.5):wh(N(s)-.25,.55,.1,14)
def pop(t):q=T(.12);put(t,.15*np.sin(2*np.pi*(380*q+2600*q*q))*np.exp(-q*30))
for t in(.4,2,2.6,3.8,7.1,12.2,17,17.8,21,23.4,23.8,26.5,29.1,31.5,31.7,34.2,36,37.6,38.4):pop(N(t))
def talk(a,b,f):
    t=a
    while t<b:
        d=.055+.03*R.random();q=T(d);ff=f*(1+.35*(R.random()-.4));put(t,.07*np.sign(np.sin(2*np.pi*ff*q))*np.sin(np.pi*q/d)*.5+.07*np.sin(2*np.pi*ff*2*q)*np.sin(np.pi*q/d));t+=d+.03+(.1 if R.random()<.12 else 0)
TR=dict(nar=[(0,3.3,.3),(3.4,5.1,3.7),(5.25,8.2,6.3),(8.4,10.5,11.45),(10.58,12.65,14),(12.74,14.25,18.1),(14.33,17,20),(17.1,18.8,24.2),(18.87,22,26.2),(22.15,23.68,43.5)],kul=[(0,2.7,30.2),(2.9,5.61,35.8)],gui=None,sem=None)
try:TR.update(json.load(open('vo/cuts.json')))
except FileNotFoundError:pass
V=np.zeros(n)
BAB=dict(sem=[(9.3,10.9,170),(16.5,17.3,190)],gui=[(33.3,35,290),(39.2,41.2,290)])
for k,c in TR.items():
    f=glob.glob(f'vo/{k}/*.wav')
    if not f or not c:
        for z in BAB[k]:talk(*z)
        continue
    y=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f[0],'-f','f32le','-ac','1','-ar','48000','-'],capture_output=True,check=True).stdout,np.float32)
    y=y/np.sqrt(np.mean(y[np.abs(y)>.02]**2))*.16
    for a,b,t in c:
        q=y[int(a*sr):int(b*sr)].copy();e=int(.012*sr);q[:e]*=np.linspace(0,1,e);q[-e:]*=np.linspace(1,0,e);i=int(t*sr);V[i:i+len(q)]+=q
for j,m in enumerate((69,72,76,81)):pl(N(38.4)+j*.14,m,.08,1.6,2.5)
env=np.convolve(np.abs(V)>.01,np.ones(9600)/9600,'same');x=x/np.abs(x).max()*.5*(1-.55*np.clip(env*3,0,1))+V
x*=np.clip((D-np.arange(n)/sr)/.8,0,1);f=wave.open('a.wav','wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(x/np.abs(x).max()*.9,-1,1)*32767).astype('<i2').tobytes())
