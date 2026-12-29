import numpy as np,wave
sr=48000;n=sr*10;x=np.zeros(n);rng=np.random.default_rng(3);t=np.arange(n)/sr
def add(s,y):
    i=int(s*sr);l=min(len(y),n-i)
    if l>0:x[i:i+l]+=y[:l]
def pluck(f,a=.22):
    q=np.arange(int(1.6*sr))/sr;return a*sum(np.sin(2*np.pi*f*k*q)*np.exp(-q*(2+k))/k for k in (1,2,3,4))*np.minimum(1,q/.004)
for i,m in enumerate([62,63,66,67,69,67,66,63,62,66,69,70,69,67,66,62]): add(.2+i*.56,pluck(440*2**((m-69)/12)))
def drum(a):
    q=np.arange(int(.3*sr))/sr;return a*np.sin(2*np.pi*85*q)*np.exp(-q*18)
for i in range(16): add(.2+i*.56,drum(.25 if i%2==0 else .13))
for s in np.arange(.1,5.6,.51): add(s,.12*rng.standard_normal(2400)*np.exp(-np.arange(2400)/400)*np.sin(np.pi*np.arange(2400)/2400))  # steps
for s in (1.3,3.8): 
    q=np.arange(int(.9*sr))/sr;add(s,.07*np.sin(2*np.pi*np.cumsum(820+8*np.sin(2*np.pi*13*q))/sr)*np.exp(-q*5))  # camel bell
w=np.convolve(rng.standard_normal(n),np.ones(160)/160,'same');x+=w*(.25+.15*np.sin(2*np.pi*t/4.3))
x*=np.minimum(1,np.minimum(t/.3,(10-t)/1.0)).clip(0);x=x/np.abs(x).max()*.7
f=wave.open('snd.wav','wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((x*32767).astype('<i2').tobytes());f.close()
