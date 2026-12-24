"""Original synthesized sound for the test film (no samples): D dorian, 3/4, 80 bpm — bowed low strings, harp, soft drum, sea and creaking wood in the 3D shots.
Writes mix.wav (-14 LUFS): narration + ducked music + effects."""
import json,pathlib,re,subprocess,wave
import numpy as np
here=pathlib.Path(__file__).parent;S=json.loads((here/'story.json').read_text());D=S['durationSec'];sr=48000;n=int(sr*D);t=np.arange(n)/sr;rng=np.random.default_rng(1522)
hz=lambda m:440*2**((m-69)/12);beat=.75;bar=3*beat
def add(b,s,x,g=1.):
    s=int(s*sr)
    if s<0:x=x[-s:];s=0
    if s<n:e=min(n,s+len(x));b[s:e]+=g*x[:e-s]
def harp(m,L=2.2):
    q=np.arange(int(L*sr))/sr;f=hz(m);return sum(a*np.sin(2*np.pi*f*k*(1+.0004*k*k)*q)*np.exp(-q*(1.6+.9*k)) for k,a in((1,1),(2,.55),(3,.28),(4,.14),(5,.07)))*np.minimum(1,q/.004)
def bow(m,L):
    q=np.arange(int(L*sr))/sr;f=hz(m);vib=1+.0035*np.sin(2*np.pi*5.1*q)*np.minimum(1,q/.8);ph=2*np.pi*np.cumsum(f*vib)/sr
    return sum((1/k**1.35)*np.sin(k*ph+k) for k in range(1,9) if f*k<3800)*np.minimum(1,np.minimum(q/.55,(L-q)/.7)).clip(0)
def drum(f=62,L=.9):
    q=np.arange(int(L*sr))/sr;return np.sin(2*np.pi*(f*q+14*(1-np.exp(-q*28))/28))*np.exp(-q*6)
mel,st,dr,sea,fx=(np.zeros(n) for _ in range(5))
CH=[(38,[62,65,69,74]),(36,[60,64,67,72]),(41,[65,69,72,77]),(43,[62,67,71,74]),(38,[62,65,69,74]),(34,[62,65,70,74]),(36,[60,64,67,72]),(38,[62,65,69,74])]
a,b=S['scenes3d'];last=b['t1'];death=next(w['start'] for w in S['words'] if w['w']=='murió')
for i in range(int(D/bar)+1):
    s=i*bar;r,c=CH[i%8];thin=death-.8<s<death+2.6;big=a['t0']-.5<s<a['t1'] or s>b['t0']-1
    add(st,s,bow(r,bar+.7),.55);add(st,s,bow(r+7,bar+.7),.30);add(st,s,bow(c[1]-(0 if big else 12),bar+.7),.26 if big else .15)
    if not thin:
        for k,j in enumerate((0,1,2,3,2,1)):add(mel,s+k*beat/2+rng.uniform(-.008,.008),harp(c[j]),(.5 if k%2==0 else .34)*(1.25 if big else 1))
    if s>a['t0']-.6 and not thin:add(dr,s,drum(),.8 if big else .5);add(dr,s+2*beat,drum(78,.5),.32 if big else .18)
add(mel,D-3.0,harp(50,3),.7);add(mel,D-3.0,harp(74,3),.5)
f=np.fft.rfftfreq(n,1/sr);nz=lambda c,w:(lambda x:x/x.std())(np.fft.irfft(np.fft.rfft(rng.standard_normal(n))*np.exp(-(np.log(np.maximum(f,1)/c)/w)**2),n))
in3=sum(np.interp(t,[q['t0']-.4,q['t0']+.3,q['t1']-.3,q['t1']+.5],[0,1,1,0]) for q in(a,b))
sea=(nz(420,1.0)*(.55+.45*np.sin(2*np.pi*t/3.7))+.35*nz(2600,.6)*np.clip(np.sin(2*np.pi*t/3.7+.8),0,1)**2)*in3
for q in(a,b):
    for k in range(3):
        L=.7;z=np.arange(int(L*sr))/sr;fr=np.cumsum(70+40*np.sin(np.pi*z/L)+9*np.sin(2*np.pi*19*z))/sr;x=np.abs(np.sin(2*np.pi*fr))**22*np.sin(np.pi*z/L);add(fx,q['t0']+.5+k*1.25,x,.10)
def swoosh(L,up):
    q=np.linspace(0,1,int(L*sr));x=rng.standard_normal(len(q));y=np.empty(len(q));z=v=0.;c=2*np.sin(np.pi*(260+1500*(q if up else 1-q)**2)/sr)
    for i in range(len(q)):v+=c[i]*(x[i]-z-.9*v);z+=c[i]*v;y[i]=v
    return y*np.sin(np.pi*q)**1.4
for q in(a,b):add(fx,q['t0']-.75,swoosh(1.0,1),.30);add(fx,q['t1']-.15,swoosh(.95,0),.22)
rev=np.zeros(n);src=mel+.5*st+.4*dr
for d,g in((.037,.30),(.059,.26),(.089,.21),(.137,.16),(.211,.11),(.307,.07)):k=int(d*sr);rev[k:]+=g*src[:-k]
env=np.minimum(1,np.minimum(t/.4,(D-t)/1.4)).clip(0)
def save(name,x):
    x=x*env;x=x/np.abs(x).max()*.7;y=np.stack([x,np.roll(x,int(.009*sr))],1);w=wave.open(str(here/'out'/name),'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((y*32767).astype('<i2').tobytes());w.close()
(here/'out').mkdir(exist_ok=True);save('music.wav',.5*mel+.42*st+.7*dr+.45*rev);save('fx.wav',.05*sea+fx)
o=here/'out'
subprocess.run(['ffmpeg','-v','error','-y','-i',here/'voice.wav','-i',o/'music.wav','-i',o/'fx.wav','-filter_complex',f"[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad=whole_dur={D},asplit[v][k];[1:a]volume=0.55[m];[m][k]sidechaincompress=threshold=0.03:ratio=4.5:attack=25:release=420[md];[2:a]volume=0.5[f];[v][md][f]amix=inputs=3:normalize=0,atrim=0:{D}[o]",'-map','[o]',o/'mix0.wav'],check=True)
e=subprocess.run(['ffmpeg','-hide_banner','-i',o/'mix0.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True).stderr;j=json.loads(e[e.rindex('{'):e.rindex('}')+1])
subprocess.run(['ffmpeg','-v','error','-y','-i',o/'mix0.wav','-af',f"loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}",'-ar','48000',here/'mix.wav'],check=True);print('mix',j['input_i'],'→ -14')
