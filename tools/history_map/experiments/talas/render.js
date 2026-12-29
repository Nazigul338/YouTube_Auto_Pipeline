// 60 s test (Battle of Talas): node render.js [t1,t2 for stills] → talas_video.mp4; needs person.js, topo.js, land.json (see prep.sh)
const {chromium}=require('playwright'),fs=require('fs'),{spawn}=require('child_process');
(async()=>{const D=__dirname,N=D+'/node_modules/';
 const files={'/':D+'/index.html','/person.js':D+'/person.js','/topo.js':D+'/topo.js','/land.json':N+'world-atlas/land-50m.json','/font.ttf':'/home/user/youtube_auto_pipeline/tools/history_map/public/fonts/MapDisplay.ttf'};
 const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1280,height:720}});
 p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()==='error'&&console.log('LOG',m.text()));
 await p.route('http://x/**',r=>{const u=new URL(r.request().url()).pathname,f=files[u]||N+'three/build'+u;r.fulfill({body:fs.readFileSync(f),contentType:u.endsWith('.js')?'text/javascript':u==='/'?'text/html':u.endsWith('json')?'application/json':'font/ttf'})});
 await p.goto('http://x/');await p.waitForFunction('window.ready',null,{timeout:120000});
 const frame=async t=>Buffer.from((await p.evaluate(t=>{render(t);return document.getElementById('out').toDataURL('image/jpeg',.93)},t)).split(',')[1],'base64');
 if(process.argv[2]){for(const t of process.argv[2].split(','))fs.writeFileSync(`${D}/s_${(+t).toFixed(1).padStart(4,'0')}.jpg`,await frame(+t))}
 else{const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-r','30','-i','-','-c:v','libx264','-crf','19','-pix_fmt','yuv420p',D+'/talas_video.mp4'],{stdio:['pipe','inherit','inherit']});
  for(let i=0;i<1800;i++){if(!ff.stdin.write(await frame(i/30)))await new Promise(r=>ff.stdin.once('drain',r));if(i%300===0)console.log('frame',i)}ff.stdin.end();await new Promise(r=>ff.on('close',r))}
 await b.close()})();
