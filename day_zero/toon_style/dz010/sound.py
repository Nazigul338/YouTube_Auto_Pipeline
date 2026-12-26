import json,re,wave,numpy as np
SR=48000;src=open('timing.js').read();T=json.loads(re.search(r'const T=(.*?),DUR=',src).group(1));DUR=float(re.search(r'DUR=([\d.]+)',src).group(1))
N=int(DUR*SR)+SR;sfx=np.zeros(N);mus=np.zeros(N);voc=np.zeros(N);rng=np.random.default_rng(10)
s=lambda i,k=0:T[i]['s']+T[i]['d']*k;e=lambda i:s(i,1)
def add(b,x,t,g=1):
    i=max(0,int(t*SR));x=x[:max(0,N-i)];b[i:i+len(x)]+=x*g
tt=lambda d:np.arange(int(d*SR))/SR
def glide(a,b,d,c=1): t=tt(d);f=a+(b-a)*(t/d)**c;return np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*np.minimum(1,t/d))**.5
def pop(f=520): t=tt(.13);return np.sin(2*np.pi*np.cumsum(f*(1+1.6*t/.13))/SR)*np.exp(-t*22)
def noise(d,lo,hi):
    n=int(d*SR);x=np.fft.rfft(rng.standard_normal(n));f=np.fft.rfftfreq(n,1/SR);x[(f<lo)|(f>hi)]=0;x=np.fft.irfft(x,n);return x/np.abs(x).max()
