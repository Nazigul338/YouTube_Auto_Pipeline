"""Original synthesized score and effects for video 21 (no samples). The music follows the voyage: each part has its own
mode, pulse and instruments (port → departure → winter/mutiny → strait → Pacific → war → return → lost day → Enrique).
Writes mix.wav (-14 LUFS): narration + ducked music + effects."""
import json,pathlib,subprocess,wave
import numpy as np
here=pathlib.Path(__file__).parent;S=json.loads((here/'story.json').read_text());D=S['durationSec'];sr=48000;n=int(sr*D);rng=np.random.default_rng(1519)
W=S['words'];o=here/'out';o.mkdir(exist_ok=True)
def at(phrase):
    p=phrase.split()
    for i in range(len(W)-len(p)):
        if [w['w'] for w in W[i:i+len(p)]]==p:return W[i]['start']
    raise KeyError(phrase)
hz=lambda m:440*2**((m-69)/12)
def add(b,s,x,g=1.):
    s=int(s*sr)
    if s<0:x=x[-s:];s=0
    if s<n:e=min(n,s+len(x));b[s:e]+=g*x[:e-s].astype(np.float32)
def harp(m,L=2.2):
    q=np.arange(int(L*sr))/sr;f=hz(m);return sum(a*np.sin(2*np.pi*f*k*(1+.0004*k*k)*q)*np.exp(-q*(1.6+.9*k)) for k,a in((1,1),(2,.55),(3,.28),(4,.14),(5,.07)))*np.minimum(1,q/.004)
def bow(m,L):
    q=np.arange(int(L*sr))/sr;f=hz(m);vib=1+.0035*np.sin(2*np.pi*5.1*q)*np.minimum(1,q/.8);ph=2*np.pi*np.cumsum(f*vib)/sr
    return sum((1/k**1.35)*np.sin(k*ph+k) for k in range(1,9) if f*k<3800)*np.minimum(1,np.minimum(q/.55,(L-q)/.7)).clip(0)
def flute(m,L):
    q=np.arange(int(L*sr))/sr;ph=2*np.pi*np.cumsum(hz(m)*(1+.006*np.sin(2*np.pi*4.6*q)*np.minimum(1,q/.5)))/sr
    return (np.sin(ph)+.18*np.sin(2*ph)+.06*np.sin(3*ph))*np.minimum(1,np.minimum(q/.12,(L-q)/.25)).clip(0)
def bell(m,L=3.5):
    q=np.arange(int(L*sr))/sr;f=hz(m);return sum(a*np.sin(2*np.pi*f*k*q)*np.exp(-q*d) for k,a,d in((1,1,1.2),(2.76,.4,2.2),(5.4,.2,3.6)))*np.minimum(1,q/.003)
def drum(f=62,L=.9):
    q=np.arange(int(L*sr))/sr;return np.sin(2*np.pi*(f*q+14*(1-np.exp(-q*28))/28))*np.exp(-q*6)
