import urllib.request,io,math,numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageFilter
def X(lo,z):return (lo+180)/360*2**z
def Y(la,z):r=math.radians(la);return (1-math.asinh(math.tan(r))/math.pi)/2*2**z
def get(a):
    z,x,y=a
    for k in range(3):
        try:return a,np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png',timeout=20).read())).convert('RGB')).astype(float)
        except Exception as e:err=e
    raise err
def tex(nm,z,lo0,lo1,la0,la1,ex):
    x0,x1,y0,y1=int(X(lo0,z)),int(X(lo1,z))+1,int(Y(la1,z)),int(Y(la0,z))+1
    H=np.zeros(((y1-y0)*256,(x1-x0)*256))
    with ThreadPoolExecutor(12) as p:
        for (_,x,y),a in p.map(get,[(z,x,y) for x in range(x0,x1) for y in range(y0,y1)]):H[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
    gy,gx=np.gradient(H);sh=np.clip(1+(-gx-gy)*ex,.55,1.4)
    n=(np.arange(H.shape[0])/256+y0)/2**z;lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*n))))[:,None]
    st=[(-100,(112,146,92)),(150,(124,154,98)),(500,(158,164,110)),(1100,(186,166,124)),(2200,(196,172,146)),(3500,(222,214,208)),(6000,(245,245,245))]
    C=np.stack([np.interp(H,[s[0] for s in st],[s[1][c] for s in st]) for c in range(3)],-1)
    dry=np.clip((50-lat)/8,0,1)[...,None]*np.ones_like(H)[...,None]*.75;C=C*(1-dry)+np.array([212,184,148])*dry
    cold=np.clip((lat-69)/6,0,1)[...,None]*np.ones_like(H)[...,None]*.7;C=C*(1-cold)+np.array([214,218,214])*cold
    C*=sh[...,None];sea=H<-1
    lon=((np.arange(H.shape[1])/256+x0)/2**z*360-180)[None,:]
    bk=(np.hypot(gx,gy)<.3)&(H>440)&(H<470)&(lon>103.5)&(lon<110.2)&(lat>51.3)&(lat<56)
    sea=sea|bk
    S=np.stack([np.interp(np.where(bk,-50,H),[-4000,-200,0],v) for v in((4,14,44),(78,104,142),(128,150,176))],-1)
    C=np.where(sea[...,None],S,C)
    Image.fromarray(np.clip(C,0,255).astype('uint8')).save(nm,quality=92)
    print(nm,H.shape,[x0/2**z,y0/2**z,x1/2**z,y1/2**z])
tex('m6.jpg',6,18,135,40,74,.004);tex('m8.jpg',8,97,107.5,58.5,62.8,.012)