def whoosh(d,lo=300,hi=3500): t=tt(d);return noise(d,lo,hi)*np.sin(np.pi*t/d)**2
def ding(f,d=1.2): t=tt(d);return sum(np.sin(2*np.pi*f*m*t)*a for m,a in((1,1),(2.76,.4),(5.4,.2)))*np.exp(-t*5/d*1.2)
def clank(k=1): t=tt(.7);return sum(np.sin(2*np.pi*f*k*t)*a*np.exp(-t*q) for f,a,q in((310,1,9),(742,.7,12),(1190,.5,16),(2210,.3,25)))+noise(.7,800,6000)*np.exp(-t*60)*.6
def bell(f): t=tt(2.6);return sum(np.sin(2*np.pi*f*m*t)*a*np.exp(-t*q) for m,a,q in((.5,.5,1.2),(1,1,1.6),(1.19,.5,2),(2,.6,2.6),(2.74,.4,4),(4.1,.2,6)))
def lp(x,fc): X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/SR);return np.fft.irfft(X/(1+(f/fc)**4),len(x))
def creak(d): t=tt(d);f=70+60*t/d+14*np.sin(2*np.pi*5*t);return lp(np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*(.5+.5*rng.random(len(t)))*np.sin(np.pi*t/d),1600)
def thud(): t=tt(.4);return np.sin(2*np.pi*np.cumsum(90*np.exp(-t*7)+38)/SR)*np.exp(-t*10)+noise(.4,60,700)*np.exp(-t*30)*.5
def thunder(d=3): t=tt(d);return lp(noise(d,25,260),180)*np.minimum(1,t*14)*np.exp(-t*1.3)*2
def cheer(d): t=tt(d);return sum(lp(noise(d,250+90*i,1500+160*i),2600) for i in range(4))/4*np.minimum(1,t*5)*np.minimum(1,(d-t)*2.2)
def gasp(): t=tt(.55);return noise(.55,500,4200)*np.sin(np.pi*(t/.55)**.6)**2
def drip(): t=tt(.12);return np.sin(2*np.pi*np.cumsum(700+1500*t/.12)/SR)*np.exp(-t*30)
rise=lambda t,g=.22:(add(sfx,pop(430),t,.45),add(sfx,glide(280,1000,.6),t+.02,g))
fall=lambda t,g=.2:(add(sfx,glide(900,220,.4),t,g),add(sfx,thud(),t+.36,.55))
# --- events
rise(s('p1_01',.33));add(sfx,pop(300),s('p1_01',.4)+.12,.4);add(sfx,cheer(2.3),s('p1_02',.5),.16);add(sfx,ding(1318),s('p1_02',.55)+.4,.15)
add(sfx,clank(),s('p1_03',.42)+.6,.4);add(sfx,whoosh(.35),s('p1_03',.68),.5);add(sfx,thud(),s('p1_03',.68)+.27,1.0)
t0=e('p1_03')+.45;[add(sfx,pop(300+70*i),t0+.05+i*.11,.55) for i in range(5)];add(sfx,ding(1568),t0+.55,.2)
rise(s('p2_01',.82));add(sfx,thud(),s('p2_01',.93)+.3,.5);rise(s('p2_02',.3));rise(s('p2_03',.5));fall(s('p2_05',.5));rise(s('p2_07',.6))
add(sfx,whoosh(.3),s('p2_09',.68)+.3,.4);[add(sfx,pop(360+60*i),s('p2_09',.2)+.3+.33*i,.25) for i in range(5)];add(sfx,thud(),s('p2_10',.3)+.2,.9);rise(s('p2_10',.52)+.1,.12)
add(sfx,cheer(T['p2_11']['d']*.55+1),s('p2_11',.42),.17);add(sfx,creak(.9),s('p2_12',.42),.2);add(sfx,thud(),s('p2_12',.72)+.55,.6)
[add(sfx,thud(),s('p3_01',.34)+1.1+1.43*i,.8) for i in range(2)];add(sfx,lp(noise(3.4,80,900),500)*np.sin(np.pi*tt(3.4)/3.4),s('p3_02',.2),.28);[add(sfx,drip(),s('p3_02',.2)+.3+.37*i,.18) for i in range(7)]
[add(sfx,noise(.09,1500,7000)*np.exp(-tt(.09)*40),s('p3_03',.44)+.3*i,.16) for i in range(6)];rise(s('p3_09')+.5,.16);add(sfx,thud(),s('p3_09',.3)+.3,.5)
add(sfx,clank(.8),s('p3_10',.34),.22);[add(sfx,noise(.13,1800,7500)*np.sin(np.pi*tt(.13)/.13),s('p3_10',.56)+.16*i,.17) for i in range(10)];add(sfx,clank(),s('p3_10',.8)+.55,.5);add(sfx,thud(),s('p3_11',.78),.8)
[add(sfx,clank(1+.05*i),s('p3_12',.66)+.294*(i+1),.24) for i in range(6)];[add(sfx,noise(.07,900,6000)*np.exp(-tt(.07)*50),s('p3_13')+.17*(i+1),.3) for i in range(8)]
q=s('p3_13',.26);w=s('p3_13',.78)-q;[add(sfx,pop(420+9*i),q+w*i/40,.14) for i in range(40)];add(sfx,ding(1760),q+w,.2)
[add(sfx,clank(.7),s('p4_01')+.35+.36*i,.22) for i in range(5)];fall(s('p4_01',.5)+.02);rise(s('p4_02',.29)+.5);rise(s('p4_02',.5)+.45);add(sfx,creak(.4),s('p4_05',.7),.1)
[add(sfx,thud(),s('p4_07',.6)+.39*i,.6) for i in range(4)];add(sfx,clank(),s('p4_09',.42)+.3,.4);add(sfx,noise(.8,30,130)*np.linspace(.1,1,int(.8*SR)),e('p4_10')-.05,.6)
L=s('p4_11',.3);add(sfx,glide(200,1900,.7,1.5),L,.3);add(sfx,pop(260),L,.9);add(sfx,whoosh(.6),L,.5);add(sfx,clank(1.3),s('p4_12')+.4,.4);add(sfx,clank(),s('p4_12',.28)+1.15,.35);add(sfx,creak(.7),s('p4_15',.5),.16)
for k in(.18,.95): add(sfx,glide(260,1100,.3),s('p4_18')+k,.25);add(sfx,thud(),s('p4_18')+k+.62,.6)
add(sfx,thunder(2.2),s('p5_02',.34),.35);[add(sfx,pop(330+50*i),s('p5_03',.62+i*.08),.45) for i in range(4)];add(sfx,ding(1568),s('p5_04')+.5,.16);add(sfx,creak(.9),s('p5_07',.3)+.2,.45);add(sfx,clank(.8),s('p5_08',.3)+.7,.3)
[add(sfx,drip(),s('p5_09')+.3*i+.1,.25) for i in range(8)];add(sfx,ding(1976),s('p5_10',.55)+.2,.15);add(sfx,creak(1.0),s('p5_11',.5),.22);add(sfx,noise(.2,1500,8000)*np.exp(-tt(.2)*18),s('p5_12',.6),.25);add(sfx,thud(),s('p5_13')+.6,.9)
add(sfx,thunder(),s('p5_14',.48),.4);add(sfx,glide(500,1500,1.6),s('p5_14',.5),.1)
[add(sfx,clank(1.1),s('p6_01',.3)+.52*i,.25) for i in range(5)];b=s('p6_05',.24);add(sfx,noise(1.4,30,130)*np.linspace(.1,1,int(1.4*SR)),b-1.7,.55);add(sfx,glide(220,1900,.3),b-.28,.35);add(sfx,thud(),b+.12,1.5);add(sfx,clank(1.6),b+.9,.3);add(sfx,creak(.8),s('p6_05',.52),.14)
storm0,storm1=s('p7_01')-.3,s('p7_14')+.8;d=storm1-storm0;x=lp(noise(d,60,1400),700)*(.6+.4*np.sin(2*np.pi*.13*tt(d))**2)+noise(d,2500,9000)*.13;tz=tt(d);add(sfx,x*np.minimum(1,tz)*np.minimum(1,(d-tz)*.7),storm0,.22)
add(sfx,thunder(),s('p7_01',.42),.7);add(sfx,cheer(1.8),s('p7_02',.56),.1);add(sfx,thunder(),s('p7_05',.93),.8);add(sfx,gasp(),e('p7_05')+.02,.32)
sn=s('p7_07',.42);add(sfx,clank(1.5),sn,.7);add(sfx,noise(.12,1500,9000)*np.exp(-tt(.12)*40),sn,.8);add(sfx,glide(220,1700,.7,1.6),s('p7_07',.55),.3);[add(sfx,clank(.9+.1*i),s('p7_07',.55)+.15*i+.3,.25) for i in range(4)];add(sfx,thunder(),s('p7_07',.8)+.3,.8);add(sfx,gasp(),s('p7_08'),.25)
rise(s('p7_08',.2)+.3,.16);[add(sfx,pop(380+40*i),s('p7_08',.46)+.13*i,.25) for i in range(9)]
c0=s('p7_09');[add(sfx,bell(f),c0+o,.3) for o,f in((.52,392),(.74,523),(.95,440),(1.25,330),(1.6,392))];add(sfx,clank(),c0+.52,.5);add(sfx,clank(.8),c0+.76,.5);add(sfx,whoosh(.5),c0+T['p7_09']['d']*.48+.9,.4);add(sfx,whoosh(.4),s('p7_10',.5)+.1,.4);add(sfx,whoosh(.8),s('p7_11',.62)+.05,.4)
add(sfx,ding(1046,2),s('p7_14')+.6,.14);add(sfx,thud(),e('p7_14')+.35,.2);add(sfx,cheer(2.4),e('p7_17')-.4,.1)
add(sfx,glide(1300,300,.9),s('p8_02',.42),.24);add(sfx,clank(1.3),s('p8_03')+.35,.3);add(sfx,thud(),s('p8_04')+.2,1.0);add(sfx,noise(.5,800,6000)*np.exp(-tt(.5)*8),s('p8_04')+.2,.35);add(sfx,creak(.35),s('p8_04',.74)+.5,.15);add(sfx,thud(),s('p8_04',.74)+.93,.7)
rise(s('p8_05',.42),.18);fall(s('p8_06')+.75,.14);[add(sfx,pop(320+60*i),e('p8_07')+.5+.22*i,.4) for i in range(3)]
M=json.load(open('shots.json'))
for w_ in M['whips']: add(sfx,whoosh(.26,500,5000),w_-.13,.34)
for c in M['cuts'][1:]:
    if c not in M['whips']: add(sfx,whoosh(.12,1200,6000),c-.05,.05)
