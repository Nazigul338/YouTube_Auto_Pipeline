// node render.js stills t1,t2,...  |  node render.js seg <i> <n>
const {chromium}=require('playwright'),fs=require('fs'),{spawn}=require('child_process');
(async()=>{const D=__dirname,N=D+'/node_modules/';
 const files={'/':D+'/cover.html','/person.js':D+'/person.js','/topo.js':D+'/topo.js','/timeline.json':D+'/timeline.json','/land.json':N+'world-atlas/land-50m.json','/font.ttf':'/home/user/youtube_auto_pipeline/tools/history_map/public/fonts/MapDisplay.ttf'};
 const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1280,height:720}});
 p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()==='error'&&console.log('LOG',m.text()));
 await p.route('http://x/**',r=>{const u=new URL(r.request().url()).pathname,f=files[u]||(u.startsWith('/img/')?D+u:N+'three/build'+u);r.fulfill({body:fs.readFileSync(f),contentType:u.endsWith('.js')?'text/javascript':u==='/'?'text/html':u.endsWith('json')?'application/json':u.endsWith('jpg')?'image/jpeg':'font/ttf'})});
 await p.goto('http://x/');await p.waitForFunction('window.ready',null,{timeout:180000});
 for(const k of 'ABC')fs.writeFileSync(`${D}/23_aral_${k}.jpg`,Buffer.from((await p.evaluate(k=>cover(k),k)).split(',')[1],'base64'));
 await b.close()})();
