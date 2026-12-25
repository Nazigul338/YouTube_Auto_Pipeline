const hs=(i,k)=>{const x=Math.sin(i*127.1+k*311.7)*43758.5453;return x-Math.floor(x)};
const at=(id,k=0)=>T[id].s+T[id].d*k, end=id=>T[id].s+T[id].d;
const talk=(id,t,rest='line',loud)=>{const L=T[id],i=Math.floor((t-L.s)*30);if(i<0||i>=L.env.length)return rest;{let q=0;for(let k=-3;k<=3;k++)q+=(L.env[i+k]||0);NRG=q/7}const v=L.env[i];const j=Math.floor(i/3)%4;return v<.12?(rest=='smile'?'smile':'line'):v<.35?'e':v<.7?(j%2?'a':'o'):(loud?'shout':'a')};
const blink=(t,o=0)=>{const x=(t+o)%2.7;return x<.14?1:0};
let NRG=0,CUT=0;const walk=(t,sp=15)=>{const a=Math.sin(t*sp);return [a*20,-Math.max(0,a)*10,-a*20,-Math.max(0,-a)*10]};
const kick=(t,a=16)=>{const s=Math.sin(t*12);return[s*a,s*8,s*a,-s*8]};
const pop=(x,y,k)=>k<=0||k>=1?'':[0,1,2,3,4,5,6,7].map(i=>{const a=i*PI2/8,r1=40+90*k,r2=70+120*k;return l(`M${x+Math.cos(a)*r1} ${y+Math.sin(a)*r1*.6} L${x+Math.cos(a)*r2} ${y+Math.sin(a)*r2*.6}`,10*(1-k)+2,'#fff')}).join('');const PI2=Math.PI*2;
const puff=(x,y,k,s=1)=>k<=0||k>=1?'':[-1,-.5,.5,1].map(d=>C(x+d*150*s*(.6+k),y-20*k*s*(2-Math.abs(d)),26*s*(1-k*.6),`rgba(255,250,235,${.9*(1-k)})`)).join('');
const lines=(k,o=.8)=>`<g opacity="${o*k}">`+[...Array(26)].map((_,i)=>{const a=i*PI2/26+.1,r=(i%3)*60;return `<path d="M${960+Math.cos(a)*(760+r)} ${540+Math.sin(a)*(470+r)} L${960+Math.cos(a-.018)*1500} ${540+Math.sin(a-.018)*1500} L${960+Math.cos(a+.018)*1500} ${540+Math.sin(a+.018)*1500} Z" fill="#fff"/>`}).join('')+'</g>';
const rope=(x1,y1,x2,y2,sag=0)=>{const d=`M${x1} ${y1} Q${(x1+x2)/2+sag} ${(y1+y2)/2+Math.abs(sag)} ${x2} ${y2}`;return l(d,17)+l(d,9,'#d9a55b')+`<path d="${d}" fill="none" stroke="#a87432" stroke-width="7" stroke-dasharray="3 13"/>`};
const apple=(x,y,s,t)=>G(`translate(${x} ${y}) scale(${s})`,P('M0 -26 Q-14 -40 -34 -34 Q-60 -22 -52 14 Q-42 50 -16 50 Q0 44 16 50 Q42 50 52 14 Q60 -22 34 -34 Q14 -40 0 -26 Z','#c9483a',7)+N('M30 -24 Q50 -14 42 14 Q34 40 18 43 Q36 10 30 -24 Z','#9c2f26')+EL(-18,20,13,9,'#8a5a34',0,.8)+l('M0 -26 Q2 -46 12 -52',7)+P(`M20 -2 Q34 ${-18+Math.sin(t*6)*5} 30 ${-34+Math.sin(t*6)*6} Q40 ${-44+Math.sin(t*6)*6} 46 ${-32+Math.sin(t*6)*6} Q50 -12 34 6 Z`,'#a6d44c',5)+C(38,-34+Math.sin(t*6)*6,3.4,K)+EL(26,3,11,7,'#3a1a14'));
const D={fist:'fist'}; const down=[[-160,590,'relax'],[160,590,'relax']];
const F=(i,x,y,s,p={},rot=0,flip=1)=>put(x,y,s,char(folk(i),{armL:down[0],armR:down[1],...p}),rot,flip);
const SHOTS=[
 // 1 town: a small lie lifts someone
 {a:()=>0,bg:'G',z:t=>[1+.05*t/2.6,0,-10*t],draw(t){const up=back(.95,1.2,t)*190+Math.max(0,t-1.2)*170,wx=20+t*215;return shadow(1240,985,.75,up/500)+shadow(820,975,.72)+shadow(wx,1040,.85)
   +F(0,820,975,.72,{t,yaw:.8,px:14,py:up>40?-14:0,mouth:t>1.05?'o':'smile',big:up>40?1.15:1,brow:up>40?16:0,lid:blink(t)})
   +pop(1240,960,(t-.95)/.3)+F(3,1240,985-up,.76,{t,yaw:-.7,px:-10,mouth:t<.95?(Math.floor(t*12)%2?'a':'grin'):'o',big:t>.98?1.2:1,brow:t>.98?20:0,legs:t>.95?kick(t):0,armL:t>.98?[-240,360+Math.sin(t*16)*40,'open']:[-200,470,'open'],armR:t>.98?[240,360-Math.sin(t*16)*40,'open']:down[1]},t>.95?Math.sin(t*9)*11:0)
   +F(7,wx,1040,.85,{t,yaw:.9,px:14,legs:walk(t),armL:[-120+Math.sin(t*9)*50,565,'fist'],armR:[120+Math.sin(t*9)*50,565,'fist'],mouth:'smile',hy:Math.abs(Math.sin(t*9))*-6})}},
 // 2 the shoes leave the ground
 {a:()=>T.n2.s-.06,bg:'D',z:t=>[1.02+.04*t/2,0,0],draw(t){const u=t-T.n2.s,up=back(.5,.72,u)*170+Math.max(0,u-.72)*110;return shadow(960,905,2.0,up/420)+puff(960,900,(u-.5)/.4,1.8)+put(960,905-up,2.25,char(folk(4),{t,legs:u>.52?[Math.sin(u*16)*7,Math.sin(u*16)*14+14,-Math.sin(u*16)*7,-Math.sin(u*16)*14-14]:0,armL:down[0],armR:down[1]}),0)+(u>.48&&u<.85?l('M610 560 V480 M670 500 V400 M1310 560 V480 M1250 500 V400',12,'#fff'):'')}},
 // 3 fruit seller
 {a:()=>T.s1.s-.12,bg:'B',z:t=>[1.09+.02*(t-T.s1.s),0,E(at('s1',.55),end('s1')+.3,t)*50],draw(t){const k=back(at('s1',.4),at('s1',.5),t)*110+E(at('s1',.85),end('s1')+.36,t)*520,w=Math.sin(t*13);return put(980,1330-k,1.18,char(SELLER,{t,yaw:-.15,mouth:talk('s1',t,'grin',1),lid:blink(t,1),brow:k>50?18:6+w*2,big:k>50?1.12:1,px:k>50?0:-4,py:k>50?14:0,sweat:k>50,ba:k>50?12:0,armL:k>60?[-230,430+w*26,'open']:[-205,520,'open'],armR:[205,390+w*7,'fist'],tilt:Math.sin(t*4)*3,over:apple(214,330+w*7,1.05,t)}),k>60?Math.sin(t*4)*4:0)}},
 // 4 a rope for big liars
 {a:()=>end('s1')+.34,bg:'F',z:t=>[1.0,0,0],draw(t){const b=Math.sin(t*2.2)*16,q=(n,x,y,s,i,p,r)=>'';const x1=1010,y1=560+b,x2=1400,y2=500-b*.8,x3=1660,y3=720+b*.6;
   return shadow(620,1000,.75)+shadow(1010,1010,.7,.7)+shadow(1400,1020,.7,.8)+shadow(1660,1010,.6,.6)
   +rope(640,905,x2-30,y2-60,60)+rope(640,860,x1-20,y1-60,30)+rope(640,945,x3-30,y3-60,70)+`<g>${l('M588 858 Q640 878 676 856 M584 905 Q640 926 680 902 M578 948 Q640 970 684 946',26)}${l('M588 858 Q640 878 676 856 M584 905 Q640 926 680 902 M578 948 Q640 970 684 946',15,'#d9a55b')}</g>`
   +put(x2,y2,.58,char(folk(1),{t,legs:kick(t),mouth:'flat',lid:.5,armL:[-200,560,'open'],armR:[150,300,'fist']}),10+b*.3)
   +put(x3,y3,.52,char(folk(2),{t,legs:kick(t+1),mouth:'wavy',armL:[-220,340,'open'],armR:[220,340,'open'],brow:10}),-8+b*.4)
   +put(x1,y1,.62,char(SELLER,{t,legs:kick(t+2),mouth:'wavy',ba:12,brow:8,px:0,py:10,sweat:1,armL:[-220,470,'open'],armR:[205,390,'fist'],over:apple(214,330,1.05,t)}),-6+b*.3)
   +put(290,1040,.9,char(JUNO,{t,yaw:.7,px:14,py:-14,mouth:'smirk',lid:.2+blink(t),armL:down[0],armR:[150,560,'fist']}))}},
 // 5 mayor
 {a:()=>T.m1.s-.35,bg:'Pc',blur:1,z:t=>[1+.05*(t-T.m1.s),0,0],draw(t){const w=Math.sin(t*10);return put(960,1500,1.4,char(MAYOR,{t,mouth:talk('m1',t,'smile',1),brow:10+w*2,lid:Math.max(.12,blink(t,.6)),armL:[-245,350+w*22,'open'],armR:[110,470,'open'],armsFront:1,tilt:w*1.5}))}},
 {a:()=>at('m1',.42),bg:'P',z:t=>[1.06-.06*E(at('m1',.7),end('m1')+.4,t),0,0],draw(t){const pr=back(at('m1',.55),at('m1',.68),t)*46,go=Math.max(0,t-end('m1')-.12),up=pr+go*go*5200,w=Math.sin(t*10);const sh=go>0&&go<.4?Math.sin(go*90)*9*(1-go/.4):0;
   return G(`translate(${sh} ${-sh})`,(up<900?shadow(960,765,.62,Math.min(1,up/500)):'')+puff(960,770,go/.8,1.5)+(go>0?l(`M900 ${770-up*.25} V${790-up*.6} M960 ${770-up*.2} V${800-up*.5} M1020 ${770-up*.25} V${790-up*.6}`,12*Math.max(0,1-go),'#fff'):'')
   +put(960,765-up,.62,char(MAYOR,{t,mouth:talk('m1',t,go>0?'shout':'smile',1),brow:10+w*2,big:go>0||pr>25?1.15:1,lid:blink(t,.6),ba:go>0?14:0,sweat:pr>20,legs:pr>8?kick(t,10):0,armL:go>0?[-250,560,'open']:[-245,330+w*24,'open'],armR:t<at('m1',.5)?[120,470,'open',1.0]:go>0?[250,560,'open']:[245,330-w*24,'open'],armsFront:1}),go>0?0:w*1.5)
   +[[200,1200,4],[560,1230,1],[960,1215,0],[1350,1235,3],[1720,1205,2]].map(([x,y,i],n)=>{const j=go>0?Math.abs(Math.sin(t*8+n))*22:0;return put(x,y-j,.72,char(folk(i),{t,back:1,armL:go>0?[-215,300,'open']:down[0],armR:go>0?[215,300,'open']:down[1],tilt:go>0?0:Math.sin(t*2+n)*3}))}).join(''))+(go>0?lines(clamp(1-go*1.6),.7):'')}},
 {a:()=>end('m1')+.46,bg:'C',z:t=>[1,0,0],draw(t){const u=t-end('m1')-.46;return lines(1,.75)+put(1050+u*260,1250-u*2300+400*0,.95-u*.75,char(MAYOR,{t,big:1.2,brow:20,ba:14,sweat:1,mouth:'shout',legs:kick(t,22),armL:[-250,300+Math.sin(t*30)*60,'open'],armR:[250,300-Math.sin(t*30)*60,'open']}),u*520)}},
 {a:()=>end('m1')+.92,bg:'P',blur:1,z:t=>[1.02,0,0],draw(t){const u=t-end('m1')-.92,k=back(0,.18,u);return [[380,4],[960,1],[1540,3]].map(([x,i],n)=>put(x,1370-k*40,1.3,char(folk(i),{t,py:-14,px:n?(n>1?-8:0):8,big:1+.2*k,brow:20*k,mouth:'o',armL:down[0],armR:down[1],tilt:(n-1)*-5}))).join('')}},
 // 6 Milo: close
 {a:()=>T.n4.s-.15,bg:'A',blur:1,z:t=>[1+.05*(t-T.n4.s),0,0],draw(t){return put(960,1500,1.75,char(MILO,{t,lid:Math.max(.42,blink(t,.4)),ba:-4,mouth:talk('n4',t,'line'),tilt:Math.sin(t*1.5)*1.5}))}},
 // 7 Milo wide, everybody else floats
 {a:()=>at('n4',.30),bg:'G',z:t=>[1.0+.035*(t-at('n4',.3)),0,0],draw(t){const u=t-at('n4',.3),fl=(i,x,y,s,v,o)=>shadow(x,1000,s,.75)+F(i,x+Math.sin(t+o)*20,y+60-u*v*2.6+Math.sin(t*5+o)*22,s,{t:t+o,legs:kick(t+o),mouth:['grin','smile','o','smirk'][i%4],armL:[-225,350+Math.sin(t*5+o)*50,'open'],armR:[225,350-Math.sin(t*5+o)*50,'open'],px:x<960?8:-8},Math.sin(t*5+o)*15);
   return fl(1,360,760,.55,34,0)+fl(3,1540,690,.55,46,2)+fl(2,620,560,.42,28,4)+fl(4,1290,520,.42,38,1)+shadow(960,1010,.9)+put(960,1010,.9,char(MILO,{t,lid:Math.max(.42,blink(t,.2)),px:u>1&&u<1.7?15:u>1.7&&u<2.3?-15:0,py:u>1&&u<2.3?-10:0,ba:-4,mouth:talk('n4',t,'flat')}))}},
 // 8 medal
 {a:()=>T.n5.s-.2,bg:'P',z:t=>[1.12+.05*(t-T.n5.s),0,20],draw(t){const u=t-T.n5.s,j=n=>Math.abs(Math.sin(t*12+n))*48,cf=[...Array(46)].map((_,i)=>{const x=hs(i,1)*1920,y=(hs(i,2)*1200+u*(260+i%5*50))%1200-60;return G(`translate(${x} ${y}) rotate(${i*40+t*200})`,`<rect x="-9" y="-6" width="18" height="12" fill="${['#ff6b57','#ffd23f','#4fb7c5','#7cc043','#fff'][i%5]}"/>`)}).join('');
   return shadow(960,765,.62)+put(960,765,.62,char(MILO,{t,medal:1,lid:Math.max(.45,blink(t)),ba:-4,brow:-2,mouth:'flat'}))+(u>.5?G(`translate(1010 540) scale(${Math.max(0,Math.sin((u-.5)*3))*1.1}) rotate(${u*60})`,P('M0 -46 L9 -9 L46 0 L9 9 L0 46 L-9 9 L-46 0 L-9 -9 Z','#fff',5)):'')
   +[[200,1200,4],[560,1230,1],[960,1240,0],[1350,1235,3],[1720,1205,2]].map(([x,y,i],n)=>put(x,y-j(n),.72,char(folk(i),{t,back:1,armL:[-200,270+Math.sin(t*12+n)*20,'open'],armR:[200,270-Math.sin(t*12+n)*20,'open']}))).join('')+cf}},
 {a:()=>at('n5',.46),bg:'Pc',blur:1,z:t=>[1+.06*(t-at('n5',.46)),0,0],draw(t){const u=t-at('n5',.46);return put(960,1330,1.45,char(MILO,{t,medal:1,lid:Math.max(.45,blink(t,1.3)),px:u>.7&&u<1.5?14:0,ba:-4,brow:-2,mouth:u>1.2?'smirk':'flat'}))+(u>.25?G(`translate(1010 880) scale(${Math.max(0,Math.sin((u-.25)*2.6))*1.7}) rotate(${u*60})`,P('M0 -46 L9 -9 L46 0 L9 9 L0 46 L-9 9 L-46 0 L-9 -9 Z','#fff',5)):'')+[...Array(40)].map((_,i)=>{const x=hs(i,1)*1920,y=(hs(i,2)*1200+u*(300+i%5*60))%1200-60;return G(`translate(${x} ${y}) rotate(${i*40+t*200})`,`<rect x="-15" y="-9" width="30" height="18" fill="${['#ff6b57','#ffd23f','#4fb7c5','#7cc043','#fff'][i%5]}"/>`)}).join('')}},
 // 9 Juno asks
 {a:()=>T.j1.s-.2,bg:'F',blur:1,z:t=>[1.0+.03*(t-T.j1.s),0,0],draw(t){const p=E(at('j1',.35),at('j1',.5),t);return put(520,1330,1.2,char(MILO,{t,yaw:.75,px:14,py:p*8,lid:Math.max(.42,blink(t)),ba:-4,mouth:'line'}))+put(1370,1330,1.2,char(JUNO,{t,yaw:-.75,px:-12,py:p*18,lid:blink(t,1.1),mouth:talk('j1',t,'line'),tilt:-5*p,ba:6,brow:6,armR:[150,560,'fist'],armL:[lerp(-150,-235,p),lerp(560,455,p),p>.5?'point':'fist']}))}},
 {a:()=>at('j1',.58),bg:'D',z:t=>[1.0+.08*(t-at('j1',.58)),0,-20],draw(t){const u=t-at('j1',.58);return shadow(960,905,2.1)+l('M760 925 l-90 26 l-60 -8 l-80 34 M1180 925 l80 30 l70 -10 l90 30 M960 940 l-20 36 l30 30',7,'#8a5f38')+put(960,900,2.3,char(MILO,{t}))+(u>.2?G(`translate(1258 838) scale(${Math.max(0,Math.sin((u-.2)*6))})`,P('M0 -40 L8 -8 L40 0 L8 8 L0 40 L-8 8 L-40 0 L-8 -8 Z','#fff',5)):'')}},
 // 10 nobody had ever asked
 {a:()=>T.n6.s-.12,bg:'A',blur:1,z:t=>[1.0+.12*(t-T.n6.s)/2,0,0],draw(t){const u=t-T.n6.s;return put(960,1800,2.35,char(MILO,{t,lid:blink(t,2.2)?1:.42-.36*E(.04,.14,u),px:u>.35?(Math.floor(u*6)%2?12:-12):0,ba:4*E(.04,.14,u)-4,big:1+.12*back(.04,.2,u),brow:16*back(.04,.2,u),sweat:u>.25,mouth:u>.3?'wavy':'line'}))}},
 // 11 the lie
 {a:()=>T.n7.s-.15,bg:'F',blur:1,z:t=>[1.0,0,0],draw(t){return put(520,1330,1.2,char(MILO,{t,yaw:.4,px:t<at('n7',.45)?-15:12,lid:Math.max(.1,blink(t,.3)),brow:8,ba:10,sweat:1,mouth:talk('n7',t,t>end('n7')?'grin':'wavy')}))+put(1370,1330,1.2,char(JUNO,{t,yaw:-.75,px:-13,lid:.38,ba:-6,mouth:'flat',tilt:-4,armR:[150,560,'fist'],armL:[-150,560,'fist']}))}},
 {a:()=>end('n7')+.06,bg:'D',z:t=>[1.06,0,-20],draw(t){const u=t-end('n7')-.06,sh=u<.5?Math.sin(u*95)*(4+u*22):0,up=back(.5,.66,u)*120;return shadow(960,905,2.1,up/300)+l('M760 925 l-90 26 l-60 -8 l-80 34 M1180 925 l80 30 l70 -10 l90 30 M960 940 l-20 36 l30 30',7,'#8a5f38')+puff(960,905,(u-.5)/.4,1.9)+put(960+sh,900-up,2.3,char(MILO,{t,legs:u>.5?kick(t,10):0}))+(u>.05&&u<.5?l('M560 760 l-50 -30 M550 830 h-60 M1360 760 l50 -30 M1370 830 h60',12,'#fff'):'')}},
 {a:()=>end('n7')+.88,bg:'G',z:t=>[1.04+.06*(t-end('n7')-.88),0,0],draw(t){const u=t-end('n7')-.88,up=back(0,.22,u)*120+u*u*170+Math.sin(t*9)*9;return shadow(820,1010,.9,up/420)+shadow(1330,1000,.85)+put(820,1010-up,.9,char(MILO,{t,big:1.18,lid:0,brow:20,ba:14,py:14,mouth:'shout',sweat:1,legs:kick(t,9),armL:[-245,350+Math.sin(t*18)*45,'open'],armR:[245,350-Math.sin(t*18)*45,'open']}),Math.sin(t*9)*11)+put(1330,1000,.85,char(JUNO,{t,yaw:-.7,px:-14,py:-14,big:1.12,brow:18,mouth:'o',armL:[-120,300,'open'],armR:down[1]}))+lines(clamp(1-u*1.5),.8)}},
];