# --- score: own composition, a different colour for every part
mid=lambda n:440*2**((n-69)/12)
def pluck(n,g,d=.35,q=11): t=tt(d);f=mid(n);return g*(np.sin(2*np.pi*f*t)+.45*np.sin(4*np.pi*f*t)+.18*np.sin(6*np.pi*f*t))*np.exp(-t*q)*np.minimum(1,t*400)
def box(n,g,d=1.6): t=tt(d);f=mid(n);return g*(np.sin(2*np.pi*f*t)+.3*np.sin(2*np.pi*f*3.01*t)*np.exp(-t*6)+.12*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*14))*np.exp(-t*3)*np.minimum(1,t*300)
def pad(ns,g,d):
    t=tt(d);x=sum(np.sin(2*np.pi*mid(n)*v*t+.4*i)*a for n in ns for i,(v,a) in enumerate(((1,1),(1.004,.8),(2,.25),(3,.08))));return g*x/len(ns)*np.minimum(1,t/1.1)*np.minimum(1,(d-t)/1.1)
CH=[(48,[64,67,72]),(45,[64,69,72]),(53,[65,69,72]),(55,[62,67,71])]
def play(a,z,bpm,mel,ch=CH,tr=0,hat=1):
    b=60/bpm;k=0;t=a
    while t<z:
        r,c=ch[(k//8)%len(ch)]
        if k%4==0: add(mus,pluck(r+tr,.8,.5),t)
        if k%4==2: [add(mus,pluck(n+tr,.3),t) for n in c]
        m=mel[(k//2)%len(mel)]
        if m and (k%4==0 or (k%2==0 and (k//32)%2)): add(mus,pluck(m+tr,.33),t+.004)
        if hat and k%2: add(mus,noise(.03,5000,12000)*np.exp(-tt(.03)*150)*.12,t)
        k+=1;t+=b/2
def gentle(a,z,bpm,ch,mel,g=1):
    b=60/bpm;k=0;t=a
    while t<z:
        r,c=ch[(k//8)%len(ch)]
        if k%8==0: add(mus,pad([r,*[n-12 for n in c]],.55*g,min(b*4+1.1,z-t+1.2)),t)
        add(mus,box([c[0],c[1],c[2],c[1]][k%4],.2*g),t);m=mel[k%len(mel)]
        if m: add(mus,box(m,.42*g,2.2),t+.01)
        k+=1;t+=b/2
def dark(a,z,bpm,root,g=1,drive=0):
    b=60/bpm;k=0;t=a
    while t<z:
        rr=root+[0,0,-2,1][(k//16)%4]
        if k%16==0: add(mus,pad([rr,rr+7,rr+15],.6*g,min(b*8+1,z-t+1)),t)
        if k%2==0: add(mus,pluck(rr-12 if k%8 else rr,.85*g,.5,7),t)
        if drive: add(mus,pluck(rr+12+[0,3,7,3][k%4],.33*g,.2,16),t);(k%4==2) and add(mus,thud(),t,.5*g)
        k+=1;t+=b/2
A=[76,79,None,76,74,None,72,74,77,None,76,72,74,71,None,67];B=[72,None,74,76,None,79,77,None,76,74,None,72,69,None,71,72];C2=[79,None,83,81,None,79,76,None,74,None,76,79,None,76,72,None]
W=[(45,[60,64,69]),(41,[60,65,69]),(48,[60,64,67]),(43,[59,62,67])]
play(.1,s('p1_03')-.1,140,A);dark(s('p1_03'),s('p1_03',.66),112,45,.8);play(t0,s('p3_01')-.6,132,B,tr=2)
gentle(s('p3_01'),s('p3_04')-.2,92,[(48,[60,64,67]),(53,[60,65,69]),(50,[62,65,69]),(55,[59,62,67])],[76,None,None,79,None,None,77,None,74,None,None,76,None,None,None,None]);
gentle(s('p3_04')+1.0,s('p3_10')-.2,66,W,[None,None,72,None,None,None,71,None,69,None,None,None,None,None,None,None],.75)
dark(s('p3_10'),e('p3_13')+.2,104,45,.8,1);play(s('p4_01')-.1,s('p4_10')-.1,126,C2,tr=-2);play(L,s('p4_12',.5),160,A,tr=5)
gentle(s('p4_12',.6),s('p4_17')-.1,72,W,[None,None,76,None,None,74,None,None,72,None,None,None,None,None,None,None],.8);play(s('p4_18')-.05,e('p4_18')+.6,150,A,tr=5)
dark(s('p5_01'),e('p5_10')+.1,96,43,.85);dark(s('p5_11'),e('p5_14')+.5,84,40,1);gentle(s('p6_01'),s('p6_04')-.1,60,W,[None]*6+[71,None,None,None,69]+[None]*5,.7);dark(s('p6_05'),e('p6_05')+.4,92,45,.7)
dark(s('p7_01'),s('p7_05',.3),108,45,1,1);dark(s('p7_06'),s('p7_12')-.1,126,47,1.05,1)
gentle(s('p7_12')+.2,s('p7_14')-.1,60,W,[None,None,76,None,None,None,74,None,72,None,None,None,71,None,None,None],.9)
gentle(s('p7_14')+.3,e('p7_17')+1.2,72,[(48,[60,64,67]),(55,[59,62,67]),(45,[60,64,69]),(53,[60,65,69])],[79,None,76,None,None,77,None,None,74,None,72,None,None,None,76,None],1.05)
play(s('p8_01')-.1,s('p8_05')-.05,138,B);play(s('p8_05')-.05,s('p8_06',.45),118,C2,hat=0);gentle(s('p8_06',.45),s('p8_07',.55),76,[(48,[60,64,67]),(53,[60,65,69]),(45,[60,64,69]),(55,[59,62,67])],[79,None,None,77,None,None,76,None,74,None,None,72,None,None,None,None]);play(e('p8_07')+.3,DUR-.6,132,A)
for i in T:
    f=f'voice/{i}.wav'
    try: w=wave.open(f)
    except FileNotFoundError: continue
    a=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768;n=len(a)*2;a=np.interp(np.arange(n)/2,np.arange(len(a)),a);rms=np.sqrt(np.mean(a[np.abs(a)>.02]**2));add(voc,a*(.13/rms),s(i))
voc=lp(voc,11500);env=np.zeros(N)
for i in T: env[int((s(i)-.1)*SR):int((e(i)+.15)*SR)]=1
k=int(.15*SR);cs=np.cumsum(np.concatenate([np.zeros(k),env]));env=(cs[k:]-cs[:-k])/k
m=mus*.105*(1-.5*env);mix=(voc+sfx*.55*(1-.25*env)+m)[:int(DUR*SR)];fo=int(.6*SR);mix[-fo:]*=np.linspace(1,0,fo);mix=np.tanh(mix*1.1)
sp=env[:len(voc)]>.9;print('speech/music dB',round(20*np.log10(np.sqrt(np.mean(voc[sp]**2))/np.sqrt(np.mean(m[sp]**2))),1),'peak',round(np.abs(mix).max(),2),'DUR',DUR)
w=wave.open('mix.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(mix,-1,1)*32000).astype('<i2').tobytes());w.close()
f=lambda x:'%02d:%02d:%02d,%03d'%(x//3600,x//60%60,x%60,int(x%1*1000));out=[];n=1
for l in json.load(open('script.json'))['lines']:
    parts=[]
    for sent in re.findall(r'[^.!?]+[.!?]+"?|[^.!?]+$',l['text']):
        ws=sent.split()
        if parts and len(parts[-1])+len(ws)<=10: parts[-1]+=ws
        elif len(ws)>13: h=next((i+1 for i in range(len(ws)//2-3,len(ws)//2+4) if ws[i].endswith(',')),len(ws)//2);parts+=[ws[:h],ws[h:]]
        elif ws: parts.append(ws)
    tot=sum(len(' '.join(p)) for p in parts);a=s(l['id'])
    for p in parts: b=a+T[l['id']]['d']*len(' '.join(p))/tot;out.append(f"{n}\n{f(a)} --> {f(b)}\n{' '.join(p)}\n");n+=1;a=b
open('dz10.srt','w').write('\n'.join(out))
