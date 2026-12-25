// node render.js sheet | node render.js full
const { launch } = require('/root/.claude/skills/stickman-films/scripts/_browser'); const fs=require('fs'),D=__dirname,full=process.argv[2]=='full';
(async()=>{const W=4,o=D+(full?'/f':'/p');fs.rmSync(o,{recursive:true,force:true});fs.mkdirSync(o);let next=0,L=null;
 await Promise.all([...Array(W).keys()].map(async w=>{const b=await launch({});const p=await b.newPage({viewport:{width:1920,height:1080}});p.on('pageerror',e=>console.log('ERR',e.message));await p.goto('file://'+D+'/film.html');await p.evaluate(()=>ready);
  if(!L){L=await p.evaluate(f=>f?[...Array(Math.round(DUR*30)).keys()].map(i=>i/30):SHOTS.flatMap((s,i)=>{const a=s.a(),e=i+1<SHOTS.length?SHOTS[i+1].a():DUR;return [a+(e-a)*.25,a+(e-a)*.9]}),full);console.log(L.length,'frames')}
  while(next<L.length){const i=next++;await p.evaluate(t=>frame(t),L[i]);await p.screenshot({path:`${o}/${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:93})}await b.close()}))})();
