"""Original synthesized score and effects for video 22 (no samples). A night on a clock: calm city theme, a ticking pulse that
tightens up to 01:23:40, silence, then low drones; Geiger clicks where radiation is the subject.
Writes mix.wav (-14 LUFS): narration + ducked music + effects."""
import json,pathlib,subprocess,wave
import numpy as np
here=pathlib.Path(__file__).parent;S=json.loads((here/'story.json').read_text());D=S['durationSec'];sr=48000;n=int(sr*D);rng=np.random.default_rng(1986)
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
maj=[(38,[62,66,69,74]),(43,[62,67,71,74]),(45,[64,69,73,76]),(38,[62,66,69,74])]
minor=[(38,[62,65,69,74]),(34,[62,65,70,74]),(31,[62,67,70,74]),(33,[61,64,69,73])]
phr=[(36,[60,64,67,72]),(34,[58,62,65,70]),(38,[62,65,69,74]),(33,[61,64,69,73])]
dark=[(34,[58,62,65,70]),(35,[59,62,66,71]),(34,[58,61,65,70]),(33,[57,61,64,69])]
T=[];i=0
for k,w in enumerate(W):
    if k==i:T.append(w['start'])
    if w['w'][-1] in '.?!…':i=k+1
part(0,T[6],72,4,dark,(0,None,None,1,None,None,2,None),.6,.62)
part(T[6],T[16],88,3,maj,(0,1,2,3,2,1),.85,.4,tune=[[(0,1.4),(2,1.4),(1,1.8)],[(3,1.4),(2,2.6)]])
part(T[16],T[25],70,4,phr,(0,None,2,None,1,None,3,None),.7,.55)
part(T[25],T[38],92,4,minor,(0,None,1,None,2,None,1,None),.65,.5,[(0,60,.35)])
part(T[38],T[50],100,4,minor,(0,0,None,1,0,None,2,None),.6,.62,[(0,52,.55),(2,52,.3)])
part(T[50],T[56]-.4,116,4,dark,(0,0,1,1,0,0,2,2),.55,.6,[(0,48,.7),(1,48,.4),(2,48,.6),(3,48,.4)])
part(T[58],T[64],126,4,dark,(0,2,1,3,0,2,1,3),.7,.75,[(0,44,.85),(1,44,.5),(2,60,.6),(3,44,.5)])
part(T[71],T[83],56,4,dark,(0,None,None,None,2,None,None,None),.55,.68)
part(T[83],T[94],78,3,maj,(0,None,2,None,1,None),.55,.35)
part(T[94],T[104],84,4,minor,(0,None,None,1,None,None,2,None),.65,.6,[(0,50,.4)])
part(T[104],T[109],90,4,minor,(0,1,2,3,2,1,0,1),.7,.55,[(0,56,.55),(2,70,.3)],tune=[[(0,1.6),(2,2.4)],[(1,1.6),(0,2.4)]])
part(T[109],T[121],62,4,phr,(None,None,2,None,None,None,3,None),.6,.5,tune=[[(0,2.6),(1,2.6)],[(2,3.4),(0,1.6)]])
part(T[121],T[131],80,3,minor,(0,1,2,3,2,1),.7,.5)
part(T[131],T[133],68,4,dark,(0,None,1,None,2,None,3,None),.75,.7,[(0,46,.5)])
part(T[133],D-3,64,3,maj,(0,None,2,None,1,None),.65,.4,tune=[[(2,2.2),(1,2.2)],[(0,3.4)]])
for k,m in enumerate((81,78,74)):add(mel,D-5+k*.9,bell(m),.16)
# the clock of that night: ticks every second, then twice a second in the last minute; nothing for 1.2 s at the button
def tick(f=2100):
    q=np.arange(int(.05*sr))/sr;return np.sin(2*np.pi*f*q)*np.exp(-q*140)+.5*rng.standard_normal(len(q))*np.exp(-q*400)
s=T[31];k=0
while s<T[63]:
    add(fx,s,tick(2100 if k%2==0 else 1600),.10 if s<T[50] else .17);s+=1.0 if s<T[50] else .5;k+=1
for n_ in (0,8,38,50,56):add(mel,T[n_],bell(50,3.5),.16)
def boom(L=4.0):
    q=np.arange(int(L*sr))/sr;x=np.fft.irfft(np.fft.rfft(rng.standard_normal(len(q)))*np.exp(-np.fft.rfftfreq(len(q),1/sr)/130),len(q));x/=np.abs(x).max()
    return (x*np.exp(-q*1.1)+.8*np.sin(2*np.pi*(34*q+10*(1-np.exp(-q*8))/8))*np.exp(-q*1.4))*np.minimum(1,q/.006)
