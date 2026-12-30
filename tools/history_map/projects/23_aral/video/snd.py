import numpy as np,wave,subprocess,json,glob
sr=48000;TL=json.load(open('timeline.json'));D=TL['total'];n=int(sr*D);S=TL['s'];rng=np.random.default_rng(23)
def save(name,x):
    f=wave.open(name,'wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes());f.close()
def put(x,s,y):
    i=int(s*sr);l=min(len(y),n-i)
    if l>0 and i>=0:x[i:i+l]+=y[:l]
# narration: cut at the same paragraph boundaries as the picture
v=np.concatenate([np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',glob.glob(f'p{i}/*.mp3')[0],'-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True,check=True).stdout,np.float32) for i in range(1,5)])
edges=[0]+TL['cuts']+[len(v)/sr];nar=np.zeros(n)
for j,(a,b) in enumerate(zip(edges,edges[1:])):
    seg=v[int(a*sr):int(b*sr)].copy();k=int(.008*sr);seg[:k]*=np.linspace(0,1,k);seg[-k:]*=np.linspace(1,0,k);put(nar,a+TL['lead']+TL['pause']*j,seg)
save('voice.wav',nar)
x=np.zeros(n);hz=lambda m:440*2**((m-69)/12)
def T(d):return np.arange(int(d*sr))/sr
def noise(d,k):
    y=rng.standard_normal(int(d*sr)+k);c=np.cumsum(y);return (c[k:]-c[:-k])/k
def tone(f,d,a,dec,h=(1,2,3)):
    q=T(d);return a*sum(np.sin(2*np.pi*f*i*q)*np.exp(-q*(dec+i))/i for i in h)*np.minimum(1,q/.006)
def pad(a,b,notes,amp):
    q=T(b-a);env=np.minimum(1,np.minimum(q/1.5,(b-a-q)/1.5)).clip(0)
    put(x,a,amp*env*sum(np.sin(2*np.pi*hz(m)*q*(1+.0015*np.sin(2*np.pi*.23*q)))*(.75+.25*np.sin(2*np.pi*(.11+.05*i)*q)) for i,m in enumerate(notes)))
def seq(a,b,notes,step,amp,dec,beat=0):
    s=a;i=0
    while s<b-.1:
        if notes[i%len(notes)]:put(x,s,tone(hz(notes[i%len(notes)]),2.2,amp,dec))
        if beat and i%2==0:q=T(.4);put(x,s,beat*np.sin(2*np.pi*(62 if i%4==0 else 88)*q)*np.exp(-q*13))
        s+=step;i+=1
P=lambda i:S[i]['t']-.4
# moods follow the story: mystery, lively port, machine-like cotton, loss, secret, hope, reflection
for a,b,notes,step,amp,beat,chord,pa in [
 (0,P(5),[64,0,67,71,0,66,0,0],.55,.09,.10,[40,47,52],.035),
 (P(5),P(19),[62,66,69,74,69,66],.62,.08,0,[50,57,62],.028),
 (P(19),P(28),[67,71,74,71,69,72,76,72],.4,.085,.07,[43,50,55],.022),
 (P(28),P(56),[57,57,64,57,60,57,65,64],.34,.065,.14,[45,52,57],.028),
 (P(56),P(87),[69,0,65,0,62,0,64,0,61,0,0,0],.7,.085,0,[38,45,53],.04),
 (P(87),P(112),[50,0,0,51,0,0,53,0],.6,.08,.12,[36,43,48],.05),
 (P(112),P(129),[62,66,69,71,74,71,69,66],.42,.09,.09,[50,57,62,66],.022),
 (P(129),P(136),[67,0,64,0,62,0,59,0],.7,.08,0,[40,47,55],.035),
 (P(136),D,[62,69,66,74,0,71,0,69],.72,.09,0,[50,57,62,66],.035)]:
    seq(a,b,notes,step,amp,1.2,beat);pad(a,b,chord,pa)
# ambience per picture / scene
def amb(a,b,y,amp):
    q=len(y)/sr;t=np.arange(len(y))/sr;env=np.minimum(1,np.minimum(t/.8,(q-t)/.8)).clip(0);y=y/(np.abs(y).std()*3+1e-9);put(x,a,amp*env*y)
def waves(a,b):y=noise(b-a,60);t=np.arange(len(y))/sr;amb(a,b,y*(.45+.55*np.sin(2*np.pi*.17*t)**2),.05)
def wind(a,b,amp=.05):y=noise(b-a,220);t=np.arange(len(y))/sr;amb(a,b,y*(.6+.4*np.sin(t*1.3)*np.sin(t*.37+1)),amp)
for a,b in [(0,3),(3,6)]:wind(P(a) if a else 0,P(b),.07)
for a,b in [(3,4),(19,28),(56,62),(112,118),(121,129),(142,143)]:waves(P(a),P(b) if b<len(S) else D)
for a,b in [(12,19),]:waves(P(a),P(b))
for a,b in [(64,70),(78,79),(135,138)]:wind(P(a),P(b),.07)
wind(P(87),P(98),.13)
def gull(s):
    q=T(.35);put(x,s,.035*np.sin(2*np.pi*(1500*q-900*q*q)+3*np.sin(2*np.pi*14*q))*np.sin(np.pi*q/.35))
for a in [3,19,20,22,25,56,121,124,142]:
    for k in range(3):gull(P(a)+.6+k*.55+rng.uniform(0,.3))
# shovels in the digging scenes, whooshes between chapters
for a,b in [(36,39),(48,50),(62,66),(115,118)]:
    for s in np.arange(P(a)+.4,P(b),.62):
        q=T(.22);put(x,s,noise(.22,5)[:len(q)]*np.sin(np.pi*q/.22)*.11)
for j,c in enumerate(TL['cuts']):
    q=T(.9);put(x,c+TL['lead']+TL['pause']*(j+.5)-.45,noise(.9,30)[:len(q)]*np.sin(np.pi*q/.9)**2*.35)
for i in [80,81,82,83,120]:put(x,S[i]['t'],tone(hz(50),2,.16,1.5,(1,2,4,6)))
t=T(D)[:n];x=x[:n]*np.minimum(1,np.minimum(t/.3,(D-t)/2.5)).clip(0);x=x/np.abs(x).max()*.7
save('music.wav',x)
