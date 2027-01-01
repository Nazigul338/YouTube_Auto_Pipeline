import numpy as np,wave,json,subprocess,glob,re,unicodedata
sr=48000;TL=json.load(open('timeline.json'));D=TL['total'];n=int(sr*D);rng=np.random.default_rng(27)
S=json.load(open('shots.json'))   # [[start,kind,anchor]]
T=lambda d:np.arange(int(d*sr))/sr
hz=lambda m:440*2**((m-69)/12)
def put(x,s,y):
    i=int(s*sr);l=min(len(y),n-i)
    if l>0 and i>=0:x[i:i+l]+=y[:l]
def noise(d,k):c=np.cumsum(rng.standard_normal(int(d*sr)+k));return (c[k:]-c[:-k])/k
def save(nm,x):
    f=wave.open(nm,'wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes());f.close()
A={p:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',glob.glob(f'p{p}/*.wav')[0],'-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True,check=True).stdout,np.float32) for p in range(1,15)}
v=np.zeros(n)
for p,s,e,t in TL['segs']:
    y=A[p][int(s*sr):int(e*sr)].copy();r=min(400,len(y)//2);y[:r]*=np.linspace(0,1,r);y[-r:]*=np.linspace(1,0,r);put(v,t,y)
save('voice.wav',v);x=np.zeros(n)
# section starts by part
st={};
for p,s,e,t in TL['segs']:st.setdefault(p,t)
part=lambda t:max(p for p in st if st[p]<=t+.01 or p==1)
# mood -> bpm, chords (roots), minor?, density, pulse
MO={1:(96,[45,45,41,40],1,2),2:(104,[50,46,53,48],0,1),3:(108,[55,52,48,50],0,1),4:(112,[45,43,41,40],1,2),5:(76,[45,41,36,40],1,0),6:(84,[40,40,36,38],1,2),7:(120,[45,41,43,40],1,2),8:(72,[41,36,45,43],1,0),9:(112,[48,43,45,41],0,1),10:(84,[41,48,43,48],0,0),11:(108,[50,45,53,48],0,1),12:(92,[45,48,41,43],1,2),13:(80,[48,43,45,41],0,0),14:(116,[45,41,48,43],1,2)}
def pluck(t,m,a,dec=4,d=1.2):q=T(d);put(x,t,a*(np.sin(2*np.pi*hz(m)*q)+.5*np.sin(4*np.pi*hz(m)*q)*np.exp(-3*q)+.2*np.sin(6*np.pi*hz(m)*q)*np.exp(-6*q))*np.exp(-q*dec))
def pad(t,m,d,a,mi):
    q=T(d+.6);e=np.minimum(1,q/.7)*np.minimum(1,(d+.6-q)/.6)
    for k in (0,7,12,15 if mi else 16,19):
        f=hz(m+k);put(x,t,a*e*(np.sin(2*np.pi*f*1.002*q)+np.sin(2*np.pi*f*.998*q)+.3*np.sin(4*np.pi*f*q)))
def drum(t,a):q=T(.35);put(x,t,a*np.sin(2*np.pi*(52*q+6*(1-np.exp(-q*30))))*np.exp(-q*11))
def tick(t,a):q=T(.05);put(x,t,a*noise(.05,2)[:len(q)]*np.exp(-q*80))
SE=[]
for p,s,e,t in TL['segs']:
    if not SE or SE[-1][0]!=p:SE.append([p,t])
for k,(p,ts) in enumerate(SE):
    bpm,ch,mi,de=MO[p];b=60/bpm;t0=ts-.3 if k else 0;t1=SE[k+1][1]-.3 if k+1<len(SE) else D
    i=0;t=t0
    while t<t1-.05:
        r=ch[(i//8)%4]
        if i%8==0:pad(t,r,min(8*b,t1-t),.013,mi);pluck(t,r-12,.17,1.4,2.6)
        if de==2:
            drum(t,.28 if i%2==0 else .16);tick(t+b/2,.03);pluck(t,r,.05,7,.5);pluck(t+b/2,r,.04,8,.5)   # ostinato
            if i%4==3:pluck(t+b/2,r+(3 if mi else 4),.05,6)
        elif de==1:
            for j,k in enumerate((12,19,16,24)):
                if (i*4+j)%3!=1:pluck(t+j*b/4,r+k-(1 if mi and k==16 else 0),.032,8,.5)
            if i%2==0:drum(t,.15)
            tick(t+b/2,.04)
        else:
            if i%2==0:pluck(t,r+[12,19,24,15 if mi else 16][(i//2)%4],.075,2,2.4)
        i+=1;t+=b
# storm bed in night/storm shots
def bed(s,e,a):
    d=e-s;q=T(d);w=noise(d,26)[:len(q)]*(.7+.3*np.sin(2*np.pi*.23*q))+.25*noise(d,3)[:len(q)];put(x,s,a*w*np.minimum(1,q/.8)*np.minimum(1,(d-q)/.8))
bed(st[1]+3,st[2],.16);bed(st[4],st[5],.16);bed(st[5],st[6],.11);bed(st[6],st[7],.15);bed(st[7],st[8],.16)
def whoosh(t,a=.3):q=T(.5);put(x,t,a*noise(.5,14)[:len(q)]*np.sin(np.pi*q/.5)**2)
def pop(t):q=T(.12);put(x,t,.17*np.sin(2*np.pi*(380*q+2600*q*q))*np.exp(-q*30))
def boom(t,a=.5):q=T(1.8);put(x,t,a*(np.sin(2*np.pi*44*q)*np.exp(-q*3)+2.5*noise(1.8,70)[:len(q)]*np.exp(-q*3)))
def bell(t,m,a=.12):q=T(2.5);put(x,t,a*(np.sin(2*np.pi*hz(m)*q)+.4*np.sin(2*np.pi*hz(m)*2.76*q)*np.exp(-q*3))*np.exp(-q*1.6))
K={a:s for s,k,a in S}
for s,k,a in S[1:]:whoosh(s-.05,.2)
f=lambda a:next(K[q] for q in K if q.startswith(a))
for a,o in [('y los diques no van',.45),('Los vientos soplan',1.2),('el ferry',0),('Hacia las tres',1.4),('El agua entra',0),('Evergroen lo',1.3),('Casas que',0)]:boom(f(a)+o)
for a,o in [('Y hay otro',2),('La respuesta',2.6),('y muchas',1.2),('Hubo',.9),('A un lado',0),('A un lado',1.5),('A un lado',2.4),('A un lado',3.1),('A un lado',3.9),('Cuando el viento',.7),('Es como vivir',2.6),('La guerra',1),('La guerra',1.5),('La guerra',2.2),('Algunos',1.4),('Y otros',0),('Y otros',.4),('Y otros',.8),('Y otros',1.2),('Y otros',1.6),('Y otros',2),('Después los',1.6),('viven peces',1.6),('Hoy esas',.2),('Hoy esas',.8),('Hoy esas',1.4)]:pop(f(a)+o)
for a in ('Cincuenta y ocho','En total','Aun así','En Bélgica'):bell(f(a)+.3,57);bell(f(a)+1.6,53,.08)
for a in ('La reina','En mil novecientos treinta','El lunes','Y en mil novecientos noventa','Nace el'):
    for j,m in enumerate((72,76,79,84)):pluck(f(a)+.3+j*.12,m,.08,3,1)
save('music.wav',x*np.clip((D-np.arange(n)/sr)/3,0,1))
