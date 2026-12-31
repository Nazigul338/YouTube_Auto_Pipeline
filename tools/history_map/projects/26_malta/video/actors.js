import {INK,path,line,limb,person} from '/person.js';
const sin=Math.sin,cos=Math.cos;let R=1;const rnd=()=>(R=(R*16807)%2147483647)/2147483647;const pick=a=>a[Math.floor(rnd()*a.length)];
const KIT={fisher:{coat:['#8a6a45','#5c6b73','#7a5a4a','#4f6248'],hat:['cap'],hatc:['#4b4b55','#5a4632']},
 woman:{coat:['#a8473f','#7a3b69','#2f7d6d','#b5673a'],hat:['scarf'],hatc:['#c0392b','#f4ecd8','#2f6690'],woman:true},
 worker:{coat:['#60707d','#8b7b52','#73655a'],hat:['cap','wrap'],hatc:['#3f4854','#f4ecd8']},
 child:{coat:['#e0a33a','#3f86a8','#c9503f'],hat:['cap'],hatc:['#2f6690','#a8323c']},
 elder:{coat:['#6b5a7a','#77603f'],hat:['fur','wrap'],hatc:['#2b2b33','#f4ecd8'],beard:true}};
function mk(kind,i){const K=KIT[kind];return {skin:['#f1c79b','#e0a878','#e8b587','#d99e70'][i%4],coat:K.coat[i%K.coat.length],dark:'#4a3b30',trim:'#e6cf9a',sash:pick(['#2f7d6d','#8a5a2b','#7a3b69','#2b5d8a']),pants:pick(['#4a3a30','#35344a','#55483a']),boot:'#3d2a1c',hair:pick(['#1d1410','#2b1a12','#4a2c1a']),hat:K.hat[i%K.hat.length],hatc:K.hatc[i%K.hatc.length],beard:!!K.beard||(kind==='fisher'&&i%3===0),woman:!!K.woman,pattern:i%4===1,kind}}
// pose: [gait phase, gait amount, arm, mood, lean, crouch, prop]
function POSE(act,t,o){const p=t+o;switch(act){
 case'walk':return[p*6,1,.05+.08*sin(p*6),0,0,0,null];
 case'run':return[p*11,1,.25+.25*sin(p*11),0,.2,0,null];
 case'haul':return[p*3,.25,.28+.3*sin(p*3.2),0,-.13-.1*sin(p*3.2),8,'rope'];
 case'dig':return[0,0,.1+.45*Math.max(0,sin(p*3.6)),0,.22-.2*Math.max(0,sin(p*3.6)),14*Math.max(0,-sin(p*3.6)),'shovel'];
 case'pick':return[0,0,-.12+.2*sin(p*4),0,.3+.07*sin(p*2),26,'cotton'];
 case'carry':return[p*5,.8,.18,0,.1,0,'sack'];
 case'case':return[p*4.5,.75,.02,0,.06,0,'case'];
 case'crate':return[p*5,.8,.3,0,-.05,0,'crate'];
 case'argue':return[0,0,.35+.4*Math.abs(sin(p*4)),sin(p*9)>0?1:0,.06*sin(p*4),0,null];
 case'point':return[0,0,.72+.04*sin(p*3),0,0,0,null];
 case'cheer':return[p*8,.3,.95+.08*sin(p*8),1,.05*sin(p*4),-18*Math.abs(sin(p*4)),null];
 case'cast':{const k=(p*.55)%1;return[0,0,k<.5?.2+k*1.5:.95-(k-.5)*1.5,0,k<.5?-.14:.18,0,'net']}
 case'mend':return[0,0,.12+.14*sin(p*5),0,.12,62,'mesh'];
 case'plant':return[0,0,-.22+.16*sin(p*3),0,.34,48,'sapling'];
 case'cough':return[p*3,.3,.55,sin(p*10)>0?1:0,.2+.08*sin(p*7),10,null];
 case'look':return[0,0,.62,0,.03*sin(p),0,null];
 case'sad':return[0,0,-.1,0,.13+.02*sin(p),6,null];
 default:return[0,0,.04+.05*sin(p*2),((p*.4)%3)<1?1:0,.02*sin(p*1.6),0,null]}}
function actor(g,o,act,t,off){const[ph,amt,arm,mood,lean,cr,prop]=POSE(act,t,off),hx=258+arm*72,hy=390-arm*176;
 g.save();g.translate(0,110);g.translate(200,480);g.rotate(lean);g.translate(-200,-480);
 if(cr){g.translate(0,480);g.scale(1,1-cr/400);g.translate(0,-480)}
 if(prop==='sack')path(g,()=>g.ellipse(120,250,70,92,-.5,0,7),'#c9ad78',8);
 person(g,o,ph,amt,arm,mood,((t+off)%3.1)<.12);
 if(prop==='shovel'){limb(g,[[hx-50,hy-60],[hx+55,hy+95]],9,'#8a5a30');path(g,()=>{g.moveTo(hx+40,hy+88);g.lineTo(hx+80,hy+78);g.lineTo(hx+92,hy+128);g.lineTo(hx+62,hy+140);g.closePath()},'#9aa3ab',6)}
 if(prop==='rope'){line(g,[[hx,hy],[395,hy+55]],9,'#8a6a3a');line(g,[[hx,hy],[395,hy+55]],3,'#e6cf9a')}
 if(prop==='sack')line(g,[[hx,hy],[160,225]],8,'#8a6a3a');
 if(prop==='case'){path(g,()=>g.roundRect(hx-40,hy+10,82,62,10),'#7a4a28',7);line(g,[[hx-12,hy+10],[hx,hy-4],[hx+12,hy+10]],7)}
 if(prop==='crate'){path(g,()=>g.rect(hx-95,hy-18,112,56),'#b07b3e',7);for(let i=0;i<4;i++)path(g,()=>g.ellipse(hx-76+i*25,hy-24,17,9,.3,0,7),'#b9c6cf',4)}
 if(prop==='cotton')for(const[x,y]of[[0,0],[13,-7],[-9,-9]])path(g,()=>g.arc(hx+x,hy+y,12,0,7),'#fff',4);
 if(prop==='net'||prop==='mesh'){const k=prop==='net'?Math.max(0,((t+off)*.55)%1-.45)*1.8:0,cx=hx+20+k*40,cy=hy+20+k*50,r=prop==='net'?26+k*70:55;g.strokeStyle='#d8cfb4';g.lineWidth=4;for(let i=-3;i<=3;i++){g.beginPath();g.moveTo(hx,hy);g.quadraticCurveTo(cx+i*r*.2,cy,cx+i*r*.28,cy+r*.8);g.stroke()}for(const q of[.35,.6,.82]){g.beginPath();g.ellipse(cx,cy+r*.8*q,r*q,r*q*.25,0,0,Math.PI);g.stroke()}}
 if(prop==='sapling'){limb(g,[[hx,hy+40],[hx,hy-8]],6,'#7a5a30');for(const[x,y]of[[-16,-14],[14,-20],[0,-34],[20,-2]])path(g,()=>g.ellipse(hx+x,hy+y,14,9,x*.03,0,7),'#7d9a3a',4)}
 g.restore()}

export {KIT,mk,actor};
