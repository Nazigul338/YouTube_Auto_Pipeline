// "Chernóbil": five shots. core (the RBMK seen open) · rods (the emergency button) · pripyat (the city that morning)
// · arch (the steel cover sliding over) · wheel (the ferris wheel today). Z is up. Illustrative, not an engineering model.
import {T,makeStage,mix,ss,clamp,surface,rng} from '../kit/base.js';import {makeFall} from '../kit/land.js';
const kitOf=st=>{const mk=(c,o={})=>surface(st,{color:c,rough:o.rough??.85,metal:o.metal??0,key:o.key??('c'+c),side:o.side??T.FrontSide,
   body:o.body??`float g=f3(vW*${(o.f??.35).toFixed(3)});diffuseColor.rgb*=mix(${(1-(o.v??.3)).toFixed(2)},1.18,g);bmp=g*.03;`});
  const put=(g,m,p=[0,0,0],r=[0,0,0],par=st.scene)=>{const o=new T.Mesh(g,m);o.position.set(...p);o.rotation.set(...r);o.castShadow=o.receiveShadow=true;par.add(o);return o};
  const box=(w,d,h,m,p,r,par)=>put(new T.BoxGeometry(w,d,h),m,p,r,par);
  const cyl=(a,b,rad,m,par=st.scene,s=10)=>{const A=new T.Vector3(...a),v=new T.Vector3(...b).sub(A),o=put(new T.CylinderGeometry(rad,rad,v.length(),s),m,[0,0,0],[0,0,0],par);
   o.position.copy(A).addScaledVector(v,.5);o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize());return o};
  const inst=(g,m,list,par=st.scene)=>{const o=new T.InstancedMesh(g,m,list.length),M=new T.Matrix4(),q=new T.Quaternion(),e=new T.Euler();
   list.forEach(([x,y,z,rz=0,s=1,sz=s,sy=s],i)=>{M.compose(new T.Vector3(x,y,z),q.setFromEuler(e.set(0,0,rz)),new T.Vector3(s,sy,sz));o.setMatrixAt(i,M)});o.castShadow=o.receiveShadow=true;o.frustumCulled=false;par.add(o);return o};
  return{mk,put,box,cyl,inst}};
const hall=(st,K)=>{const conc=K.mk('#4b514f',{f:.12,v:.45}),dk=K.mk('#232a2b',{f:.3});K.box(260,260,2,dk,[0,0,-27]);
  for(let i=0;i<8;i++){const a=i/8*6.283;K.box(4,4,70,conc,[Math.cos(a)*62,Math.sin(a)*62,6])}
  const bl=K.mk('#8d8a80',{f:.5,v:.4});const P=[];for(let i=0;i<72;i++){const a=i/72*6.283;for(let k=0;k<3;k++)P.push([Math.cos(a)*(27+k*.2),Math.sin(a)*(27+k*.2),-22+k*8,a,1])}
  K.inst(new T.BoxGeometry(2.6,2.2,7.6),bl,P.filter(([x,y])=>!(y<-6&&x>-22&&x<22)))};
const coreGrid=(st,K,R=rng(5))=>{const gr=K.mk('#3b3b3d',{rough:.6,metal:.25,f:.9,v:.5}),steel=K.mk('#aab2b6',{rough:.34,metal:.8,f:1.6,v:.25}),cap=K.mk('#c9ced0',{rough:.4,metal:.7});
  const B=[],C=[],H=[];for(let i=-8;i<=8;i++)for(let j=-8;j<=8;j++){if(i*i+j*j>68)continue;const x=i*2.5,y=j*2.5,cut=y<-3&&Math.abs(x)<9;const top=cut?-8+Math.max(0,y+20)*.1:6;
    B.push([x,y,(top-20)/2,0,1,(top+20)/26]);H.push([x+1.25,y+1.25,(top-20)/2,0,1,(top+20)/26]);if(!cut)C.push([x+1.25,y+1.25,7])}
  K.inst(new T.BoxGeometry(2.3,2.3,26),gr,B);K.inst(new T.CylinderGeometry(.34,.34,27,10).rotateX(Math.PI/2),steel,H);K.inst(new T.CylinderGeometry(.75,.75,1.6,12).rotateX(Math.PI/2),cap,C);return{steel,cap,gr}};
