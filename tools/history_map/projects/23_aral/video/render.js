// node render.js stills t1,t2,...  |  node render.js seg <i> <n>
const {chromium}=require('playwright'),fs=require('fs'),{spawn}=require('child_process');
(async()=>{const D=__dirname,N=D+'/node_modules/';
 const files={'/':D+'/index.html','/person.js':D+'/person.js','/topo.js':D+'/topo.js','/timeline.json':D+'/timeline.json','/land.json':N+'world-atlas/land-50m.json','/font.ttf':'/home/user/youtube_auto_pipeline/tools/history_map/public/fonts/MapDisplay.ttf'};
 const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1920,height:1080}});
 p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()==='error'&&console.log('LOG',m.text()));
 await p.route('http://x/**',r=>{const u=new URL(r.request().url()).pathname,f=files[u]||(u.startsWith('/img/')?D+u:N+'three/build'+u);r.fulfill({body:fs.readFileSync(f),contentType:u.endsWith('.js')?'text/javascript':u==='/'?'text/html':u.endsWith('json')?'application/json':u.endsWith('jpg')?'image/jpeg':'font/ttf'})});
 await p.goto('http://x/');await p.waitForFunction('window.ready',null,{timeout:180000});
 const frame=async(t,q)=>Buffer.from((await p.evaluate(([t,q])=>{render(t);return document.getElementById('out').toDataURL('image/jpeg',q)},[t,q])).split(',')[1],'base64');
 const DUR=await p.evaluate(()=>DUR);
 if(process.argv[2]==='stills'){const sh=await p.evaluate(()=>shots);const ts=process.argv[3]?process.argv[3].split(',').map(Number):sh.map((s,i)=>(s[0]+(i+1<sh.length?sh[i+1][0]:DUR))/2);fs.mkdirSync(D+'/st',{recursive:true});
  for(let i=0;i<ts.length;i++)fs.writeFileSync(`${D}/st/${String(i).padStart(3,'0')}.jpg`,await frame(ts[i],.8));console.log('shots',sh.length,'longest',Math.max(...sh.map((s,i)=>(i+1<sh.length?sh[i+1][0]:DUR)-s[0])).toFixed(1))}
 else{const i=+process.argv[3],n=+process.argv[4],N_=Math.round(DUR*30),a=Math.floor(N_*i/n),z=Math.floor(N_*(i+1)/n);
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-r','30','-i','-','-c:v','libx264','-preset','medium','-crf','21','-pix_fmt','yuv420p',`${D}/seg${i}.mp4`],{stdio:['pipe','inherit','inherit']});
  for(let k=a;k<z;k++){if(!ff.stdin.write(await frame(k/30,.92)))await new Promise(r=>ff.stdin.once('drain',r));if((k-a)%300===0)console.log('frame',k-a,'/',z-a,new Date().toISOString())}ff.stdin.end();await new Promise(r=>ff.on('close',r));console.log('done',i)}
 await b.close()})();
