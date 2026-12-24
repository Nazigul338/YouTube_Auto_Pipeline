import {createRequire} from 'module';const require=createRequire('/opt/node-tools/');let pw;try{pw=require('playwright')}catch{pw=createRequire(import.meta.url)('playwright')}
import http from 'http';import fs from 'fs';import path from 'path';
const dir=path.dirname(new URL(import.meta.url).pathname);const [w,...ts]=process.argv.slice(2);
const srv=http.createServer((q,r)=>{const f=dir+'/'+(q.url.split('?')[0].slice(1)||'index.html');fs.readFile(f,(e,b)=>{r.writeHead(e?404:200,{'content-type':f.endsWith('js')?'text/javascript':f.endsWith('html')?'text/html':'application/json'});r.end(b)})}).listen(0);
await new Promise(r=>srv.on('listening',r));
const b=await pw.chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:+w,height:Math.round(process.env.TALL?w*16/9:w*9/16)}});p.on('console',m=>/error|warn/i.test(m.type())&&console.log(m.text().slice(0,1500)));p.on('pageerror',e=>console.log('PE',e.stack));
await p.goto(`http://localhost:${srv.address().port}/short.html?w=${w}${process.env.TALL?'&tall':''}`);await p.waitForFunction('window.ready||window.err',null,{timeout:120000});const er=await p.evaluate('window.err');if(er){console.log(er);process.exit(1)}
if(process.env.SLIP)console.log('slip',JSON.stringify(await p.evaluate('slip()')));
import {spawn} from 'child_process';
for(const q of ts){const [n,N]=q.split(':');const ff=spawn('ffmpeg',['-loglevel','error','-y','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-vf','eq=contrast=1.07:saturation=1.04:gamma=0.97,vignette=PI/8,scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','fast','-crf','13','-pix_fmt','yuv420p','-g','15','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','sh_'+n+'.mp4'],{stdio:['pipe','inherit','inherit']});const t0=Date.now();
for(let f=0;f<+N;f++){const d=await p.evaluate(([n,k,d])=>{shot(n,k,d);return document.querySelector('canvas').toDataURL('image/jpeg',.97)},[n,f/30,N/30]);if(!ff.stdin.write(Buffer.from(d.split(',')[1],'base64')))await new Promise(r=>ff.stdin.once('drain',r))}
ff.stdin.end();await new Promise(r=>ff.on('close',r));console.log('DONE',n,N,((Date.now()-t0)/N)|0,'ms/f')}
await b.close();srv.close();
