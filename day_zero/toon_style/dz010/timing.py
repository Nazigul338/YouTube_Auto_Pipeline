import json,os,subprocess,sys,numpy as np
from concurrent.futures import ThreadPoolExecutor
L=json.load(open('script.json'))['lines'];TEMPO=1.1
G={'p1_03':2.5,'p2_01':.5,'p2_03':.15,'p2_04':.15,'p2_05':.35,'p2_07':.45,'p2_08':.3,'p2_12':.8,'p3_04':.9,'p3_05':.5,'p3_06':.6,'p3_08':.55,'p3_09':.4,'p3_13':.7,'p4_05':.25,'p4_06':.2,'p4_08':.25,'p4_10':.7,'p4_11':.3,'p4_12':.5,'p4_13':.45,'p4_14':.4,'p4_16':.35,'p4_17':.25,'p4_18':.9,'p5_05':.3,'p5_06':.6,'p5_10':.4,'p5_14':.8,'p6_02':.5,'p6_04':.35,'p6_05':.8,'p7_04':.45,'p7_05':.6,'p7_06':.25,'p7_10':.3,'p7_12':.7,'p7_13':.9,'p7_14':.6,'p7_15':.5,'p7_16':.35,'p7_17':1.6,'p8_02':.3,'p8_03':.5,'p8_05':.35,'p8_07':5.2}
os.makedirs('voice',exist_ok=True)
def one(l):
    i=l['id'];src=f'raw/{i}.mp3';f=f'voice/{i}.wav'
    if not os.path.exists(src): return None
    subprocess.run(['ffmpeg','-y','-v','error','-i',src,'-af',f'atempo={TEMPO}','-ar','24000','-ac','1',f],check=True)
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-'],capture_output=True).stdout,np.float32)
    n=800;r=np.sqrt(np.array([np.mean(a[k:k+n]**2) for k in range(0,len(a),n)])+1e-9);r=r/np.percentile(r,94);k=np.where(r>.05)[0]
    return (k[-1]+1)/30,[round(float(min(1.2,x)),2) for x in r[:k[-1]+2]]
R=list(ThreadPoolExecutor(4).map(one,L));t=.12;T={};miss=[]
for l,r in zip(L,R):
    if r: d,env=r
    else: d=len(l['text'])/16.2+.2;env=[round(abs(np.sin(i*.55)),2) for i in range(int(d*30))];miss.append(l['id'])
    T[l['id']]=dict(s=round(t,3),d=round(d,3),env=env);t+=d+G.get(l['id'],.22)
open('timing.js','w').write('const T='+json.dumps(T)+',DUR='+str(round(t,3))+';')
print('DUR',round(t,1),'missing',len(miss))
