// Renders the selected 3D scenes of a story: node scenes3d/render.mjs <story.json> [--size 1920x1080] [--only id] [--still 0.1,0.5,0.9 --out dir] [--jobs 2]
// Free, no GPU: headless Chromium + ffmpeg. Unchanged clips are not rendered again (hash of code + timing).
import {createRequire} from 'module';import {createHash} from 'crypto';import http from 'http';import fs from 'fs';import path from 'path';import {spawn} from 'child_process';import {fileURLToPath} from 'url';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.dirname(here),req=createRequire(import.meta.url),esbuild=req('esbuild');
const pw=(()=>{for(const r of[req,createRequire('/opt/node-tools/')])try{return r('playwright')}catch{}throw Error('playwright is not installed')})();
const A=process.argv.slice(2),opt=(n,d)=>{const i=A.indexOf('--'+n);return i<0?d:A[i+1]};
const story=JSON.parse(fs.readFileSync(A[0])),FPS=story.fps||30,HANDLE=.4,[W,H]=opt('size','1920x1080').split('x').map(Number),only=opt('only'),still=opt('still'),out=opt('out',path.join(root,'public/clips3d'));
fs.mkdirSync(out,{recursive:true});
const srcHash=mod=>{const h=createHash('sha1');for(const f of[mod,...fs.readdirSync(here+'/kit').sort().map(f=>here+'/kit/'+f),here+'/page.js',here+'/render.mjs'])h.update(fs.readFileSync(f));return h};
const list=(story.scenes3d||[]).filter(s=>!only||only.split(',').includes(s.id)).map(s=>{const mod=`${here}/scenes/${s.scene}.js`,D=s.t1-s.t0+2*HANDLE,N=Math.ceil(D*FPS)+1,key=srcHash(mod).update(JSON.stringify([s.shot,N,W,H,FPS])).digest('hex');return{...s,mod,D,N,key,file:`${out}/${s.id}.mp4`}})
 .filter(s=>still||!(fs.existsSync(s.file)&&fs.existsSync(s.file+'.key')&&fs.readFileSync(s.file+'.key','utf8')===s.key&&(console.log('cached',s.id),1)));
if(!list.length)process.exit(0);
const js={};for(const m of new Set(list.map(s=>s.mod)))js[path.basename(m,'.js')]=(await esbuild.build({entryPoints:[here+'/page.js'],bundle:true,write:false,format:'esm',minify:true,alias:{'scene-module':m},nodePaths:[root+'/node_modules']})).outputFiles[0].text;
const srv=http.createServer((q,r)=>{const u=q.url.split('?')[0],m=u.match(/^\/(\w+)\.js$/);r.writeHead(200,{'content-type':m?'text/javascript':'text/html'});r.end(m?js[m[1]]:`<!doctype html><body><script type=module src="/${u.slice(1)}.js"></script>`)}).listen(0);await new Promise(r=>srv.on('listening',r));
const exe=process.env.CHROMIUM_PATH;
const browser=await pw.chromium.launch({...(exe?{executablePath:exe}:{}),args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const open=async s=>{const p=await browser.newPage({viewport:{width:W,height:H}});p.on('console',m=>m.type()==='error'&&console.log('[page]',m.text().slice(0,1800)));p.on('pageerror',e=>console.log('[page]',e.stack));await p.goto(`http://localhost:${srv.address().port}/${s.scene}?shot=${s.shot}&w=${W}&h=${H}`);await p.waitForFunction('window.ready||window.err',null,{timeout:120000});const e=await p.evaluate('window.err');if(e)throw Error(e);return p};
const enc=f=>spawn('ffmpeg',['-loglevel','error','-y','-f','image2pipe','-framerate',FPS,'-c:v','mjpeg','-i','-','-vf','eq=contrast=1.05:saturation=1.04,vignette=PI/9,noise=alls=3:allf=t,scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','fast','-crf','14','-pix_fmt','yuv420p','-g','15','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',f],{stdio:['pipe','inherit','inherit']});
const one=async s=>{const p=await open(s),t0=Date.now();
 if(still){for(const k of still.split(',').map(Number)){const d=await p.evaluate(([t,D])=>frame(t,D),[k*s.D,s.D]);fs.writeFileSync(`${out}/${s.id}_${k}.jpg`,Buffer.from(d.split(',')[1],'base64'))}await p.close();return}
 const ff=enc(s.file+'.part.mp4');for(let f=0;f<s.N;f++){const d=await p.evaluate(([t,D])=>frame(t,D),[f/FPS,s.D]);if(!ff.stdin.write(Buffer.from(d.split(',')[1],'base64')))await new Promise(r=>ff.stdin.once('drain',r))}
 ff.stdin.end();const c=await new Promise(r=>ff.on('close',r));if(c)throw Error('ffmpeg '+c);fs.renameSync(s.file+'.part.mp4',s.file);fs.writeFileSync(s.file+'.key',s.key);console.log('done',s.id,s.N,'frames',Math.round((Date.now()-t0)/s.N),'ms/frame');await p.close()};
const q=[...list];await Promise.all(Array.from({length:Math.min(+opt('jobs',2),q.length)},async()=>{while(q.length)await one(q.shift())}));await browser.close();srv.close();
