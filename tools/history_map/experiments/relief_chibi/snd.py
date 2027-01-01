import numpy as np,wave
sr=48000;D=42;n=sr*D;x=np.zeros(n);R=np.random.default_rng(29)
T=lambda d:np.arange(int(d*sr))/sr
def put(t,y):
    i=int(t*sr);l=min(len(y),n-i)
    if l>0:x[i:i+l]+=y[:l]
hz=lambda m:440*2**((m-69)/12)
def nz(d,k):c=np.cumsum(R.standard_normal(int(d*sr)+k));return (c[k:]-c[:-k])[:int(d*sr)]/k**.5
def pl(t,m,a,d=1.2,dec=4):q=T(d);put(t,a*(np.sin(2*np.pi*hz(m)*q)+.4*np.sin(4*np.pi*hz(m)*q)*np.exp(-4*q))*np.exp(-q*dec))
def boom(t,a):q=T(3);put(t,a*(np.sin(2*np.pi*(38*q+5*(1-np.exp(-q*8))))*np.exp(-q*2)+.5*nz(3,60)*np.exp(-q*2.2)))
def wh(t,d,a,k=20):q=T(d);put(t,a*nz(d,k)*np.sin(np.pi*q/d)**2)
# playful pizzicato / tense drone / curious walk
def piz(a,b,ch,bp=.27,v=.07):
    i=0;t=a
    while t<b:
        r=ch[(i//8)%len(ch)];pl(t,r+[0,12,7,12,4,12,7,16][i%8],v,.5,9)
        if i%4==0:pl(t,r-12,v*1.3,.8,5)
        t+=bp;i+=1
piz(.3,9.5,[60,57,65,67]);piz(20.6,37.3,[57,62,55,60],.25,.06)
for t0,d,ch in[(9.5,1.6,(38,39,45)),(14,6.5,(38,45,50,53)),(37.5,4.5,(45,52,57,60))]:
    q=T(d);e=np.minimum(1,q/.5)*np.minimum(1,(d-q)/.5)
    for m in ch:put(t0,.035*e*(np.sin(2*np.pi*hz(m)*q)+.5*np.sin(2*np.pi*hz(m)*1.004*q)))
wh(9.5,1.7,.16,8);boom(11.1,.6);wh(11.1,1.4,.2,10);wh(14,1.35,.16,8);boom(15.3,.65)
for s in(6,14,20.5,26,37.5):wh(s-.25,.55,.1,14)
def pop(t):q=T(.12);put(t,.15*np.sin(2*np.pi*(380*q+2600*q*q))*np.exp(-q*30))
for t in(.4,2,2.6,3.8,7.1,12.2,17,17.8,21,23.4,23.8,26.5,29.1,31.5,31.7,34.2,36,37.6,38.4):pop(t)
def talk(a,b,f):
    t=a
    while t<b:
        d=.055+.03*R.random();q=T(d);ff=f*(1+.35*(R.random()-.4));put(t,.07*np.sign(np.sin(2*np.pi*ff*q))*np.sin(np.pi*q/d)*.5+.07*np.sin(2*np.pi*ff*2*q)*np.sin(np.pi*q/d));t+=d+.03+(.1 if R.random()<.12 else 0)
talk(7.2,8.5,170);talk(12.3,13.1,190);talk(26.5,28.3,210);talk(29.1,30.7,290);talk(31.6,33.2,215);talk(34.2,36,290)
for j,m in enumerate((69,72,76,81)):pl(38.4+j*.14,m,.08,1.6,2.5)
x*=np.clip((D-np.arange(n)/sr)/.8,0,1);f=wave.open('a.wav','wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(x/np.abs(x).max()*.9,-1,1)*32767).astype('<i2').tobytes())