add(fx,T[67],boom(),.75);add(fx,T[68],boom(5.0),.9)
def geiger(a,b,r0,r1):
    s=a
    while s<b:
        q=np.arange(int(.004*sr))/sr;add(fx,s,rng.standard_normal(len(q))*np.exp(-q*1400),.16*min(1,(s-a)/1.0,(b-s)/1.0+.2));s+=rng.exponential(1/(r0+(r1-r0)*(s-a)/(b-a)))
geiger(T[75],T[81],4,22);geiger(T[88],T[89],10,18);geiger(T[95],T[98],5,14);geiger(T[127],T[131],8,4)
def gate(spans,fade=.4):
    g=np.zeros(n,np.float32)
    for a_,b_,k in spans:
        i0,i1=max(0,int((a_-fade)*sr)),min(n,int((b_+fade)*sr));g[i0:i1]=np.maximum(g[i0:i1],k*np.interp(t[i0:i1],[a_-fade,a_+fade,b_-fade,b_+fade],[0,1,1,0]))
    return g
t=np.arange(n,dtype=np.float32)/sr
f=np.fft.rfftfreq(n,1/sr).astype(np.float32)
def nz(c,w):
    x=np.fft.irfft(np.fft.rfft(rng.standard_normal(n).astype(np.float32))*np.exp(-(np.log(np.maximum(f,1)/c)/w)**2),n).astype(np.float32);return x/x.std()
fire=nz(900,.9)*(.7+.3*np.sin(2*np.pi*t*3.1))*gate([(T[68]+1.5,T[75]+1,.55),(T[75],T[80],.35),(T[102],T[104],.4)])
wind=nz(600,.5)*(.6+.4*np.sin(2*np.pi*t/3.1))*gate([(T[127],T[131],.8),(T[133],D-2,.7)])
sea=.6*fire+wind
shots={s['id']:s for s in S['scenes3d']}
def swoosh(L,up):
    q=np.linspace(0,1,int(L*sr));x=rng.standard_normal(len(q));y=np.empty(len(q));z=v=0.;c=2*np.sin(np.pi*(260+1500*(q if up else 1-q)**2)/sr)
    for i in range(len(q)):v+=c[i]*(x[i]-z-.9*v);z+=c[i]*v;y[i]=v
    return y*np.sin(np.pi*q)**1.4
u,d_=swoosh(1.0,1),swoosh(.95,0)
for q in shots.values():add(fx,q['t0']-.75,u,.30);add(fx,q['t1']-.15,d_,.22)
for q in S['scenes']:add(fx,q['t0']-.45,u,.06)
src=mel+.5*st+.4*dr;rev=np.zeros(n,np.float32)
for dl,g in((.037,.30),(.059,.26),(.089,.21),(.137,.16),(.211,.11),(.307,.07)):k=int(dl*sr);rev[k:]+=g*src[:-k]
env=np.minimum(1,np.minimum(t/.4,(D-t)/1.6)).clip(0)
def save(name,x):
    x=x*env;x=x/np.abs(x).max()*.7;y=np.stack([x,np.roll(x,int(.009*sr))],1);w=wave.open(str(o/name),'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((y*32767).astype('<i2').tobytes());w.close()
save('music.wav',.5*mel+.42*st+.7*dr+.45*rev);save('fx.wav',.05*sea+fx)
subprocess.run(['ffmpeg','-v','error','-y','-i',here/'voice.wav','-i',o/'music.wav','-i',o/'fx.wav','-filter_complex',f"[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad=whole_dur={D},asplit[v][k];[1:a]volume=0.5[m];[m][k]sidechaincompress=threshold=0.03:ratio=4.5:attack=25:release=420[md];[2:a]volume=0.5[f];[v][md][f]amix=inputs=3:normalize=0,atrim=0:{D}[o]",'-map','[o]',o/'mix0.wav'],check=True)
e=subprocess.run(['ffmpeg','-hide_banner','-i',o/'mix0.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True).stderr;j=json.loads(e[e.rindex('{'):e.rindex('}')+1])
subprocess.run(['ffmpeg','-v','error','-y','-i',o/'mix0.wav','-af',f"loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}",'-ar','48000',here/'mix.wav'],check=True);print('mix',j['input_i'],'→ -14')
