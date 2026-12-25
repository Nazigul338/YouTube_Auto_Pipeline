"""Technical QA of a finished map film: python scripts/qa_film.py story.json film.mp4"""
import json,re,subprocess,sys
import numpy as np
S,F=json.load(open(sys.argv[1])),sys.argv[2];bad=[]
def ok(n,v,c):
    print('✅' if c else '❌',n,v)
    if not c: bad.append(n)
j=json.loads(subprocess.run(['ffprobe','-v','error','-count_packets','-show_entries','stream=codec_type,nb_read_packets,width,height:format=duration','-of','json',F],capture_output=True,text=True).stdout)
v=next(s for s in j['streams'] if s['codec_type']=='video');n=int(v['nb_read_packets']);want=round(S['durationSec']*S['fps']);ok('frames',f'{n}/{want}',abs(n-want)<=1)
p=[subprocess.Popen(['ffmpeg','-hide_banner','-nostats','-i',F,*x,'-f','null','-'],stderr=subprocess.PIPE,text=True) for x in(['-vf','scale=480:-2,freezedetect=n=0.0003:d=0.5,blackdetect=d=0.05','-an'],['-af','ebur128=peak=true','-vn'])]
e=[x.communicate()[1] for x in p]
fz=re.findall(r'freeze_start: ([\d.]+)',e[0]);bl=re.findall(r'black_start:([\d.]+)',e[0]);ok('no frozen picture',fz,not fz);ok('no black frames',bl,not bl)
I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',e[1])[-1]);pk=float(re.findall(r'Peak:\s+(-?[\d.]+)',e[1])[-1]);ok('loudness',f'{I} LUFS, peak {pk} dB',abs(I+14)<=.7 and pk<=-1)
# a layer (routes, pins, titles) missing for 1-3 frames. Two tests, because map texture flickers in small blocks while the camera travels:
# camera at rest: several blocks change and then return exactly; always: pixels in the story's own route/pin colours vanish and return
# The film is read in pieces (long films do not fit in memory at once); pieces overlap so nothing is missed at the joins.
B=lambda x:np.abs(x).reshape(len(x),18,10,32,10).mean((2,4));hit={}
cols={r['color'] for b in S.get('beats',[]) for r in b.get('routes',[])}|set(S.get('qaColors',[]))
moving=np.zeros(want+60,bool)
for b in S.get('beats',[]):moving[max(0,int(b['start']*S['fps'])-1):int((b['start']+b['camera'].get('move',1)+.2)*S['fps'])+1]=True
for b in S.get('beats',[]):  # a title that pops in grows and settles: the same picture returns
    for x in b.get('bigText',[]):i=int((b['start']+x['t'])*S['fps']);moving[max(0,i-1):i+20]=True
def check(a,off):
    if len(a)<8: return
    g=a.mean(3,dtype=np.float32)
    n=[np.array([(np.abs(f.astype(np.int16)-np.array([int(c[k:k+2],16) for k in(1,3,5)],np.int16)).sum(2)<75).sum() for f in a]) for c in cols]
    D=[B(g[k:]-g[:-k]) for k in(1,2,3,4)]
    for k in(1,2,3):
        d1,d2,d3=D[0][:len(g)-k-1],D[0][k:],D[k];still=~moving[off+1:off+len(d1)+1]
        c=((d1>9)&(d2>9)&(d3<.25*np.minimum(d1,d2))).sum((1,2))
        for i in np.where(still&(c>=6))[0]:hit[off+i+1]='blocks'
        for m in n:
            lo=np.minimum(m[:-k-1],m[k+1:])
            for i in np.where((lo>=25)&(m[1:-k]<.35*lo)&(m[k:-1]<.35*lo))[0]:hit[off+i+1]='colour'
    # an old slice that shows in every second frame: the same block flips there and back at least 3 times in a row
    p=(D[0][:-1]>6)&(D[0][1:]>6)&(D[1]<.3*np.minimum(D[0][:-1],D[0][1:]));p=p[:-2]&p[1:-1]&p[2:]
    for i in np.where(p.any((1,2)))[0]:hit[off+i+1]='flicker'
dec=subprocess.Popen(['ffmpeg','-v','error','-i',F,'-vf','scale=320:180,format=rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
fs=320*180*3;keep=np.zeros((0,180,320,3),np.uint8);off=0
while True:
    buf=dec.stdout.read(fs*600)
    if not buf: break
    new=np.frombuffer(buf[:len(buf)//fs*fs],np.uint8).reshape(-1,180,320,3);a=np.concatenate([keep,new]);check(a,off)
    keep=a[-12:].copy();off+=len(a)-len(keep)
t=sorted((round(int(i)/S['fps'],2),w) for i,w in hit.items() if not any(s['t0']-.8<i/S['fps']<s['t1']+1.1 for s in S.get('scenes3d',[])))
ok('no dropped layers (map parts)',t[:12],not t)
sys.exit(bool(bad))
