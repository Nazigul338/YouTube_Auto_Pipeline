"""Painted land texture (olive / sand / snow) + tree points, derived from the public-domain satellite mosaic already in public/sat.
The coast itself stays vector (clipped in PaintLayer.tsx), so this texture deliberately bleeds land colour over the sea."""
import json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
S=4096
im=np.asarray(Image.open('public/sat/earth_merc.jpg').convert('RGB')).astype(np.float32)/255
mask=Image.new('L',(S,S),0); d=ImageDraw.Draw(mask)
def pj(p):
    lat=np.clip(p[1],-85.05,85.05); return ((p[0]+180)/360*S,(1-np.arcsinh(np.tan(np.radians(lat)))/np.pi)/2*S)
for f in json.load(open('public/basemap/land.geojson'))['features']:
    g=f['geometry']; polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
    for po in polys:
        for k,r in enumerate(po):
            if min(p[1] for p in r)<-62: continue   # Antarctica: never on screen
            q=[]; off=0; prev=r[0][0]
            for p in r:                             # unwrap rings that cross the antimeridian
                if p[0]-prev>180: off-=360
                elif p[0]-prev<-180: off+=360
                prev=p[0]; q.append(pj((p[0]+off,p[1])))
            for sh in ((0,) if all(0<=x<=S for x,_ in q) else (-S,0,S)):
                d.polygon([(x+sh,y) for x,y in q],fill=0 if k else 255)
land=np.asarray(mask)>127
def mblur(a,s):   # blur that ignores sea pixels
    w=nd.gaussian_filter(land.astype(np.float32),s)+1e-4; return nd.gaussian_filter(a*land,s)/w
idx=nd.distance_transform_edt(~land,return_distances=False,return_indices=True)
ext=im[idx[0],idx[1]]
R,G,B=[mblur(im[...,i],5) for i in range(3)]
R,G,B=[x[idx[0],idx[1]] for x in (R,G,B)]
lum=(R+G+B)/3; sat=(np.maximum(np.maximum(R,G),B)-np.minimum(np.minimum(R,G),B))/(np.maximum(np.maximum(R,G),B)+1e-3)
sm=lambda x,a,b: np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
snow=sm(lum,.55,.75)*sm(.35-sat,0,.15); 
lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*(np.arange(S)+.5)/S))))[:,None].astype(np.float32)
rng0=np.random.default_rng(9); wob=nd.gaussian_filter(rng0.standard_normal((S,S)).astype(np.float32),25); wob=wob/wob.std()
snow=np.maximum(snow,sm(lat+wob*.8,65.5,68.5))  # arctic: the source mosaic is unusable up there, paint snow
desert=sm(lum,.30,.55)*(1-snow); wood=1-sm(lum,.14,.30)
rng=np.random.default_rng(5)
def noise(s): n=nd.gaussian_filter(rng.standard_normal((S,S)).astype(np.float32),s,mode='wrap'); return n/n.std()
c=lambda h: np.array([int(h[i:i+2],16) for i in (1,3,5)],np.float32)/255
mix=lambda a,b,t: a*(1-t[...,None])+b*t[...,None]
out=mix(np.broadcast_to(c('#97904A'),(S,S,3)),c('#74793A'),wood)
out=mix(out,c('#D6B473'),desert); out=mix(out,c('#ECEAE2'),snow)
L=ext.mean(-1); hp=L-nd.gaussian_filter(L,7); shade=np.clip(hp*2.6,-.28,.28)*(1-.5*desert)
gx=nd.sobel(nd.gaussian_filter(L,1.2),1)+nd.sobel(nd.gaussian_filter(L,1.2),0); emb=np.clip(gx*.35,-.14,.14)
calm=1-.92*snow; shade=shade*calm; emb=emb*calm
out=out*(1+shade+emb+.035*noise(1.2)+.05*noise(14))[...,None]
Image.fromarray((np.clip(out,0,1)*255).astype(np.uint8)).save('public/sat/paint_land.jpg',quality=93)
# trees: random order = level-of-detail rank
W=1920; prob=np.clip(.15+.85*wood,0,1)*(1-desert)*(1-snow)*(nd.binary_erosion(land,iterations=3)); pts=[]
clump=np.clip(.5+.5*noise(16),0.05,1.4); prob=prob*clump
while len(pts)<60000:
    x=rng.integers(0,S,200000); y=rng.integers(700,3000,200000); ok=rng.random(200000)<prob[y,x]*.7
    for a,b in zip(x[ok],y[ok]): pts.append([round((a+rng.random()-S/2)/S*W,3),round((b+rng.random()-S/2)/S*W,3)])
json.dump(pts[:60000],open('public/sat/trees.json','w'),separators=(',',':'))
print('ok',len(pts))
