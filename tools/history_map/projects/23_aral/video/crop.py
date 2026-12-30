from PIL import Image
import glob,os
U='/root/.claude/uploads/4b2c51d9-bac1-5ff3-88c0-bd510bd8b3ca/'
def load(p):
    im=Image.open(U+p).convert('RGB');print(p,im.size);return im
a,b,c=load('4cee1f1f-image.png'),load('586917c7-image.png'),load('1aa3ebc3-image.png')
def save(im,box,n):
    W,H=im.size
    x0,y0,x1,y1=box
    p=im.crop((round(x0*W),round(y0*H),round(x1*W),round(y1*H)))
    p.save(f'aral/img/{n:02d}.jpg',quality=95)
# collages 1 and 2: plain 2x2
for im,start in ((b,1),(c,5)):
    for i,(x,y) in enumerate([(0,0),(1,0),(0,1),(1,1)]):
        xs=[(0,.4965),(.5045,1)][x];ys=[(0,.4925),(.508,1)][y]
        save(im,(xs[0],ys[0],xs[1],ys[1]),start+i)
# collages 3 and 4 share one picture, with number banners below
X=[(.002,.2455),(.251,.4935),(.508,.7480),(.7545,.998)];Y=[(.003,.4365),(.448,.875)]
for i,(x,y) in enumerate([(0,0),(1,0),(0,1),(1,1)]):
    save(a,(X[x][0],Y[y][0],X[x][1],Y[y][1]),9+i);save(a,(X[x+2][0],Y[y][0],X[x+2][1],Y[y][1]),13+i)
ims=[Image.open(f'aral/img/{n:02d}.jpg') for n in range(1,17)]
s=Image.new('RGB',(1600,4*300),'#000')
for k,p in enumerate(ims):
    q=p.copy();q.thumbnail((398,298));s.paste(q,(k%4*400,k//4*300))
    print(k+1,p.size)
s.save('aral/sheet.jpg')
