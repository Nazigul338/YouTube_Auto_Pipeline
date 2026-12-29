import numpy as np,wave,subprocess
sr=48000;D=14.2;n=int(sr*D);x=np.zeros(n);rng=np.random.default_rng(5);t=np.arange(n)/sr
def add(s,y):
    i=int(s*sr);l=min(len(y),n-i)
    if l>0:x[i:i+l]+=y[:l]
def pluck(f,a=.2):
    q=np.arange(int(1.6*sr))/sr;return a*sum(np.sin(2*np.pi*f*k*q)*np.exp(-q*(2+k))/k for k in (1,2,3,4))*np.minimum(1,q/.004)
S=[62,63,66,67,69,67,66,63,62,66,69,70,69,67,66,62]
for i in range(28): add(.1+i*.5,pluck(440*2**((S[i%16]-69)/12)))
q=np.arange(int(.3*sr))/sr
for i in range(28): add(.1+i*.5,(.24 if i%2==0 else .12)*np.sin(2*np.pi*85*q)*np.exp(-q*18))
w=np.convolve(rng.standard_normal(n),np.ones(120)/120,'same');x+=w*.2
# market murmur, rising as the camera lands
m=np.fft.irfft(np.fft.rfft(rng.standard_normal(n))*np.exp(-(np.log(np.maximum(np.fft.rfftfreq(n,1/sr),1)/500)/.6)**2),n);m/=m.std()
x+=.045*m*(.6+.4*np.sin(2*np.pi*3.3*t)*np.sin(2*np.pi*.7*t))*np.clip((t-2)/2.5,0,1)
x*=np.minimum(1,np.minimum(t/.3,(D-t)/.7)).clip(0);x=x/np.abs(x).max()*.6
f=wave.open('music2.wav','wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((x*32767).astype('<i2').tobytes());f.close()
