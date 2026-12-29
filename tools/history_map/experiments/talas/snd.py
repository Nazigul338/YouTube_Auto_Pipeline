import numpy as np,wave,subprocess
sr=48000;D=60;n=sr*D;rng=np.random.default_rng(9)
tv=lambda a:a+.5+sum(d for x,d in [(5.05,1.6),(20.75,2.2),(30.85,1.6),(43.5,1.0)] if a>x)
CUT=[tv(5.1),tv(20.75)-2.2,tv(23.5),tv(30.85)-1.2,tv(37.9),tv(43.5)-.6]
def save(name,x):
    f=wave.open(name,'wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes());f.close()
def put(x,s,y):
    i=int(s*sr);l=min(len(y),n-i)
    if l>0 and i>=0:x[i:i+l]+=y[:l]
# narration with pauses for the action
v=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','tts/Rasalgethi.mp3','-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True,check=True).stdout,np.float32)
nar=np.zeros(n);edges=[0,5.05,20.75,30.85,43.5,len(v)/sr]
for a,b in zip(edges,edges[1:]):
    seg=v[int(a*sr):int(b*sr)].copy();k=int(.01*sr);seg[:k]*=np.linspace(0,1,k);seg[-k:]*=np.linspace(1,0,k);put(nar,tv(a+.001)-.001,seg)
save('voice.wav',nar)
x=np.zeros(n);t=np.arange(n)/sr
def T(d):return np.arange(int(d*sr))/sr
def noise(d,k):return np.convolve(rng.standard_normal(int(d*sr)),np.ones(k)/k,'same')
def pluck(f,a):
    q=T(1.6);return a*sum(np.sin(2*np.pi*f*h*q)*np.exp(-q*(2+h))/h for h in (1,2,3,4))*np.minimum(1,q/.004)
hz=lambda m:440*2**((m-69)/12)
def drum(a,f=75,dec=14):
    q=T(.45);return a*(np.sin(2*np.pi*f*q*(1-.25*q))*np.exp(-q*dec)+.25*noise(.45,30)*np.exp(-q*40))
def sec(a,b,notes,step,pa,da,drone):
    s=a;i=0
    while s<b-.05:
        put(x,s,pluck(hz(notes[i%len(notes)]),pa))
        if da:put(x,s,drum(da if i%4==0 else da*.55,70 if i%4==0 else 100))
        s+=step;i+=1
    q=T(b-a);env=np.minimum(1,np.minimum(q/.6,(b-a-q)/.6)).clip(0)
    put(x,a,drone*env*(np.sin(2*np.pi*hz(38)*q)+.6*np.sin(2*np.pi*hz(45)*q)*(.7+.3*np.sin(2*np.pi*.4*q))))
sec(0,CUT[0],[62,69,70,69],.55,.10,.16,.07)
sec(CUT[0],CUT[1],[62,65,67,69,72,69,67,65],.5,.11,.12,.04)
sec(CUT[1],CUT[3],[50,50,57,50,53,50,58,57],.32,.09,.34,.06)
sec(CUT[3],CUT[4],[62,66,67,69,71,69,67,66],.45,.14,.06,.03)
sec(CUT[4],CUT[5],[62,66,69,74,73,69,66,69],.38,.13,.14,.04)
sec(CUT[5],60,[62,69,67,66,62,57],.6,.13,.10,.06)
# wind, whooshes on every cut, war horn, clashes, hooves, water
x+=noise(D,150)*.12*(.6+.4*np.sin(t*.9))
for c in CUT:
    q=T(.6);put(x,c-.3,noise(.6,12)*np.sin(np.pi*q/.6)**2*.28)
for s in (CUT[1]+.1,CUT[2]+.2):
    q=T(1.4);put(x,s,.11*np.sin(np.pi*np.minimum(q/1.4,1))*sum(np.sin(2*np.pi*hz(50)*h*q*(1+.004*np.sin(2*np.pi*5*q)))/h for h in (1,2,3,4,5)))
for s in np.sort(rng.uniform(CUT[1]+1.4,CUT[3]-.4,85)):
    q=T(.18);f=rng.uniform(1800,3600);put(x,s,rng.uniform(.015,.06)*(np.sin(2*np.pi*f*q)+np.sin(2*np.pi*f*1.51*q))*np.exp(-q*30))
m=noise(D,40);m/=m.std();env=np.clip((t-CUT[1])/1.5,0,1)*np.clip((CUT[3]-t)/1,0,1);x+=.045*m*env*(.7+.3*np.sin(t*7)*np.sin(t*2.3))
s=tv(26.8)
while s<tv(30):
    for j,d in enumerate((0,.09,.19)):put(x,s+d,drum(.16,140+j*15,38))
    s+=.36
for s in np.arange(CUT[3]+.5,CUT[4]-.3,.7):
    q=T(.3);put(x,s+rng.uniform(0,.3),noise(.3,6)*np.sin(np.pi*q/.3)*.05)
x*=np.minimum(1,np.minimum(t/.3,(D-t)/1.5)).clip(0);x=x/np.abs(x).max()*.7
save('music.wav',x)