const glow=(st,c,k,p,d=90)=>{const l=new T.PointLight(c,k,d,1.7);l.position.set(...p);st.scene.add(l);return l};
const indoor={sun:[.45,-.62,.66],zenith:'#070b10',horizon:'#10171c',glow:'#1d3a4a',cloud:-1.2,haze:.0012,sunColor:'#cfe2ee',sunPower:2.6,fillSky:'#6f93a8',fillGround:'#2a2620',fillPower:1.1,exposure:1.1,shadow:48};
export const shots={
 turbine:{mood:{...indoor,exposure:1.15,fillPower:1.5},
  build(st){const K=kitOf(st);K.box(300,200,2,K.mk('#3a4143',{f:.2,v:.4}),[0,0,-1]);K.box(300,3,60,K.mk('#566064',{f:.1}),[0,46,30]);for(let x=-90;x<=90;x+=30)K.box(3,3,60,K.mk('#2b3133'),[x,42,30]);
   const steel=K.mk('#c3ccd2',{rough:.3,metal:.85,f:1.4}),casing=K.mk('#3f7f6f',{rough:.45,metal:.35,f:.8}),dk=K.mk('#22272a'),yel=K.mk('#d8a52a');
   const lay=(a,b,r,m,par)=>K.cyl(a,b,r,m,par,32);lay([-34,0,9],[-18,0,9],6.5,casing);lay([22,0,9],[40,0,9],5.5,casing);for(const x of[-34,-18,22,40])lay([x-1,0,9],[x+1,0,9],7.4,dk);
   const rot=new T.Group();rot.position.set(0,0,9);st.scene.add(rot);lay([-18,0,0],[22,0,0],1.1,steel,rot);
   for(let k=0;k<7;k++){const x=-13+k*5,r=3.4+k*.45;lay([x-.4,0,0],[x+.4,0,0],1.9,steel,rot);for(let i=0;i<26;i++){const a=i/26*6.283;K.box(.35,.75,r,steel,[x,-Math.sin(a)*(r/2+1.4),Math.cos(a)*(r/2+1.4)],[a,0,.45],rot)}}
   for(const x of[-28,-8,12,32]){K.box(5,12,6,dk,[x,0,3]);K.box(8,16,1,yel,[x,0,.6])}for(let x=-40;x<=44;x+=6){K.box(.3,.3,4,yel,[x,-13,2])}K.box(86,.3,.3,yel,[2,-13,4]);
   const l=glow(st,'#ffd9a0',1400,[-10,-24,26]),l2=glow(st,'#5fc3ff',900,[24,18,14]);
   return(t,D)=>{const e=ss(0,1,t/D);rot.rotation.x=14*t-.55*t*t;st.lightAt([0,0,8]);st.aim([mix(-44,8,e),mix(-44,-36,e),mix(26,20,e)],[mix(-8,8,e),0,8],st.tall?54:40,0)}}},
 blast:{mood:{sun:[-.4,-.7,.3],zenith:'#04060c',horizon:'#121a2b',glow:'#2a3350',cloud:.35,haze:.0012,sunColor:'#8aa4d8',sunPower:1.3,fillSky:'#40598a',fillGround:'#20160f',fillPower:1.0,exposure:1.05,shadow:90},
  build(st){const K=kitOf(st),R=rng(9);K.box(1200,1200,2,K.mk('#2a2d28',{f:.06,v:.4}),[0,0,-1]);const conc=K.mk('#8d8c86',{f:.25,v:.45}),dk=K.mk('#3a3c40',{f:.4}),red=K.mk('#b9402f'),white=K.mk('#d8d4ca');
   K.box(44,4,30,conc,[0,-20,15]);K.box(44,4,30,conc,[0,20,15]);K.box(4,44,30,conc,[-22,0,15]);K.box(4,44,30,conc,[22,0,15]);K.box(120,30,16,conc,[-86,6,8]);K.box(60,34,22,dk,[64,8,11]);for(let i=0;i<12;i++)K.cyl([36,24,i*7],[36,24,i*7+7],2.8,i%2?white:red);
   const lid=new T.Group();st.scene.add(lid);K.cyl([0,0,-1.5],[0,0,1.5],17,dk,lid,40);for(let i=0;i<60;i++){const a=R()*6.283,r=R()*15;K.cyl([Math.cos(a)*r,Math.sin(a)*r,1],[Math.cos(a)*r,Math.sin(a)*r,4+R()*3],.35,conc,lid,6)}
   const bits=Array.from({length:110},(_,i)=>{const m=i%3?dk:new T.MeshBasicMaterial({color:i%2?'#ff8a2a':'#ffd27a'}),o=K.box(.6+R()*2.4,.6+R()*2,.6+R()*2,m,[0,0,0]);return[o,(R()-.5)*34,(R()-.5)*34,22+R()*40,R()*6,R()*.5]});
   const tex=(()=>{const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d'),g=x.createRadialGradient(32,32,2,32,32,31);g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=g;x.fillRect(0,0,64,64);return new T.CanvasTexture(c)})();
   const puff=(c,add)=>{const o=new T.Sprite(new T.SpriteMaterial({map:tex,color:c,transparent:true,depthWrite:false,blending:add?T.AdditiveBlending:T.NormalBlending}));st.scene.add(o);return o};
   const fire=Array.from({length:44},(_,i)=>[puff(['#ff6a14','#ffb22e','#ffe39a'][i%3],true),(R()-.5)*26,(R()-.5)*26,R(),R()]),smoke=Array.from({length:46},()=>[puff('#2a2a30',false),(R()-.5)*24,(R()-.5)*24,R(),R()]);
   const l=glow(st,'#ff8a35',0,[0,0,40],260);
   return(t,D)=>{const t0=1.1,q=Math.max(0,t-t0),b=ss(0,.5,q);lid.position.set(q*3,0,29+Math.min(q,2.2)*17-Math.max(0,q-2.2)**2*3);lid.rotation.y=Math.min(q,3)*.45;
    bits.forEach(([o,vx,vy,vz,a,dl])=>{const s=Math.max(0,q-dl);o.visible=s>0;o.position.set(vx*s,vy*s,Math.max(.5,29+vz*s-6*s*s));o.rotation.set(a+s*3,a*2+s*2,a)});
    fire.forEach(([o,x,y,p,h])=>{const f=(q*.5+p)%1;o.position.set(x*(1+f),y*(1+f),30+f*(18+30*h));const s=(8+22*f)*b;o.scale.set(s,s,1);o.material.opacity=b*(1-f)*.9+(t<t0?0:0)});
    smoke.forEach(([o,x,y,p,h])=>{const f=(Math.max(0,q-.6)*.22+p)%1,v=ss(.6,2.5,q);o.position.set(x*(1+2*f)+f*26,y*(1+2*f),38+f*(70+30*h));const s=(14+40*f)*v;o.scale.set(s,s,1);o.material.opacity=v*.6*(1-f)});
    l.intensity=b*(9000+1800*Math.sin(t*19));const e=ss(0,1,t/D),sh=q>0&&q<1.2?(1.2-q)*1.3*Math.sin(t*47):0;st.lightAt([0,0,20]);st.aim([mix(96,128,e)+sh,mix(-132,-176,e),mix(52,66,e)+sh],[0,0,mix(30,46,e)],st.tall?56:42,sh*.004)}}},
 buses:{mood:{sun:[.3,-.6,.6],zenith:'#5d93c6',horizon:'#e3e6df',glow:'#ffe6b8',cloud:.5,haze:.0007,sunColor:'#fff0d4',sunPower:3.7,fillSky:'#bcd6ef',fillGround:'#5a6a4a',fillPower:1.5,exposure:1.0,shadow:100},
  build(st){const K=kitOf(st),R=rng(31);K.box(1600,1600,2,K.mk('#6f8a52',{f:.06,v:.45}),[0,0,-1]);K.box(16,900,.2,K.mk('#8f8d86',{f:.2}),[0,200,.1]);
   const wall=['#ddd8cc','#cfd3d6','#e6ddc4'].map(c=>K.mk(c)),win=K.mk('#2b3a4e');for(const s of[-1,1])for(let j=0;j<6;j++){const y=-30+j*62,h=24+R()*14;K.box(14,46,h,wall[j%3],[s*32,y,h/2]);for(let a=0;a<7;a++)for(let b=0;b<Math.floor(h/4)-1;b++)K.box(.4,3,2,win,[s*24.9,y-19+a*6.4,4+b*4])}
   const leaf=K.mk('#547a34',{f:1.3,v:.55});for(let i=0;i<60;i++){const s=i%2?1:-1;K.put(new T.IcosahedronGeometry(2.4,1),leaf,[s*(13+R()*6),-60+R()*420,3])}
   const yel=K.mk('#e0b02a',{f:1.2,v:.3}),cream=K.mk('#efe7cf'),glass=K.mk('#33475c',{rough:.3,metal:.4}),tyre=K.mk('#16181a');
   const bus=()=>{const g=new T.Group();st.scene.add(g);K.box(4.6,13,2.2,yel,[0,0,2.2],[0,0,0],g);K.box(4.4,12.6,1.7,glass,[0,0,4.1],[0,0,0],g);for(let k=-6;k<=6;k+=2.4)K.box(4.5,.3,1.7,cream,[0,k,4.1],[0,0,0],g);K.box(4.6,13,.6,cream,[0,0,5.2],[0,0,0],g);
    for(const x of[-2.2,2.2])for(const y of[-4.2,4.2])K.cyl([x-.4,y,1],[x+.4,y,1],1,tyre,g,14);return g};
   const B=Array.from({length:14},(_,i)=>[bus(),-70+i*19]);const ppl=['#a0402f','#2f5a80','#d8c9a0','#3a3a3a'].map(c=>K.mk(c)),head=K.mk('#d9a57c'),P=[];
   for(let i=0;i<44;i++){const g=new T.Group();st.scene.add(g);K.cyl([0,0,0],[0,0,1.2],.3,ppl[3],g);K.cyl([0,0,1.1],[0,0,2.3],.45,ppl[i%4],g);K.put(new T.SphereGeometry(.38,10,8),head,[0,0,2.7],[0,0,0],g);if(i%3===0)K.box(.6,.9,.7,ppl[0],[.6,0,1],[0,0,0],g);P.push([g,-12+R()*4,-40+R()*170])}
   return(t,D)=>{const e=ss(0,1,t/D);B.forEach(([g,y])=>g.position.set(3.6,y+5.5*t,0));P.forEach(([g,x,y],i)=>g.position.set(x,y+.6*t*((i%2)?1:-1),0));st.lightAt([0,30,0]);st.aim([mix(-19,-13,e),mix(-70,-32,e),mix(34,13,e)],[mix(2,4,e),mix(10,40,e),3],st.tall?54:42,0)}}},
 sarcophagus:{mood:{sun:[.5,-.5,.35],zenith:'#6a7f9a',horizon:'#d6c8b0',glow:'#ffc078',cloud:.7,haze:.001,sunColor:'#ffdcab',sunPower:3.2,fillSky:'#aab6cc',fillGround:'#5c5444',fillPower:1.4,exposure:1.0,shadow:100},
  build(st){const K=kitOf(st),R=rng(17);K.box(1400,1400,2,K.mk('#857c68',{f:.05,v:.45}),[0,0,-1]);const conc=K.mk('#8f8e88',{f:.25,v:.45}),steel=K.mk('#565c63',{rough:.5,metal:.6,f:1}),yel=K.mk('#d8a52a'),red=K.mk('#b9402f'),white=K.mk('#e3dfd4'),man=K.mk('#e8e3d0'),dg=K.mk('#3a4038');
   K.box(48,42,24,conc,[0,0,12]);K.box(36,36,6,K.mk('#2e2f31',{f:.5,v:.7}),[0,0,26]);for(let i=0;i<150;i++)K.box(.6+R()*3,.6+R()*4,.4+R(),conc,[-20+R()*40,-18+R()*36,29+R()*3],[R(),R(),R()*6]);
   const P=[];for(let j=0;j<4;j++)for(let i=0;i<8;i++)P.push([K.box(6.4,44,1.6,i%2?steel:conc,[0,0,0]),-22+i*6.3,30+j*3.4,(j*8+i)/32]);
   for(const s of[-1,1]){const x=s*52,y=26;for(const d of[-1.6,1.6])K.cyl([x+d,y,0],[x+d,y,62],.5,yel);for(let z=0;z<60;z+=5){K.cyl([x-1.6,y,z],[x+1.6,y,z+5],.22,yel);K.cyl([x-1.6,y,z+5],[x+1.6,y,z+5],.22,yel)}K.cyl([x,y,62],[x-s*44,-2,58],.7,yel);K.cyl([x,y,62],[x+s*12,y+6,60],.9,yel);K.cyl([x-s*34,4.4,58.5],[x-s*34,4.4,44],.12,dg)}
   for(let i=0;i<10;i++)K.cyl([34,18,24+i*7],[34,18,31+i*7],2.6,i%2?white:red);for(let i=0;i<40;i++){const x=-60+R()*120,y=-55+R()*24;K.cyl([x,y,0],[x,y,1.6],.5,dg);K.cyl([x,y,1.5],[x,y,3],.7,man)}
   return(t,D)=>{const e=ss(0,1,t/D);P.forEach(([o,x,z,k])=>{const p=ss(k*.75,k*.75+.22,t/D);o.position.set(x,0,z+(1-p)*40);o.visible=p>0});st.lightAt([0,0,20]);st.aim([mix(96,40,e),mix(-112,-128,e),mix(44,62,e)],[0,0,mix(24,32,e)],st.tall?54:42,0)}}},
 forest:{mood:{sun:[-.7,-.4,.35],zenith:'#557ea6',horizon:'#d9d2bd',glow:'#ffcf8a',cloud:.55,haze:.0022,sunColor:'#ffe0b0',sunPower:3.6,fillSky:'#b4c4da',fillGround:'#47522f',fillPower:1.5,exposure:1.04,shadow:70},
  build(st){const K=kitOf(st),R=rng(41);K.box(1400,1400,2,K.mk('#667a3e',{f:.1,v:.6}),[0,0,-1]);const conc=K.mk('#b9b4a6',{f:.3,v:.6}),dk=K.mk('#232a30'),leaf=['#4f7030','#6d8a3a','#8d8a34','#3f6030'].map(c=>K.mk(c,{f:1.2,v:.6})),trunk=K.mk('#4e3d2c');
   for(const[x,y,h]of[[-30,24,30],[4,40,38],[36,30,26],[-44,70,34],[40,78,30]]){K.box(24,12,h,conc,[x,y,h/2]);for(let a=0;a<5;a++)for(let b=0;b<Math.floor(h/4.5);b++)K.box(2.2,.4,2.4,dk,[x-9+a*4.5,y-6.1,3+b*4.3]);for(let i=0;i<7;i++)K.put(new T.IcosahedronGeometry(1.4+R()*1.8,1),leaf[i%4],[x-12+R()*24,y-6.8,R()*5])}
   const L=[[],[],[],[]],S=[];for(let i=0;i<420;i++){const x=(R()-.5)*220,y=-30+R()*170;if(Math.abs(x)<22&&y<20)continue;const s=.7+R()*1.1;L[i%4].push([x,y,3.6*s,R()*6,s]);S.push([x,y,1.2*s,0,s])}L.forEach((a,i)=>K.inst(new T.IcosahedronGeometry(2.6,1),leaf[i],a));K.inst(new T.CylinderGeometry(.3,.45,3,6).rotateX(Math.PI/2),trunk,S);
   const grass=K.mk('#98a050',{side:T.DoubleSide}),G=[];for(let i=0;i<3000;i++)G.push([(R()-.5)*80,-40+R()*70,.5,R()*6,.4+R()]);K.inst(new T.ConeGeometry(.2,1.6,4).rotateX(Math.PI/2),grass,G);
   const hide=K.mk('#8a5a34',{f:2}),pale=K.mk('#d8c4a0'),horn=K.mk('#5a4630');
   const deer=()=>{const g=new T.Group();st.scene.add(g);K.put(new T.SphereGeometry(1,16,12),hide,[0,0,2.6],[0,0,0],g).scale.set(1.9,.8,.95);const legs=[[-1.2,-.45],[-1.2,.45],[1.2,-.45],[1.2,.45]].map(([x,y])=>K.cyl([x,y,2.3],[x,y,0],.16,hide,g,6));
    K.cyl([1.4,0,2.9],[2.4,0,4.3],.34,hide,g,8);K.put(new T.SphereGeometry(.5,12,10),hide,[2.7,0,4.45],[0,0,0],g).scale.set(1.4,.8,.8);for(const s of[-.3,.3]){K.cyl([2.5,s,4.8],[2.1,s*3,6.2],.08,horn,g,5);K.cyl([2.3,s*2,5.5],[2.9,s*2.6,6.1],.07,horn,g,5)}K.put(new T.SphereGeometry(.4,8,8),pale,[-1.9,0,2.9],[0,0,0],g);return g};
   const D1=[[deer(),-16,-6,1.3],[deer(),-23,-12,1.1],[deer(),-9,2,.8]];const fall=makeFall(st,{n:300,box:[50,50,30],speed:[1.2,.3,-.8],size:.2,opacity:.8,color:'#d9a43a'});
   return(t,D)=>{const e=ss(0,1,t/D);D1.forEach(([g,x,y,v],i)=>{g.position.set(x+v*t,y,Math.abs(Math.sin(t*3+i))*.12)});fall(t);st.lightAt([0,10,0]);st.aim([mix(8,-4,e),mix(-48,-34,e),mix(12,6,e)],[mix(-8,-2,e),10,mix(7,9,e)],st.tall?56:46,0)}}},
 core:{mood:indoor,
  build(st){const K=kitOf(st);hall(st,K);coreGrid(st,K);const water=glow(st,'#2fa8ff',1500,[0,-14,-6]),top=glow(st,'#ffe2b8',1800,[-18,-30,26]);
   const rod=K.mk('#d5dade',{rough:.3,metal:.85});for(const[x,y]of[[-6.25,1.25],[-1.25,3.75],[3.75,1.25],[8.75,6.25],[-8.75,8.75],[1.25,11.25]]){K.cyl([x,y,8],[x,y,20],.3,rod);K.box(1.4,1.4,1.2,rod,[x,y,20.4])}
   return(t,D)=>{const e=ss(0,1,t/D),a=mix(-2.05,-1.35,e),d=mix(70,54,e);water.intensity=1500*(1+.12*Math.sin(t*5));st.lightAt([0,0,0]);st.aim([Math.cos(a)*d,Math.sin(a)*d,mix(38,27,e)],[0,0,-3],st.tall?56:42,0)}}},
 rods:{mood:{...indoor,exposure:1.0,fillPower:.9},
  build(st){const K=kitOf(st);hall(st,K);const gr=K.mk('#34363a',{rough:.55,metal:.3,f:1.1,v:.5}),steel=K.mk('#c4ccd0',{rough:.28,metal:.85,f:2}),tip=K.mk('#141414',{rough:.5,metal:.2,f:3});
   const hot=new T.MeshBasicMaterial({color:'#ff6a1a',transparent:true,opacity:.45,blending:T.AdditiveBlending,depthWrite:false}),hot2=new T.MeshBasicMaterial({color:'#ffd27a'});
   for(let i=-4;i<=4;i++)for(let j=0;j<=4;j++){const x=i*5,y=j*5+2;K.box(3.2,3.2,26,gr,[x,y,-13])}
   const X=[-12.5,-7.5,-2.5,2.5,7.5,12.5],rods=X.map((x,i)=>{const g=new T.Group();st.scene.add(g);K.cyl([x,-2,8],[x,-2,34],.75,steel,g,16);K.cyl([x,-2,7.4],[x,-2,8],.95,steel,g,16);K.cyl([x,-2,1.5],[x,-2,7.4],.72,tip,g,16);K.box(2.4,2,1.6,steel,[x,-2,34.6],[0,0,0],g);return g});
   const bars=X.concat([-17.5,17.5]).map(x=>{const m=K.put(new T.CylinderGeometry(.25,.9,1,10).rotateX(Math.PI/2),hot,[x+2.5,-1,-22]);m.castShadow=false;return m});
   const core=K.put(new T.BoxGeometry(46,2,3),hot2,[0,3,-24]);core.castShadow=false;const l=glow(st,'#ff6a1a',600,[0,-9,-18],70),l2=glow(st,'#9fd8ff',900,[-24,-26,20]);
   return(t,D)=>{const u=t/D,e=ss(0,1,u),p=ss(.42,.95,u);rods.forEach((g,i)=>g.position.z=-mix(0,17,ss(.08+i*.015,.95,u)));
    bars.forEach((m,i)=>{const h=1+p*(15+5*Math.sin(t*13+i*2.1));m.scale.z=h;m.position.z=-24+h/2});l.intensity=500+6500*p*p*(1+.15*Math.sin(t*27));core.scale.z=1+p*1.6;
    st.lightAt([0,0,0]);st.aim([mix(-24,-8,e),mix(-56,-38,e),mix(13,0,e)],[mix(0,1,e),0,mix(5,-9,e)],st.tall?52:40,p*.012*Math.sin(t*41))}}},
 pripyat:{mood:{sun:[.55,-.6,.5],zenith:'#4f8ac2',horizon:'#dbe6e4',glow:'#ffe2b0',cloud:.45,haze:.0005,sunColor:'#ffeccb',sunPower:3.9,fillSky:'#bcd6ef',fillGround:'#5a6a4a',fillPower:1.5,exposure:1.02,shadow:120},
  build(st){const K=kitOf(st),R=rng(11);K.box(1800,1800,2,K.mk('#6f8a52',{f:.06,v:.45}),[0,0,-1]);const road=K.mk('#8f8d86',{f:.2});K.box(14,900,.2,road,[-6,100,.1]);K.box(900,12,.2,road,[0,38,.12]);
   const walls=['#ddd8cc','#cfd3d6','#e6ddc4','#d9c9b6'].map(c=>K.mk(c,{key:'w'+c,body:`float n=f3(vW*.4);diffuseColor.rgb*=mix(.85,1.08,n);vec2 q=vec2(vO.x+vO.y,vO.z);vec2 f=fract(q/vec2(3.2,3.4));float win=step(.22,f.x)*step(f.x,.72)*step(.3,f.y)*step(f.y,.8)*step(abs(vO.z),.0+1e4);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.16,.22,.30),win*.85);`})),roof=K.mk('#7b776f');
   for(const[x,y,w,d,h]of[[-60,8,44,13,28],[-70,70,13,48,34],[-52,130,50,13,30],[40,90,14,52,40],[78,20,48,13,26],[70,150,52,13,32],[-120,30,13,56,26],[130,90,13,50,30],[-20,190,60,13,36],[30,250,13,52,28],[-110,180,46,13,30],[150,200,48,13,26],[-160,120,13,48,34]]){K.box(w,d,h,walls[(R()*4)|0],[x,y,h/2]);K.box(w+1,d+1,1.2,roof,[x,y,h+.6])}
   const trunk=K.mk('#5a4632'),leaf=['#4f7a34','#628c3c','#3f6a30'].map(c=>K.mk(c,{f:1.3,v:.55}));const T1=[[],[],[]],S=[];
   for(let i=0;i<1500;i++){const x=(R()-.5)*420,y=-90+R()*420;if(Math.abs(x+6)<10||Math.abs(y-38)<9||(Math.abs(x-10)<22&&Math.abs(y-10)<22))continue;const s=.7+R()*.9;T1[i%3].push([x,y,3.6*s,R()*6,s]);S.push([x,y,1.2*s,0,s])}
   T1.forEach((L,i)=>K.inst(new T.IcosahedronGeometry(2.6,1),leaf[i],L));K.inst(new T.CylinderGeometry(.3,.45,3,6).rotateX(Math.PI/2),trunk,S);
   // distant plant with its striped chimney
   const pw=K.mk('#c9c7c0'),red=K.mk('#b9402f'),white=K.mk('#e8e4da');K.box(150,60,40,pw,[120,620,20]);K.box(60,50,62,pw,[60,610,31]);for(let i=0;i<10;i++)K.cyl([60,610,62+i*9],[60,610,71+i*9],5,i%2?white:red);
   const w=wheelOf(st,K,[10,10,0],19);const ppl=K.mk('#33404f'),pc=['#a0402f','#2f5a80','#d8c9a0','#3a3a3a'].map(c=>K.mk(c)),head=K.mk('#d9a57c'),walk=[];
   for(let i=0;i<26;i++){const g=new T.Group();st.scene.add(g);K.cyl([0,0,0],[0,0,1.5],.34,ppl,g);K.cyl([0,0,1.4],[0,0,2.7],.5,pc[i%4],g);K.put(new T.SphereGeometry(.42,10,8),head,[0,0,3.1],[0,0,0],g);walk.push([g,-12+R()*13,-30+R()*130,(R()<.5?-1:1)*(1+R())])}
   return(t,D)=>{const e=ss(0,1,t/D);walk.forEach(([g,x,y,v])=>g.position.set(x,y+v*t,.2));w(t*.0);st.lightAt([0,40,0]);st.aim([mix(78,46,e),mix(-120,-82,e),mix(70,40,e)],[mix(-8,4,e),mix(70,40,e),mix(8,14,e)],st.tall?54:42,0)}}},
 arch:{mood:{sun:[-.5,-.66,.42],zenith:'#3d6c9e',horizon:'#cdd6da',glow:'#ffd9a0',cloud:.6,haze:.00045,sunColor:'#ffe6c2',sunPower:3.8,fillSky:'#b4cbe4',fillGround:'#5c5a4c',fillPower:1.4,exposure:1.0,shadow:130},
  build(st){const K=kitOf(st),R=rng(3);K.box(1800,1800,2,K.mk('#8c8672',{f:.05,v:.4}),[0,0,-1]);const conc=K.mk('#8f9092',{f:.25,v:.45}),dk=K.mk('#4c4f54',{f:.4}),red=K.mk('#b9402f'),white=K.mk('#e8e4da');
   // the old cover and the reactor building (under the final position, x = 0)
   K.box(46,40,30,conc,[0,0,15]);K.box(30,42,12,dk,[-6,0,36]);for(let i=0;i<9;i++)K.box(2,44,7+R()*9,conc,[-20+i*5,0,44+R()*3]);K.box(40,30,18,conc,[46,4,9]);for(let i=0;i<10;i++)K.cyl([34,14,18+i*7],[34,14,25+i*7],2.6,i%2?white:red);
   const rail=K.mk('#55585c',{metal:.6,rough:.5});for(const y of[-66,66])K.box(330,5,1.4,rail,[70,y,.7]);
   const skin=K.mk('#cfd5da',{rough:.38,metal:.55,side:T.DoubleSide,f:.12,v:.16,key:'skin'}),rib=K.mk('#7d868e',{rough:.45,metal:.7});const g=new T.Group();st.scene.add(g);
   const Ry=66,Rz=58,pt=(a,x,k=1)=>[x,Math.cos(a)*Ry*k,Math.sin(a)*Rz*k];const N=30;
   for(let i=0;i<N;i++){const a=i/N*Math.PI,b=(i+1)/N*Math.PI,m=(a+b)/2,p=pt(m,0),len=Math.hypot(pt(b,0)[1]-pt(a,0)[1],pt(b,0)[2]-pt(a,0)[2]);K.box(84,len+.35,1,skin,p,[Math.atan2(pt(b,0)[2]-pt(a,0)[2],pt(b,0)[1]-pt(a,0)[1]),0,0],g)}
   for(let x=-42;x<=42;x+=14)for(let i=0;i<N;i++){K.cyl(pt(i/N*Math.PI,x,1.025),pt((i+1)/N*Math.PI,x,1.025),.55,rib,g,6);K.cyl(pt(i/N*Math.PI,x,.93),pt((i+1)/N*Math.PI,x,.93),.35,rib,g,6);K.cyl(pt(i/N*Math.PI,x,.93),pt((i+.5)/N*Math.PI,x,1.025),.22,rib,g,5)}
   const leaf=K.mk('#56723a',{f:1.2,v:.55}),F=[];for(let i=0;i<2600;i++){const x=(R()-.5)*900,y=(R()-.5)*900;if(Math.abs(y)<120&&x>-90&&x<260)continue;F.push([x,y,4,R()*6,1+R()*1.4])}K.inst(new T.IcosahedronGeometry(2.6,1),leaf,F);
   const man=K.mk('#e0a13a'),dg=K.mk('#2d333a');for(let i=0;i<14;i++){const x=55+R()*90,y=-85+R()*30;K.cyl([x,y,0],[x,y,2],.6,dg);K.cyl([x,y,2],[x,y,3.6],.8,man)}
   return(t,D)=>{const u=t/D,e=ss(0,1,u);g.position.x=mix(128,0,ss(0,.94,u));st.lightAt([30,0,20]);st.aim([mix(190,150,e),mix(-215,-185,e),mix(62,92,e)],[mix(38,6,e),0,24],st.tall?54:40,0)}}},
 wheel:{mood:{sun:[-.9,.32,.16],zenith:'#44587a',horizon:'#e0b183',glow:'#ff9a48',cloud:.6,haze:.0026,sunColor:'#ffc088',sunPower:3.6,fillSky:'#a9a0b4',fillGround:'#4a5038',fillPower:1.5,exposure:1.06,shadow:60},
  build(st){const K=kitOf(st),R=rng(23);K.box(1600,1600,2,K.mk('#71764a',{f:.12,v:.6}),[0,0,-1]);K.box(70,70,.3,K.mk('#98948a',{f:.3,v:.5}),[0,0,.1]);
   const leaf=['#5c7a30','#7b8c38','#a08a36','#486a2c'].map(c=>K.mk(c,{f:1.2,v:.6})),trunk=K.mk('#4e3d2c'),T1=[[],[],[],[]],S=[];
   for(let i=0;i<900;i++){const a=R()*6.283,r=36+R()*170,x=Math.cos(a)*r,y=Math.sin(a)*r;if(y<-20&&Math.abs(x)<34)continue;const s=.8+R()*1.3;T1[i%4].push([x,y,3.6*s,R()*6,s]);S.push([x,y,1.2*s,0,s])}
   T1.forEach((L,i)=>K.inst(new T.IcosahedronGeometry(2.6,1),leaf[i],L));K.inst(new T.CylinderGeometry(.3,.45,3,6).rotateX(Math.PI/2),trunk,S);
   const grass=K.mk('#8a9446',{side:T.DoubleSide}),G=[];for(let i=0;i<2600;i++)G.push([(R()-.5)*90,(R()-.5)*90,.6,R()*6,.5+R()]);K.inst(new T.ConeGeometry(.22,1.6,4).rotateX(Math.PI/2),grass,G);
   const w=wheelOf(st,K,[0,0,0],24),fall=makeFall(st,{n:500,box:[50,50,40],speed:[1.6,.4,-1.4],size:.22,opacity:.8,color:'#d9a43a'});
   return(t,D)=>{const e=ss(0,1,t/D);w(.012*Math.sin(t*.9));fall(t);st.lightAt([0,0,20]);st.aim([mix(30,12,e),mix(-52,-84,e),mix(6,17,e)],[mix(3,0,e),0,mix(26,24,e)],st.tall?60:46,0)}}},
};
// the yellow ferris wheel; returns update(angle)
function wheelOf(st,K,[x,y,z],r){const steel=K.mk('#5c5f5c',{metal:.6,rough:.55,f:2,v:.5}),rust=K.mk('#8a5430',{metal:.3,f:1.8,v:.6}),yel=K.mk('#e0b02a',{f:1.4,v:.45}),hub=[x,y,z+r+5];
  for(const s of[-1,1]){K.cyl([x-r*.55,y+s*3,z],[hub[0],y+s*3,hub[2]],.5,steel);K.cyl([x+r*.55,y+s*3,z],[hub[0],y+s*3,hub[2]],.5,steel)}K.cyl([x,y-3.6,hub[2]],[x,y+3.6,hub[2]],1,rust);
  const g=new T.Group();g.position.set(...hub);st.scene.add(g);const N=18,p=(i,k=1,yy=0)=>[Math.cos(i/N*6.283)*r*k,yy,Math.sin(i/N*6.283)*r*k],cabs=[];
  for(let i=0;i<N;i++){for(const s of[-1.3,1.3]){K.cyl(p(i,1,s),p(i+1,1,s),.24,rust,g,6);K.cyl(p(i,.72,s),p(i+1,.72,s),.16,steel,g,6);K.cyl([0,s,0],p(i,1,s),.14,steel,g,5)}K.cyl(p(i,1,-1.3),p(i,1,1.3),.18,steel,g,6);
   const c=new T.Group();c.position.set(...p(i));g.add(c);K.cyl([0,0,0],[0,0,-1.4],.12,steel,c,5);K.put(new T.ConeGeometry(2,1,8).rotateX(Math.PI/2),yel,[0,0,-1.8],[0,0,0],c);K.put(new T.CylinderGeometry(1.7,1.4,1.5,8,1,true).rotateX(Math.PI/2),yel,[0,0,-4],[0,0,0],c);
   K.put(new T.CircleGeometry(1.4,8),rust,[0,0,-4.75],[0,0,0],c);for(let k=0;k<4;k++){const a=k*1.571+.785;K.cyl([Math.cos(a)*1.55,Math.sin(a)*1.55,-4],[Math.cos(a)*1.7,Math.sin(a)*1.7,-2],.08,steel,c,4)}cabs.push(c)}
  return a=>{g.rotation.y=a;cabs.forEach(c=>c.rotation.y=-a)};}
