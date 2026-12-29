// 10 s 2.5D stickman test scene: node render.js [t1,t2 for stills]; then python3 snd.py and mux with ffmpeg
// second scene: SCENE=/v2.html FRAMES=426 node render.js; narration: history_map_tts.yml (Rasalgethi)
const {chromium}=require('playwright'),fs=require('fs'),{spawn}=require('child_process');
(async()=>{const D=__dirname,T=D+'/../../node_modules/three/build/';
 const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1280,height:720}});
 p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()==='error'&&console.log('LOG',m.text()));
 await p.route('http://x/**',r=>{const u=new URL(r.request().url()).pathname;const f=u==='/'?D+(process.env.SCENE||'/index.html'):u==='/font.ttf'?D+'/../../public/fonts/MapDisplay.ttf':T+u.slice(1);r.fulfill({body:fs.readFileSync(f),contentType:u.endsWith('.js')?'text/javascript':u==='/'?'text/html':'font/ttf'})});
 await p.goto('http://x/');await p.waitForFunction('window.ready',null,{timeout:60000});
 const frame=async t=>Buffer.from((await p.evaluate(t=>{render(t);return document.getElementById('out').toDataURL('image/jpeg',.94)},t)).split(',')[1],'base64');
 if(process.argv[2]){for(const t of process.argv[2].split(','))fs.writeFileSync(`${D}/s_${t}.jpg`,await frame(+t))}
 else{const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-r','30','-i','-','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',D+'/stikman_test.mp4'],{stdio:['pipe','inherit','inherit']});
  for(let i=0;i<+(process.env.FRAMES||300);i++){if(!ff.stdin.write(await frame(i/30)))await new Promise(r=>ff.stdin.once('drain',r))}ff.stdin.end();await new Promise(r=>ff.on('close',r))}
 await b.close()})();
