# line audio -> timing.js (starts, durations, mouth envelope); estimated timing for missing lines
import json,os,subprocess,numpy as np
L=json.load(open('/home/user/YouTube_Auto_Pipeline/stickman_tts/toon_test/script.json'))['lines']
gap={'n1':.12,'n2':.15,'s1':.75,'n3':.35,'m1':1.0,'n4':.35,'n5':.45,'j1':.3,'n6':.55,'n7':2.6}
t=.35;T={}
for l in L:
    f=f"voice/{l['id']}.mp3"
    if os.path.exists(f):
        a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','1','-ar','24000','-'],capture_output=True).stdout,np.float32)
        n=800;r=np.sqrt(np.array([np.mean(a[i:i+n]**2) for i in range(0,len(a),n)])+1e-9);r=r/np.percentile(r,96)
        k=np.where(r>.05)[0];d=(k[-1]+1)/30;env=[round(float(min(1.2,x)),2) for x in r[:k[-1]+2]]
    else: d=len(l['text'])/15;env=[round(abs(np.sin(i*.55)),2) for i in range(int(d*30))]
    T[l['id']]=dict(s=round(t,3),d=round(d,3),env=env);t+=d+gap[l['id']]
open('timing.js','w').write('const T='+json.dumps(T)+',DUR='+str(round(t,3))+';')
print({k:(v['s'],v['d']) for k,v in T.items()},'DUR',t)
