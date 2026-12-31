import numpy as np,wave,subprocess,glob,json,re,unicodedata
sr=48000;TL=json.load(open('timeline.json'));D=TL['total'];n=int(sr*D);rng=np.random.default_rng(25)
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
A={p:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',glob.glob(f'p{p}/*.wav')[0],'-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True,check=True).stdout,np.float32) for p in range(1,9)}
v=np.zeros(n)
for p,a,b,t in TL['segs']:
    s=A[p][int(a*sr):int(b*sr)].copy();k=int(.01*sr);s[:k]*=np.linspace(0,1,k);s[-k:]*=np.linspace(1,0,k);put(v,t,s)
save('voice.wav',v)
x=np.zeros(n);hz=lambda m:440*2**((m-69)/12)
T=lambda d:np.arange(int(d*sr))/sr
def noise(d,k):c=np.cumsum(rng.standard_normal(int(d*sr)+k));return (c[k:]-c[:-k])/k
def pluck(m,a,dec=5):q=T(1.2);return a*(np.sin(2*np.pi*hz(m)*q)+.35*np.sin(4*np.pi*hz(m)*q))*np.exp(-q*dec)*np.minimum(1,q/.004)
# medieval colour: plucked lute over a low drone, frame drum; dorian and phrygian modes
def lute(m,a):q=T(1.4);return a*(np.sin(2*np.pi*hz(m)*q)+.5*np.sin(4*np.pi*hz(m)*q)*np.exp(-q*6)+.3*np.sin(6*np.pi*hz(m)*q)*np.exp(-q*10))*np.exp(-q*3.5)*np.minimum(1,q/.003)
M=[(0,50,84,[0,0,7,0,5,3,2,0],.25),(P[1],57,66,[0,3,5,7,10,7,5,3],0),(P[4],45,92,[0,1,0,5,0,1,3,1],.3),(P[8],52,60,[0,3,2,0,7,5,3,2],0),(P[10],50,76,[0,2,3,5,7,5,3,2],.12),
 (P[12],45,54,[0,0,1,0,3,0,1,0],.1),(P[14],48,96,[0,7,5,3,5,7,8,7],.28),(P[18],55,100,[0,4,7,9,7,4,5,4],.2),(P[21],53,72,[0,3,5,7,8,7,5,3],.12),(P[25],50,70,[0,5,7,12,10,7,5,7],0),(D,0,60,[0],0)]
for (a,root,bpm,notes,drum),(b,*_) in zip(M,M[1:]):
    s=a;i=0;beat=60/bpm
    while s<b-.05:
        fade=min(1,(s-a)/1.0+.4,(b-s)/1.2+.3)
        put(x,s,lute(root+12+notes[i%len(notes)],.06*fade))
        if drum and i%4 in(0,3):q=T(.4);put(x,s,drum*fade*(np.sin(2*np.pi*72*q)+.4*noise(.4,30)[:len(q)])*np.exp(-q*11))
        if i%8==0:
            q=T(min(beat*8,b-s))
            if len(q)>10:put(x,s,.022*np.minimum(1,np.minimum(q/.7,(q[-1]-q)/.7)).clip(0)*sum((np.sin(2*np.pi*hz(root+c)*q)+.25*np.sin(4*np.pi*hz(root+c)*q))*(1+.2*np.sin(2*np.pi*.4*q)) for c in (0,7)))
        s+=beat;i+=1
# page turns
def page(t):q=T(.45);put(x,t,.3*noise(.45,3)[:len(q)]*np.sin(np.pi*q/.45)**3*(1+np.sin(2*np.pi*23*q))*.5)
def bell(t,a=.12):q=T(3.5);put(x,t,a*(np.sin(2*np.pi*330*q)+.6*np.sin(2*np.pi*822*q)*np.exp(-q*1.5)+.3*np.sin(2*np.pi*1440*q)*np.exp(-q*3))*np.exp(-q*1.1))
def waves(t,d,a=.12):q=T(d);put(x,t,a*noise(d,60)[:len(q)]*3*(.6+.4*np.sin(2*np.pi*.35*q))*np.minimum(1,np.minimum(q,d-q)).clip(0))
def creak(t):q=T(.5);put(x,t,.06*np.sin(2*np.pi*(140*q+60*q*q))*np.sign(np.sin(2*np.pi*31*q))*np.sin(np.pi*q/.5))
for ph in ['A bordo','Demasiado tarde','unas tumbas','un equipo','Entonces la enfermedad','Llevaban grano','describe una ciudad','Culpan al aire','pasa los días','se acusa','Fiebre','Grupos de penitentes','Hubo aldeas','El descontento','El verdadero','Calles estrechas']:page(at(ph)-.05)
for t,d in [(0,7),(at('siguieron navegando'),6),(at('un barco inglés'),3),(at('llegó a Marsella')-2,4)]:waves(t,d)
for ph in ['Octubre','En pocos años','llega a Florencia','La peste no se detiene','Volvió en','unas lápidas']:bell(at(ph))
for k in range(8):creak(at('Demasiado tarde')+k*.7)
# rain
a0,b0=at('lluvias sin fin')-1,at('Treinta años');q=T(b0-a0);put(x,a0,.09*noise(b0-a0,3)[:len(q)]*np.minimum(1,np.minimum(q,b0-a0-q)).clip(0))
t=T(D)[:n];x=x[:n]*np.minimum(1,np.minimum(t/.1,(D-t)/3)).clip(0);x=x/np.abs(x).max()*.72
save('music.wav',x)
