const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),cp=require('child_process'),D=__dirname;
const F={'/':'index.html','/m6.jpg':'m6.jpg','/m8.jpg':'m8.jpg','/font.ttf':'/home/user/youtube_auto_pipeline/tools/history_map/public/fonts/MapDisplay.ttf'};
(async()=>{const s=http.createServer((q,r)=>{const f=F[q.url];if(!f){r.writeHead(404);return r.end()}r.writeHead(200,{'Content-Type':q.url==='/'?'text/html':'application/octet-stream'});fs.createReadStream(require('path').resolve(D,f)).pipe(r)}).listen(0);
const b=await chromium.launch(),p=await b.newPage();p.on('pageerror',e=>console.log('ERR',e.message));await p.goto('http://127.0.0.1:'+s.address().port);await p.waitForFunction('window.ready',null,{timeout:30000});
const sh=async t=>Buffer.from((await p.evaluate(t=>render(t),t)).split(',')[1],'base64');const[,,m,a,N]=process.argv;
if(m==='st'){fs.rmSync(D+'/st',{recursive:true,force:true});fs.mkdirSync(D+'/st');let i=0;for(const t of a.split(','))fs.writeFileSync(`${D}/st/${String(i++).padStart(2,'0')}.jpg`,await sh(+t))}
else{const n=48*30,x=Math.floor(n*a/N),y=Math.floor(n*(+a+1)/N),ff=cp.spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate','30','-i','-','-c:v','libx264','-crf','19','-pix_fmt','yuv420p',`${D}/s${a}.mp4`],{stdio:['pipe','inherit','inherit']});for(let k=x;k<y;k++)if(!ff.stdin.write(await sh(k/30)))await new Promise(r=>ff.stdin.once('drain',r));ff.stdin.end();await new Promise(r=>ff.on('close',r))}
await b.close();s.close()})();
