// Early 16th-century Iberian merchant ship (nao): three masts, square main sails, lateen mizzen, high castles.
// A plain cargo/exploration vessel: no armament is modelled.
import {T,surface,rng,clamp,ss,mix} from './base.js';
const L=26; // hull length, metres; x forward, z up, waterline z=0
const beam=u=>{const s=u<.5?Math.pow(Math.sin(Math.PI*clamp(u*.86+.10)),.62):Math.pow(clamp(1-Math.pow((u-.46)/.545,2.7)),.62);return 3.75*(u<.5?Math.max(s,.60):s)};
const sheer=u=>2.25+4.6*Math.pow(Math.abs(u-.46),2.2)*(u<.46?1.35:1.6);              // main rail
const keel=u=>-2.5+3.9*Math.pow(clamp((u-.80)/.2),1.9)+1.5*Math.pow(clamp((.10-u)/.10),1.4);
const X=u=>(u-.5)*L+1.6*Math.pow(clamp((u-.86)/.14),2)*0;
const pt=(u,v)=>{const b=beam(u),k=keel(u),h=sheer(u);const z=k+(h-k)*v;const wl=clamp((z-k)/(1.1-k));let y=b*Math.pow(Math.sin(wl*Math.PI/2),.72);const over=clamp((z-1.1)/(h-1.1+.001));y*=1-.10*over*over;const rake=ss(.75,1,u)*(v-.45)*2.1-ss(.12,0,u)*(1-v)*.5;return[X(u)+rake,y,z]};
export function makeNaoKit(stage){
  const wood=(c,k,extra='')=>surface(stage,{color:c,rough:.82,key:'wood'+k,side:T.DoubleSide,body:`float pl=vO.z*3.6;float id=floor(pl);float seam=smoothstep(.44,.5,abs(fract(pl)-.5));float jx=fract(vO.x*.19+h3(vec3(id,3.,1.))*7.);float butt=smoothstep(.492,.5,abs(jx-.5));float gr=f3(vec3(vO.x*1.3,vO.y*2.,vO.z*24.));float tone=h3(vec3(id,floor(vO.x*.19+h3(vec3(id,3.,1.))*7.),5.));float wet=smoothstep(1.5,.1,vO.z);float st=f3(vec3(vO.x*2.4,vO.y*1.2,vO.z*.35));diffuseColor.rgb*=mix(.62,1.25,gr)*mix(.80,1.16,tone)*mix(.72,1.12,st);diffuseColor.rgb*=1.-.62*max(seam,butt*.8);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.42,.40,.36),wet*.8);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.42,.46,.38)*.5,smoothstep(.62,.8,st)*wet*.5);bmp=gr*.012-max(seam,butt)*.03;${extra}`});
  const M={hull:wood('#7d5230','h'),dark:wood('#3a2517','d'),deck:surface(stage,{color:'#a98659',key:'deck',body:`float pl=vO.y*4.2;float seam=smoothstep(.43,.5,abs(fract(pl)-.5));float gr=f3(vec3(vO.x*1.,vO.y*20.,1.));diffuseColor.rgb*=mix(.66,1.2,gr)*(1.-.5*seam)*mix(.8,1.1,f3(vO*.8));`}),
   spar:surface(stage,{color:'#7a5532',key:'spar',body:`float a=f3(vO*vec3(9.,9.,1.6));diffuseColor.rgb*=mix(.6,1.25,a);bmp=a*.006;`}),rope:surface(stage,{color:'#2c2119',rough:1,key:'rope',body:''}),
   band:surface(stage,{color:'#8b2d20',rough:.8,key:'band',side:T.DoubleSide,body:`float a=f3(vO*vec3(2.,2.,7.));diffuseColor.rgb*=mix(.55,1.2,a);bmp=a*.006;`}),
   dim:surface(stage,{color:'#17110d',rough:.4,key:'dim',body:''}),brass:surface(stage,{color:'#c79a45',rough:.35,metal:.8,key:'brass',body:''}),
   flag:surface(stage,{color:'#b3261c',rough:.9,side:T.DoubleSide,key:'flag',body:`diffuseColor.rgb*=mix(.75,1.1,f3(vO*3.));`})};
  const sail=worn=>surface(stage,{color:worn?'#a8987c':'#e4d3ae',rough:.95,side:T.DoubleSide,key:'sail'+worn,body:`float cl=vT.x*9.;float seam=smoothstep(.465,.5,abs(fract(cl)-.5));float reef=smoothstep(.006,.0,abs(vT.y-.30))+smoothstep(.006,.0,abs(vT.y-.62));float a=f3(vec3(vT*vec2(7.,5.),2.));float d=f3(vec3(vT*vec2(26.,3.),7.));diffuseColor.rgb*=mix(.80,1.12,a)*mix(.86,1.08,d)*(1.-.22*seam-.20*reef)*mix(.86,1.08,h3(vec3(floor(cl),1.,2.)));diffuseColor.rgb*=1.-.28*smoothstep(.22,.0,vT.y)*d*1.6;bmp=a*.03+seam*.012;
    ${worn?`vec2 pc=floor(vT*vec2(6.,5.));vec2 pf=abs(fract(vT*vec2(6.,5.))-.5);float pk=step(.80,h3(vec3(pc,9.)));float inp=step(max(pf.x*1.25,pf.y*1.1),.36);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.72,.62,.55),pk*inp);diffuseColor.rgb*=1.-.45*pk*inp*smoothstep(.31,.36,max(pf.x*1.25,pf.y*1.1));float tr=f3(vec3(vT*vec2(5.,7.),21.));float ed=min(min(vT.x,1.-vT.x),vT.y);if(tr>.70-.0*ed||(ed<.035*f3(vec3(vT*40.,3.))*1.6&&vT.y<.9))discard;diffuseColor.rgb*=1.-.4*smoothstep(.65,.70,tr);`:''}`,
    glow:`{vec3 nw=inverseTransformDirection(normal,viewMatrix);float thr=max(dot(-nw,uSun),0.);outgoingLight+=diffuseColor.rgb*uGlow*thr*${worn?'.34':'.55'};}`});
  const S={new:sail(0),worn:sail(1)};
  const cyl=(a,b,r0,r1,mat,seg=10)=>{const A=new T.Vector3(...a),B=new T.Vector3(...b),d=B.clone().sub(A);const m=new T.Mesh(new T.CylinderGeometry(r1,r0,d.length(),seg,1),mat);m.position.copy(A).addScaledVector(d,.5);m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),d.normalize());m.castShadow=true;m.receiveShadow=true;return m};
  const grid=(nu,nv,f,mat,uv=true)=>{const p=[],t=[],ix=[];for(let j=0;j<=nv;j++)for(let i=0;i<=nu;i++){p.push(...f(i/nu,j/nv));t.push(i/nu,j/nv)}for(let j=0;j<nv;j++)for(let i=0;i<nu;i++){const a=j*(nu+1)+i;ix.push(a,a+1,a+nu+2,a,a+nu+2,a+nu+1)}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('uv',new T.Float32BufferAttribute(t,2));g.setIndex(ix);g.computeVertexNormals();const m=new T.Mesh(g,mat);m.castShadow=m.receiveShadow=true;return m};
  const tube=(pts,r,mat,n=60)=>{const m=new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p=>new T.Vector3(...p))),n,r,6),mat);m.castShadow=m.receiveShadow=true;return m};
  // people are small on screen: simple clothed figures with moving arms
  const cloth=c=>surface(stage,{color:c,rough:.95,key:'cl'+c,body:`diffuseColor.rgb*=mix(.7,1.2,f3(vO*9.));`}),skin=surface(stage,{color:'#b98058',rough:.7,key:'skin',body:''});
  const sailor=(i)=>{const c=['#7b5a3a','#8d8168','#5a3b30','#3f4d57','#9a7b4d','#6b2f28'][i%6],g=new T.Group(),k=cloth(c),k2=cloth(['#4a3a2b','#5d5343','#37302a'][i%3]);
    const leg=y=>cyl([0,y,0],[0,y,.82],.085,.11,k2,8);g.add(leg(.11),leg(-.11));const body=new T.Mesh(new T.CapsuleGeometry(.21,.44,4,12),k);body.rotation.x=Math.PI/2;body.position.z=1.12;body.scale.set(.8,1,1.1);body.castShadow=true;g.add(body);
    const sk=cyl([0,0,.70],[0,0,1.0],.27,.20,k,12);g.add(sk);const h=new T.Mesh(new T.SphereGeometry(.125,14,12),skin);h.position.z=1.60;h.scale.set(1,.88,1.15);h.castShadow=true;g.add(h);const cap=new T.Mesh(new T.SphereGeometry(.142,14,8,0,6.3,0,1.5),cloth(['#7a241c','#2f3a3f','#8b7a55'][i%3]));cap.rotation.x=Math.PI/2;cap.position.z=1.635;g.add(cap);
    g.arms=[1,-1].map(s=>{const a=new T.Group();a.position.set(0,.25*s,1.40);a.add(cyl([0,0,0],[.05,.05*s,-.30],.066,.055,k,8),cyl([.05,.05*s,-.30],[.26,.02*s,-.44],.05,.042,skin,8));g.add(a);return a});return g};

  return function build({worn=false,seed=1,crew=7,furled=false}={}){
    const R=rng(seed*977+5),ship=new T.Group(),anim=[];const add=(...o)=>ship.add(...o);
    for(const s of[1,-1]){
      add(grid(96,36,(u,v)=>{const p=pt(u,v);return[p[0],p[1]*s,p[2]]},M.hull));
      for(const[v,r]of[[.60,.10],[.74,.095],[.87,.085],[1,.12]])add(tube(Array.from({length:40},(_,i)=>{const p=pt(.012+i/39*(v===1?.976:.945),v);return[p[0],(p[1]+.03)*s,p[2]]}),r,v===1?M.dark:M.dark,120));
      add(grid(80,1,(u,v)=>{const q=.02+u*.95,a=pt(q,.90+v*.07);return[a[0],(a[1]+.035)*s,a[2]]},M.band));
      // vertical fenders amidships
      for(let i=0;i<9;i++){const u=.30+i*.052;add(tube(Array.from({length:7},(_,j)=>{const p=pt(u,.52+j/6*.47);return[p[0],(p[1]+.06)*s,p[2]]}),.065,M.dark,10))}
    }
    // transom, deck
    add(grid(16,12,(u,v)=>{const p=pt(0,v);return[p[0]-.02,mix(-p[1],p[1],u),p[2]]},M.hull));
    add(grid(60,12,(u,v)=>{const q=.01+u*.96,p=pt(q,1);return[p[0],mix(-p[1],p[1],v)*.98,p[2]-.95]},M.deck));
    // castles: lofted walls on top of the rail, with deck, railing posts
    const castle=(u0,u1,h,over,name)=>{const wall=(s)=>grid(24,6,(u,v)=>{const q=mix(u0,u1,u),p=pt(q,1);return[p[0]+(name==='f'?v*over*u:-v*over*(1-u)),(p[1]*(1-.05*v)+.02)*s,p[2]+h*v]},M.hull);add(wall(1),wall(-1));
      const end=(u,inn)=>grid(10,6,(k,v)=>{const p=pt(u,1);return[p[0]+(name==='f'?(u===u1?v*over:0):(u===u0?-v*over:0)),mix(-p[1],p[1],k)*(1-.05*v),p[2]+h*v]},M.hull);add(end(u0),end(u1));
      add(grid(20,8,(u,v)=>{const q=mix(u0,u1,u),p=pt(q,1);return[p[0]+(name==='f'?over*u:-over*(1-u)),mix(-p[1],p[1],v)*.95,p[2]+h-.02]},M.deck));
      const rail=[];for(const s of[1,-1]){const top=[];for(let i=0;i<=9;i++){const u=i/9,q=mix(u0,u1,u),p=pt(q,1),x=p[0]+(name==='f'?over*u:-over*(1-u)),y=p[1]*.95*s;top.push([x,y,p[2]+h+.92]);add(cyl([x,y,p[2]+h],[x,y,p[2]+h+.92],.05,.05,M.dark,6))}add(tube(top,.065,M.dark,24));add(tube(top.map(p=>[p[0],p[1],p[2]-.45]),.035,M.dark,24));for(let i=1;i<4;i++){}rail.push(top)}
      const cross=(k)=>{const a=rail[0][k],b=rail[1][k];add(cyl(a,b,.06,.06,M.dark,6),cyl([a[0],a[1],a[2]-.45],[b[0],b[1],b[2]-.45],.035,.035,M.dark,6))};cross(name==='f'?9:0);cross(name==='f'?0:9);
      for(const s of[1,-1])add(grid(24,1,(u,v)=>{const q=mix(u0,u1,u),p=pt(q,1);return[p[0]+(name==='f'?.8*over*u:-.8*over*(1-u)),(p[1]*.962+.04)*s,p[2]+h*(.72+.16*v)]},M.band))};
    castle(.0,.36,1.75,.9,'a');
    { // sterncastle second tier
      const u0=.0,u1=.17,z=u=>sheer(u)+1.75,h=1.55;for(const s of[1,-1])add(grid(12,4,(u,v)=>{const q=mix(u0,u1,u),p=pt(q,1);return[p[0]-.9*(1-u)*.9-.35*v*(1-u),p[1]*.88*s,z(q)+h*v]},M.hull));
      add(grid(8,4,(k,v)=>{const p=pt(u1,1);return[p[0],mix(-1,1,k)*p[1]*.88,z(u1)+h*v]},M.hull),grid(8,4,(k,v)=>{const p=pt(u0,1);return[p[0]-.82-.35*v,mix(-1,1,k)*p[1]*.88,z(u0)+h*v]},M.hull));
      add(grid(8,8,(u,v)=>{const q=mix(u0,u1,u),p=pt(q,1);return[p[0]-1.17*(1-u),mix(-1,1,v)*p[1]*.9,z(q)+h]},M.deck));
      for(const s of[1,-1]){const top=[];for(let i=0;i<=5;i++){const q=mix(u0,u1,i/5),p=pt(q,1),x=p[0]-1.17*(1-i/5),y=p[1]*.88*s;top.push([x,y,z(q)+h+.8]);add(cyl([x,y,z(q)+h],[x,y,z(q)+h+.8],.045,.045,M.dark,6))}add(tube(top,.06,M.dark,12))}
      const p=pt(0,1);for(const y of[-1.1,0,1.1]){const w=new T.Mesh(new T.BoxGeometry(.08,.62,.62),M.dim);w.position.set(p[0]-.98,y,z(0)+.75);add(w)} // stern windows
      const la=new T.Mesh(new T.CylinderGeometry(.20,.15,.52,8),M.brass);la.rotation.x=Math.PI/2;la.position.set(p[0]-1.45,0,z(0)+h+1.25);add(la,cyl([p[0]-1.1,0,z(0)+h+.6],[p[0]-1.45,0,z(0)+h+1.0],.04,.04,M.dark,6))}
    castle(.80,.985,1.35,1.5,'f');
    {const r=pt(0,.5);const rud=new T.Mesh(new T.BoxGeometry(1.1,.18,5.2),M.dark);rud.position.set(r[0]-.55,0,.6);rud.castShadow=true;add(rud)}
    // spars
    const deckZ=u=>sheer(u)-.95,mast=(u,h,r,rake=0)=>{const x=X(u);const top=[x+rake,0,h];add(cyl([x,0,deckZ(u)-.5],top,r,r*.55,M.spar,14));return{x,top,h,rake,at:z=>[x+rake*(z-deckZ(u))/(h-deckZ(u)),0,z]}};
    const main=mast(.50,worn?20.5:23.5,.40),fore=mast(.785,worn?13.6:18.6,.30,.5),miz=mast(.165,16.6,.24,-.5);
    const bs=pt(.985,1),bow=[bs[0]+7.4,0,bs[2]+4.6];add(cyl([bs[0]-1.5,0,bs[2]+.4],bow,.26,.14,M.spar,12));
    {const z=17.2,m=main.at(z);const top=new T.Mesh(new T.CylinderGeometry(1.15,.80,.95,18,1,true),M.dark);top.material.side=T.DoubleSide;top.rotation.x=Math.PI/2;top.position.set(...m);top.castShadow=true;add(top);const fl=new T.Mesh(new T.CircleGeometry(.95,18),M.deck);fl.position.set(m[0],0,z-.42);add(fl)}
    // square sail: hangs from a yard, bellies forward, corners pulled aft
    const brace=.30;const sq=(ms,zTop,zBot,w0,w1,belly,mat,ph)=>{const c=ms.at(zTop),cb=ms.at(zBot);const yard=(z,w,p)=>add(cyl([p[0]+.45+Math.sin(brace)*w/2,-Math.cos(brace)*w/2,z],[p[0]+.45-Math.sin(brace)*w/2,Math.cos(brace)*w/2,z],.13,.13,M.spar,8));
      const f=(u,v,t)=>{const a=(u-.5),w=mix(w1,w0,v),y=a*w,z=mix(zBot,zTop,v)+(1-v)*Math.pow(Math.abs(a)*2,2)*-.55+(1-v)*.55;const b=belly*Math.pow(Math.sin(Math.PI*clamp(.5+a*.98)),.62)*Math.sin(Math.PI*Math.pow(1-v,.74)*.86+.04)*(1+.07*Math.sin(t*2.1+ph+u*3))+.10*Math.sin(t*5.2+u*7+v*5+ph)*(1-v)*.8;const px=mix(cb[0],c[0],v)+.55+b;return[px-Math.sin(brace)*y,Math.cos(brace)*y,z]};
      yard(zTop+.05,w0+1.0,c);
      if(furled){const e=k=>[c[0]+.45-Math.sin(brace)*k*w0/2,Math.cos(brace)*k*w0/2,zTop-.28];add(tube(Array.from({length:23},(_,i)=>{const k=i/11-1,q=e(k*.94);return[q[0],q[1],q[2]-.10*Math.abs(Math.sin(i*1.9))]}),.27,mat,70));for(let i=-5;i<=5;i++){const q=e(i/5.6);add(cyl([q[0],q[1]-.05,q[2]-.02],[q[0],q[1]+.05,q[2]-.02],.36,.36,M.rope,10))}const a=e(-1),b=e(1);return{port:b,star:a}}const m=grid(34,26,(u,v)=>f(u,v,0),mat);add(m);anim.push(t=>{const P=m.geometry.attributes.position,a=P.array;let k=0;for(let j=0;j<=26;j++)for(let i=0;i<=34;i++){const q=f(i/34,j/26,t);a[k++]=q[0];a[k++]=q[1];a[k++]=q[2]}P.needsUpdate=true;m.geometry.computeVertexNormals()});
      return{port:f(1,0,0),star:f(0,0,0)}};
    const sm=worn?S.worn:S.new;const c1=sq(main,16.0,6.0,13.6,14.6,2.7,sm,0);if(!worn)sq(main,22.4,17.6,6.4,10.4,1.25,sm,1.4);
    const c2=sq(fore,worn?12.4:13.2,6.1,8.4,9.2,1.65,sm,2.2);if(!worn)sq(fore,17.9,14.0,4.4,7.0,.85,sm,3.1);
    // lateen mizzen
    {const a=[miz.x+4.2,0,7.6],b=[miz.x-4.6,0,17.4],cl=furled?[miz.x-4.75,0,16.9]:[miz.x-6.0,0,8.2],af=furled?[miz.x+4.1,0,7.2]:a;add(cyl(a,b,.13,.08,M.spar,8));const f=(u,v,t)=>{const p=[mix(a[0],b[0],u),0,mix(a[2],b[2],u)],z=[mix(p[0],mix(af[0],cl[0],u),v),0,mix(p[2],mix(af[2],cl[2],u),v)];const be=(furled?0:1.15)*Math.sin(Math.PI*clamp(u*.92+.04))*Math.sin(Math.PI*clamp(v*.8+.04))*(1+.08*Math.sin(t*2.3+u*4));return[z[0]+be*.3,.12+be,z[2]]};const m=grid(24,18,(u,v)=>f(u,v,0),sm);add(m);anim.push(t=>{const P=m.geometry.attributes.position,q=P.array;let k=0;for(let j=0;j<=18;j++)for(let i=0;i<=24;i++){const e=f(i/24,j/18,t);q[k++]=e[0];q[k++]=e[1];q[k++]=e[2]}P.needsUpdate=true;m.geometry.computeVertexNormals()})}
    // standing rigging: shrouds + ratlines + stays (one merged mesh of thin rods)
    const rods=[],rod=(a,b,r=.035)=>rods.push([a,b,r]);
    const shroud=(ms,z,u0,u1,n)=>{for(const s of[1,-1]){const ft=[];for(let i=0;i<n;i++){const u=mix(u0,u1,i/(n-1)),p=pt(u,1);const f=[p[0],(p[1]+.28)*s,p[2]+.05];ft.push(f);rod(f,[ms.at(z)[0],.18*s,z],.036)}const tp=[ms.at(z)[0],.18*s,z];for(let k=1;k<(z-3)/.62;k++){const v=k*.62/(z-ft[0][2]);if(v>.93)break;const a=ft[0].map((q,i)=>mix(q,tp[i],v)),b=ft[n-1].map((q,i)=>mix(q,tp[i],v));rod(a,b,.018)}}};
    shroud(main,16.9,.37,.50,6);shroud(fore,worn?12.8:13.8,.71,.79,5);shroud(miz,12.6,.10,.165,3);
    const st=(a,b)=>rod(a,b,.04);st(main.at(17),[fore.x,0,deckZ(.785)+2.4]);st(fore.at(worn?13:14),[bow[0]-2.2,0,bow[2]-1.3]);st(miz.at(15.5),main.at(9));if(!worn){st(main.at(23),fore.at(14));st(fore.at(18.3),bow)}
    for(const[c,x]of[[c1,.33],[c2,.62]]){st(c.port,[X(x),beam(x)*.9,sheer(x)]);st(c.star,[X(x),-beam(x)*.9,sheer(x)])}
    {const g=new T.CylinderGeometry(1,1,1,5,1,true),im=new T.InstancedMesh(g,M.rope,rods.length),q=new T.Quaternion(),Y=new T.Vector3(0,1,0);rods.forEach(([a,b,r],i)=>{const A=new T.Vector3(...a),d=new T.Vector3(...b).sub(A),l=d.length();im.setMatrixAt(i,new T.Matrix4().compose(A.addScaledVector(d,.5),q.setFromUnitVectors(Y,d.normalize()),new T.Vector3(r,l,r)))});im.castShadow=true;im.frustumCulled=false;add(im)}
    // pennant and stern flag
    const flag=(o,l,h,taper,ph)=>{const f=(u,v,t)=>[o[0]+u*l*.96,o[1]+.42*u*Math.sin(u*6-t*7+ph)+u*.6,o[2]+(v-.5)*h*(1-taper*u)-.25*u*u];const m=grid(24,4,(u,v)=>f(u,v,0),M.flag);add(m);anim.push(t=>{const P=m.geometry.attributes.position,a=P.array;let k=0;for(let j=0;j<=4;j++)for(let i=0;i<=24;i++){const q=f(i/24,j/4,t);a[k++]=q[0];a[k++]=q[1];a[k++]=q[2]}P.needsUpdate=true;m.geometry.computeVertexNormals()})};
    flag([main.top[0],0,main.h+.2],worn?2.2:4.6,.75,.75,0);if(!worn)flag([fore.top[0],0,fore.h+.1],2.6,.5,.7,2);
    // crew
    const spots=[[.40,1.9,0],[.44,-1.7,2.4],[.56,1.6,.4],[.62,-1.2,3.4],[.70,1.0,-.3],[.27,1.2,1.75],[.22,-1.4,1.75],[.90,.7,1.35],[.30,-.6,1.75],[.53,-2.1,2.9]];
    spots.slice(0,crew).forEach(([u,y,a],i)=>{const g=sailor(i+seed),hi=u<.36?1.75+.95:u>.8?1.35+.95:0;g.position.set(X(u),y,deckZ(u)+hi);g.rotation.z=a;add(g);const p=R()*6;anim.push(t=>{g.rotation.z=a+.18*Math.sin(t*.9+p);g.arms[0].rotation.y=-.5-.55*Math.sin(t*2.2+p);g.arms[1].rotation.y=-.5+.55*Math.sin(t*2.2+p);g.rotation.x=.05*Math.sin(t*1.1+p)})});
    return{obj:ship,L,B:7.5,update(t){anim.forEach(f=>f(t+seed*1.7))}};
  };
}