const char0=char;char=(o,p={})=>{const n=NRG;NRG=0;const u=Math.max(0,(p.t||0)-CUT);return char0(o,{...p,hy:(p.hy||0)-n*20,tilt:(p.tilt||0)+(n?Math.sin(p.t*13)*n*6:0),sq:(p.sq||1)*(1+.07*Math.exp(-u*9)*Math.cos(u*26))+n*.018})};
// jump cuts inside long shots: [bg shot index] -> [time, zoom, focus x, focus y]
const JC=[];SHOTS.forEach((s,i)=>s.i=i);const by=(id,k)=>at(id,k);
const jump=(k,list)=>{const s=SHOTS.find(k);s.jc=list};
jump(s=>s.a.toString().includes("T.s1.s"),[[()=>by('s1',.5),1.45,960,430]]);
jump(s=>s.a.toString().includes("at('m1',.42)"),[]);
jump(s=>s.a.toString().includes("at('n4',.30)"),[[()=>by('n4',.72),1.75,960,520]]);
jump(s=>s.a.toString().includes("T.j1.s"),[[()=>by('j1',.3),1.4,1370,560]]);
jump(s=>s.a.toString().includes("T.n7.s"),[[()=>by('n7',.3),1.55,1370,560],[()=>by('n7',.55),1.6,520,600]]);
jump(s=>s.a.toString().includes("at('n5',.46)"),[[()=>by('n5',.78),1.4,960,560]]);
const im=document.getElementById('b'),sv=document.getElementById('v');let cur='';const pre={};
window.ready=Promise.all(['A','B','D','F','G','P','Pc'].map(k=>{const i=new Image();i.src='bg_'+k+'.png';pre[k]=i;return i.decode()}));
const wrap=document.getElementById('w'),fb=document.getElementById('fb');
const STARTS=()=>SHOTS.flatMap(s=>[s.a(),...(s.jc||[]).map(j=>j[0]())]);
const WH=[3,5,7,9,11,13];// shots entered with a whip pan
window.frame=async t=>{uid=0;let n=0;SHOTS.forEach((q,i)=>{if(t>=q.a()-1e-6)n=i});const s=SHOTS[n],nx=SHOTS[n+1];if(cur!==s.bg){im.src='bg_'+s.bg+'.png';await im.decode();cur=s.bg}
 let [z,x,y]=s.z(t),fx=960,fy=540,jz=1;CUT=s.a();for(const j of s.jc||[])if(t>=j[0]()-1e-6){jz=j[1];fx=j[2];fy=j[3];CUT=j[0]()}
 const u=Math.max(0,t-CUT),pz=1+.10*Math.exp(-u*11);jz*=1+u*.05;
 let bx=0,wz=1;const D=.1,d=n%2?1:-1;if(WH.includes(n)&&t-s.a()<D){const k=1-(t-s.a())/D;bx=d*k*330;wz=1+.36*k}if(nx&&WH.includes(n+1)&&nx.a()-t<D){const k=1-(nx.a()-t)/D,e=(n+1)%2?1:-1;bx=-e*k*330;wz=1+.36*k}
 fb.setAttribute('stdDeviation',`${Math.abs(bx)*.16} 0`);wrap.style.filter=bx?'url(#wb)':'none';wrap.style.transform=`translate(${bx}px,0) scale(${wz})`;
 const Z=z*jz*pz,bz=1.02+(Z-1)*.62,ox=(960-fx)*(jz-1)*.62,oy=(540-fy)*(jz-1)*.62;const lim=(v,m)=>Math.max(-m,Math.min(m,v));
 im.style.transform=`translate(${lim(x*.5+ox,960*(bz-1))}px,${lim(y*.5+oy,540*(bz-1))}px) scale(${bz})`;im.style.filter=(s.blur||jz>1.3)?'blur(6px)':'blur(1.2px)';wrap.style.background='#8fc6ea';
 sv.innerHTML=`<g transform="translate(${960+x} ${540+y}) scale(${Z}) translate(${-(960+(fx-960)*(jz>1.01?1:0))} ${-(540+(fy-540)*(jz>1.01?1:0))})">${s.draw(t)}</g>`;await new Promise(r=>requestAnimationFrame(r))};
window.meta=()=>({cuts:STARTS().sort((a,b)=>a-b),whips:WH.map(i=>SHOTS[i].a())});
