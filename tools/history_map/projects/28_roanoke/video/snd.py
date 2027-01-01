import numpy as np,wave,json,subprocess,glob,re,unicodedata
sr=48000;TL=json.load(open('timeline.json'));D=TL['total'];n=int(sr*D);rng=np.random.default_rng(28)
S=json.load(open('shots.json'))   # [[start,kind,anchor]]
T=lambda d:np.arange(int(d*sr))/sr
hz=lambda m:440*2**((m-69)/12)
def put(x,s,y):
    i=int(s*sr);l=min(len(y),n-i)
    if l>0 and i>=0:x[i:i+l]+=y[:l]
def noise(d,k):c=np.cumsum(rng.standard_normal(int(d*sr)+k));return (c[k:]-c[:-k])/k
def save(nm,x):
    f=wave.open(nm,'wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes());f.close()
A={p:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',glob.glob(f'p{p}/*.wav')[0],'-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True,check=True).stdout,np.float32) for p in range(1,13)}
v=np.zeros(n)
for p,s,e,t in TL['segs']:
    y=A[p][int(s*sr):int(e*sr)].copy();r=min(400,len(y)//2);y[:r]*=np.linspace(0,1,r);y[-r:]*=np.linspace(1,0,r);put(v,t,y)
save('voice.wav',v);x=np.zeros(n)
# section starts by part
st={};
for p,s,e,t in TL['segs']:st.setdefault(p,t)
#part=lambda t:max(p for p in st if st[p]<=t+.01 or p==1)
# mood -> bpm, chords (roots), minor?, density, pulse
MO={1:(88,[38,38,34,33],1,2),2:(96,[43,48,50,45],0,1),3:(104,[38,41,36,33],1,2),4:(92,[40,45,43,38],1,1),5:(72,[41,48,46,43],0,0),6:(108,[43,39,41,38],1,2),7:(76,[38,34,41,36],1,0),8:(100,[40,43,38,36],1,2),9:(90,[45,41,48,43],1,1),10:(70,[43,40,48,50],0,0),11:(84,[38,45,41,43],1,1),12:(80,[48,43,45,41],0,1)}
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
K={a:s for s,k,a in S}
f=lambda a:next(K[q] for q in K if q.startswith(a))
bed(.2,f('Ahora no'),.09);bed(f('El mar está'),f('A la mañana'),.14);bed(f('Pero el tiempo'),f('White vuelve'),.2);bed(f('White zarpa'),f('Pero en Europa'),.08)
def whoosh(t,a=.3):q=T(.5);put(x,t,a*noise(.5,14)[:len(q)]*np.sin(np.pi*q/.5)**2)
def pop(t):q=T(.12);put(x,t,.17*np.sin(2*np.pi*(380*q+2600*q*q))*np.exp(-q*30))
def boom(t,a=.5):q=T(1.8);put(x,t,a*(np.sin(2*np.pi*44*q)*np.exp(-q*3)+2.5*noise(1.8,70)[:len(q)]*np.exp(-q*3)))
def bell(t,m,a=.12):q=T(2.5);put(x,t,a*(np.sin(2*np.pi*hz(m)*q)+.4*np.sin(2*np.pi*hz(m)*2.76*q)*np.exp(-q*3))*np.exp(-q*1.6))
def knock(t,a=.4):q=T(.14);put(x,t,a*(np.sin(2*np.pi*170*q)*np.exp(-q*40)+.8*noise(.14,5)[:len(q)]*np.exp(-q*60)))
def stamp(t):boom(t,.3);knock(t,.5)
for i,(s,k,a) in enumerate(S):
    if not i:continue
    if i%3==0 or k=='3':
        for j in range(5):knock(s-.16+j*.045,.16+.05*(j==4))
    else:whoosh(s-.05,.17)
for a,o in [('Solo una palabra',.1),('En un árbol',1.6),('Y en un poste',1.9),('Busca la cruz',2),('Las casas no',1.9),('En dos mil veinticinco',2.4),('Bajo un parche',2.2)]:boom(f(a)+o,.42);pop(f(a)+o)
for a,o in [('El viaje de rescate',.35),('Y White no vio',1.3),('Eso puede',1.3),('Pero nadie',1.1)]:stamp(f(a)+o)
for i in range(6):pop(f('Hoy vamos')+.3+i*.25)
for i in range(4):pop(f('Entonces')+.3+i*.4)
for i in range(6):knock(f('Si se marchan')+.6+i*.31,.3)
for i in range(6):knock(f('los restos')+.2+i*1.047,.22);bell(f('los restos')+.2+i*1.047,93,.05)
for i in range(8):knock(f('Casi todas')+.25+i*.12,.15)
for j,(m,d) in enumerate([(62,.25),(62,.25),(67,.5),(67,.25),(71,.6)]):
    q=T(d+.15);tt=f('De noche')+1.1+sum([.28,.28,.55,.28,.6][:j]);put(x,tt,.07*np.minimum(1,q/.03)*np.minimum(1,(d+.15-q)/.12)*sum(np.sin(2*np.pi*hz(m)*h*q)/h for h in (1,2,3,4,5)))
for a in ('De los quince','A los pocos días','Nunca más') :
    try:bell(f(a)+.5,50);bell(f(a)+1.8,45,.08)
    except StopIteration:pass
for a in ('El dieciocho','Nace Virginia','Con el tiempo'):
    for j,m in enumerate((67,71,74,79)):pluck(f(a)+.3+j*.13,m,.08,3,1)
save('music.wav',x*np.clip((D-np.arange(n)/sr)/3,0,1))
