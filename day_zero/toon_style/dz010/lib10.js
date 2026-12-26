// helpers for DZ010
const PI2=Math.PI*2;const hs=(i,k)=>{const x=Math.sin(i*127.1+k*311.7)*43758.5453;return x-Math.floor(x)};
const at=(id,k=0)=>T[id].s+T[id].d*k, end=id=>T[id].s+T[id].d;
let NRG=0,CUT=0,NOW=0,U=0,DU=1;// U: seconds since the shot began, DU: its length
const talk=(id,rest='line',loud)=>{const t=NOW,L=T[id],i=Math.floor((t-L.s)*30);if(i<0||i>=L.env.length)return rest;let q=0;for(let k=-3;k<=3;k++)q+=(L.env[i+k]||0);NRG=q/7;const v=L.env[i],j=Math.floor(i/3)%4;return v<.12?(['smile','sad'].includes(rest)?rest:'line'):v<.35?'e':v<.7?(j%2?'a':'o'):(loud?'shout':'a')};
const blink=(t,o=0)=>{const x=(t+o*1.7+9)%2.9;return x<.13?1:0};
const walk=(t,sp=15)=>{const a=Math.sin(t*sp);return [a*20,-Math.max(0,a)*10,-a*20,-Math.max(0,-a)*10]};
const kick=(t,a=16)=>{const s=Math.sin(t*12);return[s*a,s*8,s*a,-s*8]};
const pop=(x,y,k)=>k<=0||k>=1?'':[0,1,2,3,4,5,6,7].map(i=>{const a=i*PI2/8,r1=40+90*k,r2=70+120*k;return l(`M${x+Math.cos(a)*r1} ${y+Math.sin(a)*r1*.6} L${x+Math.cos(a)*r2} ${y+Math.sin(a)*r2*.6}`,10*(1-k)+2,'#fff')}).join('');
const puff=(x,y,k,s=1)=>k<=0||k>=1?'':[-1,-.5,.5,1].map(d=>C(x+d*150*s*(.6+k),y-20*k*s*(2-Math.abs(d)),26*s*(1-k*.6),`rgba(255,250,235,${.9*(1-k)})`)).join('');
const speed=(k,o=.8)=>k<=0?'':`<g opacity="${o*k}">`+[...Array(26)].map((_,i)=>{const a=i*PI2/26+.1,r=(i%3)*60;return `<path d="M${960+Math.cos(a)*(760+r)} ${540+Math.sin(a)*(470+r)} L${960+Math.cos(a-.018)*1500} ${540+Math.sin(a-.018)*1500} L${960+Math.cos(a+.018)*1500} ${540+Math.sin(a+.018)*1500} Z" fill="#fff"/>`}).join('')+'</g>';
const rope=(x1,y1,x2,y2,sag=0)=>{const d=`M${x1} ${y1} Q${(x1+x2)/2+sag} ${(y1+y2)/2+Math.abs(sag)} ${x2} ${y2}`;return l(d,17)+l(d,9,'#d9a55b')+`<path d="${d}" fill="none" stroke="#a87432" stroke-width="7" stroke-dasharray="3 13"/>`};
const apple=(x,y,s,t)=>G(`translate(${x} ${y}) scale(${s})`,P('M0 -26 Q-14 -40 -34 -34 Q-60 -22 -52 14 Q-42 50 -16 50 Q0 44 16 50 Q42 50 52 14 Q60 -22 34 -34 Q14 -40 0 -26 Z','#c9483a',7)+N('M30 -24 Q50 -14 42 14 Q34 40 18 43 Q36 10 30 -24 Z','#9c2f26')+EL(-18,20,13,9,'#8a5a34',0,.8)+l('M0 -26 Q2 -46 12 -52',7)+P(`M20 -2 Q34 ${-18+Math.sin(t*6)*5} 30 ${-34+Math.sin(t*6)*6} Q40 ${-44+Math.sin(t*6)*6} 46 ${-32+Math.sin(t*6)*6} Q50 -12 34 6 Z`,'#a6d44c',5)+C(38,-34+Math.sin(t*6)*6,3.4,K)+EL(26,3,11,7,'#3a1a14'));
const down=[[-160,590,'relax'],[160,590,'relax']];
const char0=char;char=(o,p={})=>{const n=NRG;NRG=0;const u=Math.max(0,NOW-CUT);return char0(o,{...p,hy:(p.hy||0)-n*18,tilt:(p.tilt||0)+(n?Math.sin(NOW*13)*n*5:0),sq:(p.sq||1)*(1+.06*Math.exp(-u*9)*Math.cos(u*26))+n*.016})};
// one character on screen: x, foot y, scale, pose; h = height above the ground, sh=0 hides the shadow
const ch=(o,x,y,s,p={},rot=0,flip=1)=>{const h=p.h||0;return (p.sh===0?'':shadow(x,y,s,clamp(h/600)))+put(x,y-h,s,char(o,{t:NOW,lid:blink(NOW,o.ph||0),armL:down[0],armR:down[1],...p}),rot,flip)};
const F=(i,...a)=>ch(folk(i),...a);
const fl=(o=0,a=20)=>Math.sin(NOW*3+o*2)*a, wob=(o=0,a=9)=>Math.sin(NOW*4+o)*a;
const FLY=(o=0)=>({legs:kick(NOW+o,12),armL:[-228,350+Math.sin(NOW*7+o)*45,'open'],armR:[228,350-Math.sin(NOW*7+o)*45,'open'],sh:0});
const SHOCK=(o=0)=>({...FLY(o),big:1.18,lid:0,brow:20,ba:12,mouth:'shout',sweat:1});
const crowd=(list,y0,s,p=()=>({}))=>list.map(([x,i,dy=0],n)=>F(i,x,y0+dy,s,{back:1,sh:0,tilt:Math.sin(NOW*2+n)*3,...p(n,i)})).join('');
const CR=[[130,4,10],[430,1,40],[760,0,15],[1130,3,45],[1460,2,10],[1790,6,35]];
const HP=(x1,y1,x2,y2,f=1)=>{const a=Math.atan2(y2-y1,x2-x1)*180/Math.PI+90,d=Math.hypot(x2-x1,y2-y1);const k='M0 0 C0 -70 '+(70*f)+' -70 '+(68*f)+' -4 C'+(66*f)+' 26 '+(40*f)+' 28 '+(32*f)+' 10';return G(`translate(${x2} ${y2}) rotate(${a})`,l(`M0 ${d+120} L0 0`,21)+l(`M0 ${d+120} L0 0`,11,'#c9924f')+l(k,23)+l(k,12,'#c9d0da'))};
const HOOK=`<g transform="translate(4 0)">${HP(228,640,228,130)}</g>`;
const JP={armR:[232,500,'fist'],over:HOOK};
const txt=(x,y,z,s,f='#fff',rot=0,a='middle',w)=>`<text transform="translate(${x} ${y}) rotate(${rot})" font-family="LG" font-size="${z}" text-anchor="${a}" fill="${f}" stroke="${K}" stroke-width="${w??z*.16}" paint-order="stroke" stroke-linejoin="round">${s}</text>`;
const bl=(x,y,z,s,f=K,rot=0,a='middle')=>`<text transform="translate(${x} ${y}) rotate(${rot})" font-family="BL" font-size="${z}" text-anchor="${a}" fill="${f}">${s}</text>`;
const pulse=(k,s)=>{const q=back(0,.22,k);return q<=0?'':[q,s]};
const popIn=(x,y,k,s,rot=0)=>k<=0?'':G(`translate(${x} ${y}) rotate(${rot}) scale(${Math.max(.01,back(0,.24,k))})`,s);
const bub=(w,h,s,z=64,tx=-1,f='#fff')=>P(`M${-w/2+40} ${-h/2} H${w/2-40} Q${w/2} ${-h/2} ${w/2} ${-h/2+40} V${h/2-40} Q${w/2} ${h/2} ${w/2-40} ${h/2} H${tx*w*.12+34} L${tx*w*.3} ${h/2+64} L${tx*w*.12-34} ${h/2} H${-w/2+40} Q${-w/2} ${h/2} ${-w/2} ${h/2-40} V${-h/2+40} Q${-w/2} ${-h/2} ${-w/2+40} ${-h/2} Z`,f,9)+bl(0,z*.34,z,s);
const balloon=(x,y,s,rot=0,c='#fff')=>G(`translate(${x} ${y}) rotate(${rot}) scale(${s})`,P('M-120 -56 Q-150 -56 -150 -20 V20 Q-150 56 -120 56 H-16 L0 84 L16 56 H120 Q150 56 150 20 V-20 Q150 -56 120 -56 Z',c,8)+bl(0,20,58,"I'm fine"));
const plate=(x,y,s,rot=0)=>G(`translate(${x} ${y}) rotate(${rot}) scale(${s})`,P('M-78 -16 H46 Q82 -16 82 0 V14 Q82 26 46 26 H-60 Q-84 26 -84 8 Z','#6d7686',7)+P('M-78 -16 H46 Q82 -16 82 -2 Q80 10 46 10 H-62 Q-84 10 -84 -4 Q-84 -16 -78 -16 Z','#98a3b3',5)+C(-52,-3,6,'#4c5463')+C(48,-3,6,'#4c5463')+l('M-30 -8 H20',4,'#d5dce6'));
const shoeCut=(x,y,s,n,o='#e0524a')=>G(`translate(${x} ${y}) scale(${s})`,P('M-150 -250 H40 Q50 -120 120 -96 Q250 -70 262 10 V60 H-160 V-200 Z',o,11)+N('M-128 -232 H22 Q34 -106 108 -76 Q214 -52 232 8 V24 H-134 Z','#5b1f1c')+[...Array(n)].map((_,i)=>plate(26+(i%2)*6,24-i*30,1.72)).join('')+P('M-176 46 H272 V84 Q272 92 262 92 H-166 Q-176 92 -176 84 Z','#fff',11)+l('M-150 -250 H40',14)+l('M52 -132 L96 -156 M86 -100 L130 -128',14)+l('M52 -132 L96 -156 M86 -100 L130 -128',7,'#fff'));
const boots=(x,y,s,rot=0)=>G(`translate(${x} ${y}) rotate(${rot}) scale(${s})`,[-1,1].map(d=>G(`translate(${d*105} 0)`,P('M-78 -210 H62 L66 -96 Q132 -80 134 -20 V0 H-84 Z','#8a5a34',9)+N('M20 -206 H56 L60 -92 Q122 -74 126 -20 H40 Z','#6b4322')+P('M-94 0 H146 V44 H-94 Z','#6d7686',9)+l('M-80 10 H120',5,'#c9d0da')+P('M44 -84 Q128 -80 134 -20 V0 H60 Q70 -50 44 -84 Z','#d9a94a',8)+l('M-80 -160 H64 M-80 -110 H66',14)+l('M-78 -160 H62 M-78 -110 H64',6,'#e8c26a')+C(20,-160,9,'#ffe27a',4)+C(20,-110,9,'#ffe27a',4))).join(''));
const helmet=(x,y,s)=>G(`translate(${x} ${y}) scale(${s})`,P('M-150 150 Q-170 -150 0 -160 Q170 -150 150 150 Z','#d9a94a',10)+N('M60 -140 Q160 -110 142 146 H70 Q120 20 60 -140 Z','#b5802c')+P('M-178 140 Q0 180 178 140 L190 196 Q0 240 -190 196 Z','#b5802c',10)+C(0,0,92,'#8a5a1c',9)+C(0,0,72,'#bfe9f5',8)+[-150,150].map(q=>C(q,-10,26,'#8a5a1c',8)).join('')+[...Array(8)].map((_,i)=>C(Math.cos(i*PI2/8)*82,Math.sin(i*PI2/8)*82,6,'#ffe27a',3)).join('')+l('M-100 -96 Q-70 -126 -34 -134',10,'#ffe9a6'));
const net=(x1,x2,y,sag=60)=>{let d='';const n=14,q=(u,v)=>[x1+(x2-x1)*u,y+v*150+Math.sin(u*Math.PI)*sag*(1+v*.4)];for(let i=0;i<=n;i++){const a=q(i/n,0),b=q(i/n,1);d+=`M${a} L${b} `}for(const v of[0,.33,.66,1]){d+=`M${q(0,v)} `;for(let i=1;i<=n;i++)d+=`L${q(i/n,v)} `}return l(d,9)+l(d,4,'#f3e2b8')};
const table=(x,y,s)=>G(`translate(${x} ${y}) scale(${s})`,[-1,1].map(d=>P(`M${d*300-24} -330 H${d*300+24} L${d*300+18} 0 H${d*300-18} Z`,'#94583a',9)+N(`M${d*300+4} -326 H${d*300+20} L${d*300+14} -4 H${d*300+4} Z`,'#74422a')).join('')+P('M-390 -380 H390 V-326 H-390 Z','#b9743f',9)+l('M-370 -364 H300',6,'#dd9d63'));
const tint=(c,o)=>`<rect x="-600" y="-400" width="3200" height="1900" fill="${c}" opacity="${o}"/>`;
const storm=()=>tint('#27306a',.2);const rain=(n=90,o=.55)=>{let d='';for(let i=0;i<n;i++){const y=((hs(i,2)*1500+NOW*(1700+hs(i,3)*700))%1500)-200,x=hs(i,1)*2500-200-y*.35;d+=`M${x.toFixed(0)} ${y.toFixed(0)} l-28 78 `}return `<path d="${d}" stroke="#cfe0ff" stroke-width="4" opacity="${o}" fill="none"/>`};
const flash=t0=>{const u=NOW-t0;return u<0||u>.4?'':tint('#fff',(u<.08||(u>.14&&u<.2))?.38:.2*(1-u/.4))};
const bolt=(x,t0)=>{const u=NOW-t0;return u<0||u>.3?'':P(`M${x} -60 L${x-90} 210 H${x-10} L${x-130} 520 L${x+90} 150 H${x+10} L${x+80} -60 Z`,'#fff6b0',7)};
const wind=()=>[0,1,2,3,4].map(i=>{const x=((NOW*1500+i*700)%3200)-700,y=150+i*190;return `<path d="M${x} ${y} q150 -30 300 0 t240 -6" stroke="#fff" stroke-width="7" opacity=".35" fill="none"/>`}).join('');
const conf=(n=44,s=1)=>[...Array(n)].map((_,i)=>{const x=hs(i,1)*1920,y=(hs(i,2)*1200+U*(260+i%5*50))%1200-60;return G(`translate(${x} ${y}) rotate(${i*40+NOW*200}) scale(${s})`,`<rect x="-10" y="-6" width="20" height="12" fill="${['#ff6b57','#ffd23f','#4fb7c5','#7cc043','#fff'][i%5]}"/>`)}).join('');
const star=(x,y,s,rot=0)=>s<=0?'':G(`translate(${x} ${y}) scale(${s}) rotate(${rot})`,P('M0 -46 L9 -9 L46 0 L9 9 L0 46 L-9 9 L-46 0 L-9 -9 Z','#fff',5));
const crack=(x,y,s,k=1)=>G(`translate(${x} ${y}) scale(${s*k} ${s})`,l('M-60 0 l-90 16 l-60 -10 l-80 24 M60 0 l80 20 l70 -12 l90 22 M0 12 l-26 34 l34 26 M-30 6 l-50 40 M40 8 l46 44',8,'#7a4f30'));
const glow=(x,y,r,c,o=.5)=>{const i='g'+(uid++);return `<radialGradient id="${i}"><stop offset="0" stop-color="${c}" stop-opacity="${o}"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient><circle cx="${x}" cy="${y}" r="${r}" fill="url(#${i})"/>`};
const vig=(o=.6)=>`<radialGradient id="vg" cx=".5" cy=".5" r=".72"><stop offset=".45" stop-color="#0b0a20" stop-opacity="0"/><stop offset="1" stop-color="#0b0a20" stop-opacity="${o}"/></radialGradient><rect x="-300" y="-200" width="2520" height="1480" fill="url(#vg)"/>`;
const hill=(c)=>'';
// ---- shots: S(line id, fraction of the line, set, camera [zoom from, zoom to, x, y], draw, options)
const SHOTS=[];const S=(id,k,bg,z,draw,o={})=>SHOTS.push({a:()=>T[id].s+T[id].d*k+(o.o??(k?0:-.1)),bg,z0:z,draw,...o});
const im=document.getElementById('b'),sv=document.getElementById('v');let cur='';
const pre={};window.ready=(async()=>{await document.fonts.load('40px LG');await document.fonts.load('40px BL');SHOTS.sort((a,b)=>a.a()-b.a());await Promise.all([...new Set(SHOTS.map(s=>s.bg))].filter(b=>b[0]!='#').map(k=>{const i=new Image();i.src='bg_'+k+'.png';pre[k]=i;return i.decode()}))})();
const wrap=document.getElementById('w'),fb=document.getElementById('fb');
const JCS=s=>(s.j||[]).map(j=>[at(j[0],j[1]),j[2],j[3],j[4]]);
window.frame=async t=>{uid=0;NOW=t;let n=0;SHOTS.forEach((q,i)=>{if(t>=q.a()-1e-6)n=i});const s=SHOTS[n],nx=SHOTS[n+1],a=s.a(),e=nx?nx.a():DUR;
 if(cur!==s.bg){if(s.bg[0]=='#'){im.style.display='none';wrap.style.background=s.bg}else{im.style.display='';im.src='bg_'+s.bg+'.png';await im.decode();wrap.style.background='#8fc6ea'}cur=s.bg}
 CUT=a;U=t-a;DU=e-a;const q=clamp(U/DU);let [z1,z2,x=0,y=0]=s.z0,z=z1+(z2-z1)*q,fx=960,fy=540,jz=1;for(const j of JCS(s))if(t>=j[0]-1e-6){jz=j[1];fx=j[2];fy=j[3];CUT=j[0]}
 const u=Math.max(0,t-CUT),pz=1+(s.calm?0:.07)*Math.exp(-u*11);jz*=1+(s.calm?0:u*.025);
 let bx=0,wz=1;const D=.1,d=n%2?1:-1;if(s.w&&U<D){const k=1-U/D;bx=d*k*330;wz=1+.36*k}if(nx&&nx.w&&nx.a()-t<D){const k=1-(nx.a()-t)/D,e2=(n+1)%2?1:-1;bx=-e2*k*330;wz=1+.36*k}
 let sx=0,sy=0;if(s.shake){const k=s.shake(t);sx=Math.sin(t*97)*k;sy=Math.cos(t*83)*k}
 fb.setAttribute('stdDeviation',`${Math.abs(bx)*.16} 0`);wrap.style.filter=bx?'url(#wb)':'none';wrap.style.transform=`translate(${bx+sx}px,${sy}px) scale(${wz*(s.shake?1.02:1)})`;
 const Z=z*jz*pz,bz=1.02+(Z-1)*.62,ox=(960-fx)*(jz-1)*.62,oy=(540-fy)*(jz-1)*.62;const lim=(v,m)=>Math.max(-m,Math.min(m,v));
 im.style.transform=`translate(${lim(x*.5+ox,960*(bz-1))}px,${lim(y*.5+oy,540*(bz-1))}px) scale(${bz})`;im.style.filter=(s.blur||jz>1.3)?'blur(6px)':'blur(1.2px)';
 const cx=960+(jz>1.01?fx-960:0),cy=540+(jz>1.01?fy-540:0);
 sv.innerHTML=`<g transform="translate(${960+x} ${540+y}) scale(${Z}) translate(${-cx} ${-cy})">${s.draw(t)}</g>`+(s.top?s.top(t):'');await new Promise(r=>requestAnimationFrame(r))};
window.meta=()=>({cuts:SHOTS.flatMap(s=>[s.a(),...JCS(s).map(j=>j[0])]).sort((a,b)=>a-b),whips:SHOTS.filter(s=>s.w).map(s=>s.a()),n:SHOTS.length});
