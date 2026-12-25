const { launch } = require('/root/.claude/skills/stickman-films/scripts/_browser'); const fs=require('fs'); const D=__dirname;
(async()=>{const W=4,N=+process.argv[2]||225;fs.rmSync(D+'/f',{recursive:true,force:true});fs.mkdirSync(D+'/f');
 await Promise.all([...Array(W).keys()].map(async w=>{const b=await launch({});const p=await b.newPage({viewport:{width:1920,height:1080}});p.on('pageerror',e=>console.log('ERR',e.message));await p.goto('file://'+D+'/char.html');
  for(let i=w;i<N;i+=W){await p.evaluate(t=>frame(t),i/30);await p.screenshot({path:`${D}/f/${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:93})}await b.close()}))})();