mel,st,dr,sea,fx=(np.zeros(n,np.float32) for _ in range(5))
def part(t0,t1,bpm,meter,chords,arp,level=1.,low=.55,drums=(),tune=None,pad=12):
    beat=60/bpm;bar=meter*beat;i=0;s=t0
    while s<t1-.2:
        r,c=chords[i%len(chords)];L=min(bar,t1-s)+.6
        add(st,s,bow(r,L),low);add(st,s,bow(r+7,L),low*.55);add(st,s,bow(c[1]-pad,L),.2*level)
        for k,j in enumerate(arp):
            if j is not None and s+k*beat/2<t1:add(mel,s+k*beat/2+rng.uniform(-.008,.008),harp(c[j]),(.46 if k%2==0 else .31)*level)
        for off,f,g in drums:
            if s+off*beat<t1:add(dr,s+off*beat,drum(f),g*level)
        if tune and i%2==0:
            for k,(j,len_) in enumerate(tune[(i//2)%len(tune)]):add(mel,s+k*beat*1.5,flute(c[j]+12,beat*len_),.17*level)
        s+=bar;i+=1
dor=[(38,[62,65,69,74]),(36,[60,64,67,72]),(41,[65,69,72,77]),(43,[62,67,71,74])]
minor=[(38,[62,65,69,74]),(34,[62,65,70,74]),(31,[62,67,70,74]),(33,[61,64,69,73])]
phr=[(36,[60,64,67,72]),(34,[58,62,65,70]),(38,[62,65,69,74]),(33,[61,64,69,73])]
maj=[(38,[62,66,69,74]),(43,[62,67,71,74]),(45,[64,69,73,76]),(38,[62,66,69,74])]
dark=[(34,[58,62,65,70]),(35,[59,62,66,71]),(34,[58,61,65,70]),(33,[57,61,64,69])]
a=[0,at('Todo empieza'),at('Fernando de Magallanes'),at('El 20 de'),at('En diciembre'),at('Muy pronto,'),at('El 21 de'),at('El 28 de'),at('Pasaron tres'),at('El 6 de marzo'),at('Pero Magallanes'),at('El 8 de'),at('La Victoria cruzó'),at('En julio,'),at('Puedes comprobarlo'),at('Pero el secreto'),at('El rey le'),at('¿O quizá'),D]
part(a[0],a[1],76,3,dor,(0,1,2,3,2,1),.95)
part(a[1],a[2],96,4,maj,(0,2,1,3,0,2,1,3),.7,.4,[(0,80,.35),(2.5,96,.2)],tune=[[(0,1.4),(2,1.4),(1,1.8)],[(3,1.4),(2,2.6)]])
part(a[2],a[3],70,3,dor,(0,None,2,None,1,None),.8)
part(a[3],a[4],92,3,dor,(0,1,2,3,2,1),1.1,.55,[(0,62,.7),(2,78,.3)],tune=[[(0,1.3),(1,1.3),(3,1.6)],[(2,1.3),(1,2.4)]])
part(a[4],a[5],80,3,dor,(0,2,1,2,3,2),.75,.45)
part(a[5],a[6],66,4,minor,(0,None,None,1,None,None,2,None),.75,.62,[(0,50,.55),(1.5,50,.3)])
part(a[6],a[7],60,4,phr,(None,None,2,None,None,None,3,None),.65,.55,tune=[[(0,2.6),(1,2.6)],[(2,3.4),(0,1.6)]])
part(a[7],a[8],64,3,maj,(0,1,2,3,2,1),.8,.45,tune=[[(2,1.8),(3,2.6)],[(1,1.8),(0,2.4)]])
part(a[8],a[9],54,4,dark,(0,None,None,None,2,None,None,None),.55,.66)
part(a[9],a[10],88,4,maj,(0,1,2,3,0,1,2,3),.8,.4,[(0,90,.3)],tune=[[(1,1.2),(2,1.2),(3,1.8)],[(2,3)]])
part(a[10],a[11],84,4,minor,(0,0,None,1,0,None,2,None),.7,.6,[(0,48,.75),(1,48,.4),(2,66,.5),(3,48,.4)])
part(a[11],a[12],90,3,dor,(0,1,2,3,2,1),.85,.45,[(0,70,.45)])
part(a[12],a[13],74,4,phr,(0,2,0,2,1,3,1,3),.7,.65,[(0,44,.6),(2,44,.4)])
part(a[13],a[14],72,3,dor,(0,None,None,2,None,None),.6,.4)
part(a[14],a[15],100,4,maj,(0,None,2,None,1,None,3,None),.6,.3)
part(a[15],a[16],82,3,maj,(0,1,2,3,2,1),1.05,.55,[(0,62,.55),(2,78,.25)],tune=[[(0,1.3),(2,1.3),(3,2)],[(2,1.3),(1,2.6)]])
part(a[16],a[17],60,4,maj,(0,None,1,None,2,None,3,None),.8,.55)
part(a[17],D-3,68,3,minor,(0,1,2,None,1,None),.75,.5,tune=[[(2,1.6),(1,1.6)],[(0,3)]])
add(mel,D-3.0,harp(50,3),.7);add(mel,D-3.0,harp(74,3),.5)
# bells: the sum of days and the missing day
for t_,m in((at('¡Jueves!') if any(w['w']=='¡Jueves!' for w in W) else at('Jueves,'),81),(at('Pero a bordo'),76),(at('Un amanecer'),86),(at('Nadie lo sabe.'),74)):add(mel,t_,bell(m),.22)
f=np.fft.rfftfreq(n,1/sr).astype(np.float32)
def nz(c,w):
    x=np.fft.irfft(np.fft.rfft(rng.standard_normal(n).astype(np.float32))*np.exp(-(np.log(np.maximum(f,1)/c)/w)**2),n).astype(np.float32);return x/x.std()
t=np.arange(n,dtype=np.float32)/sr
def gate(spans,fade=.4):
    g=np.zeros(n,np.float32)
    for a_,b_,k in spans:
        i0,i1=max(0,int((a_-fade)*sr)),min(n,int((b_+fade)*sr));g[i0:i1]=np.maximum(g[i0:i1],k*np.interp(t[i0:i1],[a_-fade,a_+fade,b_-fade,b_+fade],[0,1,1,0]))
    return g
shots={s['id'][4:]:s for s in S['scenes3d']}
sp=[(s['t0'],s['t1'],{'spices':0,'winter':.5,'storm':1.6,'calm':.6}.get(k,1)) for k,s in shots.items()]
sea+=(nz(420,1.0)*(.55+.45*np.sin(2*np.pi*t/3.7))+.35*nz(2600,.6)*np.clip(np.sin(2*np.pi*t/3.7+.8),0,1)**2)*gate(sp)
w_=shots['winter'];s_=shots['storm']
sea+=nz(700,.5)*(.6+.4*np.sin(2*np.pi*t/2.3))*gate([(w_['t0'],w_['t1'],.8),(s_['t0'],s_['t1'],.7)])   # wind
sea+=nz(5200,.55)*gate([(s_['t0'],s_['t1'],.9)])   # rain
for k,q in shots.items():
    if k in('spices','calm'):continue
    for j in range(3):
        L=.7;z=np.arange(int(L*sr))/sr;fr=np.cumsum(70+40*np.sin(np.pi*z/L)+9*np.sin(2*np.pi*19*z))/sr;add(fx,q['t0']+.5+j*1.25,np.abs(np.sin(2*np.pi*fr))**22*np.sin(np.pi*z/L),.10)
q=shots['spices']
for j in range(14):add(fx,q['t0']+.3+rng.uniform(0,2.4),bell(int(rng.integers(98,108)),.25),.025)
def swoosh(L,up):
    q=np.linspace(0,1,int(L*sr));x=rng.standard_normal(len(q));y=np.empty(len(q));z=v=0.;c=2*np.sin(np.pi*(260+1500*(q if up else 1-q)**2)/sr)
    for i in range(len(q)):v+=c[i]*(x[i]-z-.9*v);z+=c[i]*v;y[i]=v
    return y*np.sin(np.pi*q)**1.4
u,d_=swoosh(1.0,1),swoosh(.95,0)
for q in shots.values():add(fx,q['t0']-.75,u,.30);add(fx,q['t1']-.15,d_,.22)
for q in S['scenes']:add(fx,q['t0']-.45,u,.10)
prev=S['log'][0]['ships']
for e in S['log']:
    if e['ships']<prev:add(fx,e['t'],drum(46,1.4),.55);add(fx,e['t']+.02,bell(62,2.5),.10);prev=e['ships']
src=mel+.5*st+.4*dr;rev=np.zeros(n,np.float32)
for dl,g in((.037,.30),(.059,.26),(.089,.21),(.137,.16),(.211,.11),(.307,.07)):k=int(dl*sr);rev[k:]+=g*src[:-k]
env=np.minimum(1,np.minimum(t/.4,(D-t)/1.6)).clip(0)
def save(name,x):
    x=x*env;x=x/np.abs(x).max()*.7;y=np.stack([x,np.roll(x,int(.009*sr))],1);w=wave.open(str(o/name),'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((y*32767).astype('<i2').tobytes());w.close()
save('music.wav',.5*mel+.42*st+.7*dr+.45*rev);save('fx.wav',.05*sea+fx)
subprocess.run(['ffmpeg','-v','error','-y','-i',here/'voice.wav','-i',o/'music.wav','-i',o/'fx.wav','-filter_complex',f"[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad=whole_dur={D},asplit[v][k];[1:a]volume=0.5[m];[m][k]sidechaincompress=threshold=0.03:ratio=4.5:attack=25:release=420[md];[2:a]volume=0.5[f];[v][md][f]amix=inputs=3:normalize=0,atrim=0:{D}[o]",'-map','[o]',o/'mix0.wav'],check=True)
e=subprocess.run(['ffmpeg','-hide_banner','-i',o/'mix0.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True).stderr;j=json.loads(e[e.rindex('{'):e.rindex('}')+1])
subprocess.run(['ffmpeg','-v','error','-y','-i',o/'mix0.wav','-af',f"loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}",'-ar','48000',here/'mix.wav'],check=True);print('mix',j['input_i'],'→ -14')
