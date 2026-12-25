import json,re,subprocess,numpy as np,wave
SR=48000; src=open('timing.js').read(); T=json.loads(re.search(r'const T=(.*?),DUR=',src).group(1)); DUR=float(re.search(r'DUR=([\d.]+)',src).group(1))
N=int(DUR*SR); sfx=np.zeros(N); mus=np.zeros(N); voc=np.zeros(N); rng=np.random.default_rng(3)
s=lambda i,k=0:T[i]['s']+T[i]['d']*k; e=lambda i:s(i,1)
def add(b,x,t,g=1):
    i=int(t*SR); x=x[:max(0,N-i)]; b[i:i+len(x)]+=x*g
tt=lambda d:np.arange(int(d*SR))/SR
def glide(f0,f1,d,curve=1): t=tt(d); f=f0+(f1-f0)*(t/d)**curve; return np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*np.minimum(1,t/d))**.5
def pop(f=520): t=tt(.13); return np.sin(2*np.pi*np.cumsum(f*(1+1.6*t/.13))/SR)*np.exp(-t*22)
def noise(d,lo,hi):
    x=np.fft.rfft(rng.standard_normal(int(d*SR))); f=np.fft.rfftfreq(int(d*SR),1/SR); x[(f<lo)|(f>hi)]=0; x=np.fft.irfft(x,int(d*SR)); return x/np.abs(x).max()
def whoosh(d,lo=300,hi=3500): t=tt(d); return noise(d,lo,hi)*np.sin(np.pi*t/d)**2
def ding(f): t=tt(1.2); return sum(np.sin(2*np.pi*f*m*t)*a for m,a in((1,1),(2.76,.4),(5.4,.2)))*np.exp(-t*5)
def clank(): t=tt(.6); return sum(np.sin(2*np.pi*f*t)*a*np.exp(-t*k) for f,a,k in((310,1,9),(742,.7,12),(1190,.5,16),(2210,.3,25)))+noise(.6,800,6000)*np.exp(-t*60)*.6
def creak(d): t=tt(d); f=70+60*t/d+14*np.sin(2*np.pi*5*t); ph=np.cumsum(f)/SR; return np.sign(np.sin(2*np.pi*ph))*(.5+.5*rng.random(len(t)))*np.sin(np.pi*t/d)
def lp(x,fc): X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); return np.fft.irfft(X/(1+(f/fc)**4),len(x))
add(sfx,pop(),1.15,.5); add(sfx,glide(300,900,.7),1.2,.22)
add(sfx,pop(430),s('n2')+.75,.5); add(sfx,glide(260,760,.6),s('n2')+.8,.22)
add(sfx,glide(240,560,.45),s('s1',.42),.2); add(sfx,glide(320,980,.8),s('s1',.8),.22)
add(sfx,lp(creak(.8),1500),e('s1')+.75,.12)
go=e('m1')+.12; add(sfx,glide(220,1700,.55,1.6),go,.26); add(sfx,whoosh(.8),go-.05,.55); 
cheer=lambda d:sum(lp(noise(d,250+90*i,1500+160*i),2600) for i in range(4))/4*np.minimum(1,tt(d)*5)*np.minimum(1,(d-tt(d))*2.2)
add(sfx,cheer(T['n5']['d']+.4),s('n5')-.2,.17); add(sfx,ding(1318),s('n5')+.5,.16); add(sfx,ding(1976),s('n5')+.62,.1)
add(sfx,clank(),s('j1',.58)+.02,.35); add(sfx,ding(2300),s('j1',.58)+.38,.1)
u=e('n7')+.18; add(sfx,lp(creak(.8),1800),u,.28); add(sfx,noise(.75,30,130)*np.linspace(.2,1,int(.75*SR)),u,.5); add(sfx,clank(),u+.72,.45); add(sfx,pop(380),u+1.1,.6); add(sfx,glide(280,1300,1.0),u+1.12,.25); add(sfx,whoosh(.5),u+1.05,.3)
# playful pizzicato bed, own composition; drops out when the lie comes
bpm=112; b=60/bpm; mid=lambda n:440*2**((n-69)/12)
def pluck(n,g,d=.35): t=tt(d); f=mid(n); return g*(np.sin(2*np.pi*f*t)+.45*np.sin(4*np.pi*f*t)+.18*np.sin(6*np.pi*f*t))*np.exp(-t*11)*np.minimum(1,t*400)
ch=[(48,[64,67,72]),(45,[64,69,72]),(53,[65,69,72]),(55,[62,67,71])]; mel=[76,79,None,76,74,None,72,74,77,None,76,72,74,71,None,67]
stop=s('n6')-.12; k=0;t=0
while t<stop:
    r,c=ch[(k//8)%4]
    if k%4==0: add(mus,pluck(r,.8,.5),t)
    if k%4==2: [add(mus,pluck(n,.3),t) for n in c]
    m=mel[(k//2)%16]
    if k%2==0 and m and (k//32)%2==1 or (k%4==0 and m): add(mus,pluck(m,.33),t+.004)
    if k%2: add(mus,noise(.03,5000,12000)*np.exp(-tt(.03)*150)*.12,t)
    k+=1;t+=b/2
t=stop
while t<e('n7'): add(mus,pluck(36,.9,.6),t); add(mus,pluck(43,.3,.3),t+b); t+=2*b
for i in T:
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'voice/{i}.mp3','-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout,np.float32)
    rms=np.sqrt(np.mean(a[np.abs(a)>.02]**2)); add(voc,a*(.13/rms),s(i))
env=np.zeros(N)
for i in T: env[int((s(i)-.1)*SR):int((e(i)+.15)*SR)]=1
w=int(.12*SR); env=np.convolve(env,np.ones(w)/w,'same')
mix=voc+sfx*.55+mus*.105*(1-.45*env); fo=int(.25*SR); mix[-fo:]*=np.linspace(1,0,fo); mix=np.tanh(mix*1.1)
print('speech/music dB in lines',round(20*np.log10(np.sqrt(np.mean(voc[env>.9]**2))/np.sqrt(np.mean((mus*.105*.55)[env>.9]**2))),1))
w=wave.open('mix.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(mix,-1,1)*32000).astype('<i2').tobytes());w.close()
L=json.load(open('script.json'))['lines'];f=lambda x:'%02d:%02d:%02d,%03d'%(x//3600,x//60%60,x%60,round(x%1*1000)%1000)
open(S:='toon_test.srt','w').write('\n'.join(f"{n}\n{f(s(l['id']))} --> {f(e(l['id'])+.1)}\n{l['text']}\n" for n,l in enumerate(L,1)))
