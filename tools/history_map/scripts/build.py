"""One command for a map film with selected 3D scenes: python scripts/build.py projects/<name> [--size 1920x1080|1080x1920] [--parts 3]
rules → 3D clips (cached) → map film in parallel parts → sound → technical QA. Needs in the project: story.json, mix.wav."""
import argparse,json,math,os,pathlib,re,shutil,subprocess,sys
root=pathlib.Path(__file__).resolve().parent.parent
ap=argparse.ArgumentParser();ap.add_argument('project');ap.add_argument('--size',default='1920x1080');ap.add_argument('--parts',type=int,default=3);ap.add_argument('--still',help='seconds, comma separated: only save these frames')
a=ap.parse_args();P=pathlib.Path(a.project).resolve();out=P/'out';out.mkdir(exist_ok=True);w,h=map(int,a.size.split('x'))
env={**os.environ,'REMOTION_ASPECT':'9x16' if h>w else '16x9'}
def run(c):
    r=subprocess.run(list(map(str,c)),cwd=root,env=env)
    if r.returncode: sys.exit(f'stopped: {pathlib.Path(str(c[1])).name} failed')
story=json.loads((P/'story.json').read_text())
run([sys.executable,'scripts/check_scenes3d.py',P/'story.json'])
shutil.copy(P/'story.json',root/'public/story.json')
if story.get('scenes3d'): run(['node','scenes3d/render.mjs',P/'story.json','--size',a.size])
chrome=env.get('CHROMIUM_PATH') or ('/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None)
if chrome: env['CHROMIUM_REAL']=chrome;chrome=root/'scripts/chrome.sh'
# one page at a time per process + software GL: with more pages in one browser the layer above the map was missing in some frames
R=['--concurrency=1','--gl=swangle','--log=error']+([f'--browser-executable={chrome}'] if chrome else [])
B=out/'bundle';shutil.rmtree(B,ignore_errors=True);run(['npx','remotion','bundle','src/index.ts','--out-dir',B,'--log=error'])
if a.still:
    ts=a.still.split(',');J=[subprocess.Popen(['sh','-c',' && '.join(' '.join(['npx','remotion','still',str(B),'MapShort',f'{out}/s_{float(t):05.2f}.jpg',f'--frame={round(float(t)*story["fps"])}']+R[1:]) for t in ts[i::3])],cwd=root,env=env) for i in range(min(3,len(ts)))]
    sys.exit(max(j.wait() for j in J))
N=math.ceil(story['durationSec']*story['fps']);n=max(1,a.parts);cut=[N*i//n for i in range(n+1)]
J=[subprocess.Popen(['npx','remotion','render',str(B),'MapShort',f'{out}/p{i}.mp4',f'--frames={cut[i]}-{cut[i+1]-1}','--muted','--crf=15','--offthreadvideo-cache-size-in-bytes=300000000']+R,cwd=root,env=env) for i in range(n)]
if max(j.wait() for j in J): sys.exit('render failed')
(out/'l.txt').write_text(''.join(f"file 'p{i}.mp4'\n" for i in range(n)));run(['ffmpeg','-v','error','-y','-f','concat','-i',out/'l.txt','-c','copy',out/'v.mp4'])
F=out/f'{P.name}_{w}x{h}.mp4'
run(['ffmpeg','-v','error','-y','-i',out/'v.mp4','-i',P/'mix.wav','-map','0:v','-map','1:a','-vf','scale=in_range=auto:out_range=tv,format=yuv420p','-c:v','libx264','-preset','fast','-crf','18','-maxrate','14M','-bufsize','28M','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',F])
run([sys.executable,'scripts/qa_film.py',P/'story.json',F]);print(F)
