import * as T from 'three';
const W=+(new URLSearchParams(location.search).get('w')||1920),TALL=new URLSearchParams(location.search).has('tall'),H=Math.round(TALL?W*16/9:W*9/16);
const M=.001, V=.72, DUR=30;
const rnd=(s=>()=>((s=Math.imul(s^s>>>15,1|s))^(s+=Math.imul(s^s>>>7,61|s),s^s>>>14))>>>0)(12345);
const R=()=>rnd()/4294967296;
const fr=x=>x-Math.floor(x), clamp=(x,a,b)=>Math.min(b,Math.max(a,x)), ss=(a,b,x)=>{x=clamp((x-a)/(b-a),0,1);return x*x*(3-2*x)};
const h2=(x,y)=>fr(Math.sin(x*127.1+y*311.7)*43758.5453);
const vn=(x,y)=>{const i=Math.floor(x),j=Math.floor(y),f=x-i,g=y-j,u=f*f*(3-2*f),v=g*g*(3-2*g);return (h2(i,j)*(1-u)+h2(i+1,j)*u)*(1-v)+(h2(i,j+1)*(1-u)+h2(i+1,j+1)*u)*v};
const fbm=(x,y,o=5)=>{let s=0,a=.5;for(let i=0;i<o;i++){s+=a*vn(x,y);x=x*2.03+17.1;y=y*2.03+9.2;a*=.5}return s};
const SUN=new T.Vector3(.66,-.56,.40).normalize();
const FOGC=new T.Color('#dcb588'), FOGS=new T.Color('#ffd9a0');
const NOISE=`
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float f3(vec3 p){return .5*n3(p)+.25*n3(p*2.03+7.)+.125*n3(p*4.1+3.)+.0625*n3(p*8.3+1.);}`;
// one fog for everything: warm near the sun, denser near the ground
const FOGF=`{vec3 vd=normalize(vW-cameraPosition);float ds=length(vW-cameraPosition);float hz=exp(-max(vW.z,0.)*.012);float fa=1.-exp(-ds*DENS*(.35+.65*hz));float sg=pow(max(dot(vd,uSun),0.),5.);gl_FragColor.rgb=mix(gl_FragColor.rgb,mix(uFog,uFogS,sg),clamp(fa,0.,.97));}`;
function dress(m,kind,o={}){
  m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,{uSun:{value:SUN},uFog:{value:FOGC.clone()},uFogS:{value:FOGS.clone()}});
    s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW;varying vec3 vO;').replace('#include <project_vertex>','#include <project_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz;vO=position;');
    const B={
      fur:`float a=f3(vO*vec3(26.,26.,9.));float b=n3(vO*vec3(150.,150.,38.));float big=f3(vO*3.);diffuseColor.rgb*=mix(.58,1.32,a)*mix(.72,1.22,b)*mix(.8,1.2,big);bmp=a*.010+b*.0045;`,
      cloth:`vec3 q=vO*mat3(1.);float wv=sin(q.z*900.)*sin((q.x+q.y)*900.);float a=f3(vO*6.);float d=smoothstep(.75,.0,vO.z);diffuseColor.rgb*=mix(.74,1.2,a);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.55,.40,.26),d*.38*f3(vO*9.)*1.6);bmp=n3(vO*vec3(46.,46.,20.))*.003+n3(vO*260.)*.0008;`,
      rug:`float a=f3(vO*14.);float pt=step(.5,fract(vO.x*9.))*step(.5,fract(vO.z*9.+vO.y*5.));diffuseColor.rgb*=mix(.72,1.18,a)*mix(1.,.68,pt*.6);bmp=n3(vO*220.)*.002;`,
      stone:`float a=f3(vO*o1);float b=n3(vO*o1*9.);float st=f3(vec3(vO.x*1.7,vO.y*1.7,vO.z*.18));float brick=smoothstep(.06,.0,abs(fract(vO.z*1.6)-.5)-.44);diffuseColor.rgb*=mix(.62,1.28,a)*mix(.85,1.12,b)*mix(.78,1.12,st);bmp=a*.10+b*.015;`.replaceAll('o1','.55'),
      skin:`float a=f3(vO*40.);diffuseColor.rgb*=mix(.86,1.12,a);bmp=n3(vO*400.)*.0004;`,
      plain:`float a=f3(vO*11.);diffuseColor.rgb*=mix(.78,1.18,a);bmp=n3(vO*vec3(90.,90.,30.))*.0012;`,
      sand:`vec2 p=vW.xy;float ds0=length(vW-cameraPosition);float w=f3(vec3(p*.35,1.))*5.;float rp=sin(p.x*17.+p.y*5.+w*3.1+n3(vec3(p*1.3,2.))*3.);float fade=exp(-ds0*.075);float g=n3(vec3(p*90.,1.));float big=f3(vec3(p*.09,3.));float mid=f3(vec3(p*.9,5.));diffuseColor.rgb*=mix(.80,1.17,big)*mix(.88,1.12,mid)*mix(1.,.86+.28*g,fade);diffuseColor.rgb*=1.+rp*.05*fade;bmp=(rp*.010*smoothstep(.2,.7,mid+.2)+mid*.05+g*.002*fade)*fade;`,
      rock:`float a=f3(vW*vec3(.03,.03,.09));float b=f3(vW*.16);diffuseColor.rgb*=mix(.62,1.25,a)*mix(.75,1.2,b);bmp=b*2.2;`,
      leaf:`diffuseColor.rgb*=mix(.7,1.2,n3(vO*9.));`}[kind];
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\n#define DENS ${(o.dens||.0040).toFixed(5)}\nvarying vec3 vW;varying vec3 vO;uniform vec3 uSun,uFog,uFogS;float bmp=0.;${NOISE}`)
     .replace('#include <color_fragment>','#include <color_fragment>\n'+B)
     .replace('#include <normal_fragment_maps>',`{vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition);vec3 r1=cross(sy,normal),r2=cross(normal,sx);float dt=dot(sx,r1);vec3 g=sign(dt)*(dFdx(bmp)*r1+dFdy(bmp)*r2);normal=normalize(max(abs(dt),1e-9)*normal-g);}`)
     .replace('#include <opaque_fragment>',(kind==='fur'||kind==='cloth'||kind==='rug'?`{float rim=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),3.);outgoingLight+=diffuseColor.rgb*rim*${kind==='fur'?'.55':'.3'};}`:'')+'\n#include <opaque_fragment>\n'+FOGF);
  }; m.customProgramCacheKey=()=>kind+(o.dens||''); return m;
}
const mats={};
const mat=(kind,color,o={})=>mats[kind+color+(o.metal||'')+(o.side||'')]??=dress(new T.MeshStandardMaterial({color,roughness:o.rough??({fur:.95,cloth:.93,rug:.97,skin:.62,stone:.96,plain:.8,leaf:.8}[kind]??.95),metalness:o.metal||0,side:o.side||T.FrontSide}),kind,o);
const scene=new T.Scene();
const rend=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
rend.setSize(W,H);document.body.style.margin=0;document.body.appendChild(rend.domElement);
rend.shadowMap.enabled=true;rend.shadowMap.type=T.PCFSoftShadowMap;rend.toneMapping=T.ACESFilmicToneMapping;rend.toneMappingExposure=1.02;
const cam=new T.PerspectiveCamera(34,W/H,.1,1500);cam.up.set(0,0,1);
const sun=new T.DirectionalLight('#ffd6a0',4.6);sun.castShadow=true;sun.shadow.mapSize.set(4096,4096);
Object.assign(sun.shadow.camera,{left:-17,right:17,top:12,bottom:-12,near:1,far:160});sun.shadow.bias=-.0004;sun.shadow.normalBias=.012;scene.add(sun,sun.target);
{const h=new T.HemisphereLight('#a9bfd6','#b98a58',1.25);h.position.set(0,0,1);scene.add(h);}
// sky
scene.add(Object.assign(new T.Mesh(new T.SphereGeometry(1200,48,32),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,uniforms:{uSun:{value:SUN},t:{value:0}},vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec3 d;uniform vec3 uSun;uniform float t;${NOISE}
 void main(){vec3 v=normalize(d);float h=max(v.z,0.);vec3 c=mix(vec3(.78,.53,.30),vec3(.50,.50,.47),smoothstep(0.,.15,h));c=mix(c,vec3(.11,.23,.42),smoothstep(.08,.50,h));float s=max(dot(v,uSun),0.);c+=vec3(1.,.62,.28)*(pow(s,6.)*.35+pow(s,60.)*.7);
 vec2 q=v.xy/(h+.12);float cl=smoothstep(.46,.78,f3(vec3(q*vec2(.55,1.9)+t*.006,2.)*1.4)+.12);c=mix(c,vec3(.98,.80,.60),cl*.34*smoothstep(.02,.2,h));gl_FragColor=vec4(c,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}`})),{name:'sky',frustumCulled:false}));
// ---------- ground ----------
const gh=(x,y)=>{const a=Math.abs(y-(y>0?3:-4)),k=ss(7,34,a);const far=ss(110,260,Math.hypot(x,y));
  const u=x*.021+fbm(x*.012,y*.012,3)*3.2+y*.030; const r=1-Math.abs(2*fr(u)-1); const crest=Math.pow(r,1.5);
  let z=k*(crest*3.1*(.45+fbm(x*.02+5,y*.02,3))+fbm(x*.03,y*.03,4)*1.2-.5);
  const city=ss(26,10,Math.abs(y-95))*ss(75,45,Math.abs(x+16)); z=z*(1-city)-city*.1; z*=1-far*.5;
  return z+(fbm(x*.25,y*.25,3)-.45)*.07*(.3+k)};
{const N=420,p=[],ix=[];const m=i=>{const u=i/N*2-1;return Math.sign(u)*(Math.abs(u)*18+Math.pow(Math.abs(u),4)*620)};
 for(let j=0;j<=N;j++)for(let i=0;i<=N;i++){const x=m(i)+5,y=m(j);p.push(x,y,gh(x,y))}
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){const a=j*(N+1)+i;ix.push(a,a+1,a+N+2,a,a+N+2,a+N+1)}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(ix);g.computeVertexNormals();
 const me=new T.Mesh(g,mat('sand','#c99b62'));me.receiveShadow=true;scene.add(me);}
// mountains: three hazy ranges
[[300,34,.011,'#8f6d50',3],[430,66,.0085,'#866a56',7],[610,120,.006,'#7d6a62',11]].forEach(([r,h,f,c,sd])=>{const N=520,K=26,p=[],ix=[];
 for(let k=0;k<=K;k++)for(let i=0;i<=N;i++){const a=i/N*Math.PI*2,q=k/K,rr=r+q*r*.42,x=Math.cos(a)*rr,y=Math.sin(a)*rr;
  const n=fbm(x*f+sd,y*f,6),rg=1-Math.abs(2*fbm(x*f*1.9+sd*3,y*f*1.9,6)-1);const z=h*Math.sin(Math.PI*Math.min(1,q*1.15))*(.25+n*.75+Math.pow(rg,2)*.28)*(.55+.9*vn(a*3+sd,1));p.push(x,y,z-3)}
 for(let k=0;k<K;k++)for(let i=0;i<N;i++){const a=k*(N+1)+i;ix.push(a,a+N+2,a+1,a,a+N+1,a+N+2)}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(ix);g.computeVertexNormals();scene.add(new T.Mesh(g,mat('rock',c,{dens:.0025,side:T.DoubleSide})));});
// ---------- shapes from the 3D Builds scene ----------
const curve=pts=>new T.CatmullRomCurve3(pts.map(p=>new T.Vector3(...p)),false,'centripetal');
function tubeGeo(pts,d,seg,rad=8){const c=curve(pts),n=seg||Math.max(8,pts.length*5),f=c.computeFrenetFrames(n),p=[],ix=[];const D=Array.isArray(d)?d:[d];
 for(let i=0;i<=n;i++){const u=i/n,o=c.getPointAt(u),q=u*(D.length-1),a=Math.floor(q),r=(D[a]+(D[Math.min(a+1,D.length-1)]-D[a])*(q-a))/2;
  for(let k=0;k<rad;k++){const t=k/rad*6.28318,v=f.normals[i].clone().multiplyScalar(Math.cos(t)*r).addScaledVector(f.binormals[i],Math.sin(t)*r).add(o);p.push(v.x,v.y,v.z)}}
 for(let i=0;i<n;i++)for(let k=0;k<rad;k++){const a=i*rad+k,b=i*rad+(k+1)%rad;ix.push(a,b,a+rad,b,b+rad,a+rad)}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(ix);g.computeVertexNormals();return g}
function geo(s){let g;
 if(s.box){const [x,y,z]=s.box;if(s.round){const r=Math.min(s.round,x/2.01,y/2.01,z/2.01),sh=new T.Shape(),a=x/2-r,b=y/2-r;sh.moveTo(-a,-y/2+0);sh.lineTo(a,-y/2);sh.quadraticCurveTo(x/2,-y/2,x/2,-b);sh.lineTo(x/2,b);sh.quadraticCurveTo(x/2,y/2,a,y/2);sh.lineTo(-a,y/2);sh.quadraticCurveTo(-x/2,y/2,-x/2,b);sh.lineTo(-x/2,-b);sh.quadraticCurveTo(-x/2,-y/2,-a,-y/2);g=new T.ExtrudeGeometry(sh,{depth:z,bevelEnabled:false});g.translate(0,0,-z/2)}else g=new T.BoxGeometry(x,y,z)}
 else if(s.cylinder){g=new T.CylinderGeometry(s.cylinder[0]/2,s.cylinder[0]/2,s.cylinder[1],22);g.rotateX(Math.PI/2)}
 else if(s.ball){const b=Array.isArray(s.ball)?s.ball:[s.ball,s.ball,s.ball];g=new T.SphereGeometry(.5,20,14);g.scale(...b)}
 else if(s.tube)g=tubeGeo(s.tube,s.d);
 else if(s.lathe){g=new T.LatheGeometry(s.lathe.map(p=>new T.Vector2(Math.max(p[0],.001),p[1])),28);g.rotateX(Math.PI/2)}
 else if(s.prism){const sh=new T.Shape(s.prism.map(p=>new T.Vector2(...p)));g=new T.ExtrudeGeometry(sh,{depth:s.width,bevelEnabled:false});g.translate(0,0,-s.width/2);g.rotateX(Math.PI/2)}
 if(g.index===null&&!g.attributes.normal)g.computeVertexNormals();
 const m=new T.Matrix4();if(s.turn){const [a,b,c]=s.turn.map(T.MathUtils.degToRad);m.makeRotationFromEuler(new T.Euler(a,b,c,'ZYX'))}
 if(s.at)m.setPosition(...s.at);g.applyMatrix4(m);g.scale(M,M,M);return g}
const kindOf=s=>s.finish==='metal'?'plain':(s.material==='woven')?'rug':(s.material==='sandstone'||s.material==='plaster'||s.finish==='stone')?'stone':(s.finish==='fabric'||s.material==='linen')?'cloth':'plain';
function merge(gs){let n=0,k=0;gs=gs.map(g=>g);gs.forEach(g=>{n+=g.attributes.position.count;k+=(g.index?g.index.count:g.attributes.position.count)});const P=new Float32Array(n*3),Nn=new Float32Array(n*3),I=new Uint32Array(k);let a=0,b=0;
 gs.forEach(g=>{P.set(g.attributes.position.array,a*3);Nn.set(g.attributes.normal.array,a*3);if(g.index)for(const i of g.index.array)I[b++]=i+a;else for(let i=0;i<g.attributes.position.count;i++)I[b++]=i+a;a+=g.attributes.position.count});
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(P,3));g.setAttribute('normal',new T.BufferAttribute(Nn,3));g.setIndex(new T.BufferAttribute(I,1));return g}
function propGroup(shapes,cast=true){const by={};shapes.forEach(s=>{const k=kindOf(s)+'|'+s.color+'|'+(s.finish||'');(by[k]??=[]).push(s)});const G=new T.Group();
 for(const k in by){const [kd,c,f]=k.split('|');const m=new T.Mesh(merge(by[k].map(geo)),mat(kd,c,{metal:f==='metal'?.75:0,rough:f==='metal'?.42:f==='gloss'?.12:undefined,side:T.DoubleSide}));m.castShadow=cast;m.receiveShadow=true;G.add(m)}return G}
// ---------- the caravan ----------
const b64=(s,C)=>{const b=Uint8Array.from(atob(s),c=>c.charCodeAt(0));return new C(b.buffer)};
const parts={},P0={};let feet=[];
const matKind=b=>b.file.startsWith('camel')?'fur':/^(robe|sleeve|rider|hat|bale|sack)/.test(b.file)?'cloth':/^(face|hand)/.test(b.file)?'skin':b.file.startsWith('beard')?'fur':'plain';
const wrap={}; // per actor group
const car=new T.Group();scene.add(car);
async function load(){
 const [built,tab]=await Promise.all(['built.json','try_it.json'].map(f=>fetch(f).then(r=>r.json())));
 const sh={};for(const k in built.shapes){const s=built.shapes[k],g=new T.BufferGeometry();const p=b64(s.positions,Float32Array);for(let i=0;i<p.length;i++)p[i]*=M;g.setAttribute('position',new T.BufferAttribute(p,3));g.setAttribute('normal',new T.BufferAttribute(b64(s.normals,Float32Array),3));g.setIndex(new T.BufferAttribute(b64(s.indices,Uint32Array),1));sh[k]=g}
 for(const b of built.bodies){const n=b.id.split('#')[1];const own=/_(fl|fr|hl|hr)s$|_boot[lr]$|_robe$|_body$/.test(n)||/hat/.test(n);
  const me=new T.Mesh(own?sh[b.shape].clone():sh[b.shape],mat(matKind(b),b.color));me.castShadow=me.receiveShadow=true;
  const mm=new T.Matrix4().fromArray(b.matrix);if(Math.abs(b.matrix[12])+Math.abs(b.matrix[13])+Math.abs(b.matrix[14])<1e-6&&(Math.abs(b.matrix[3])+Math.abs(b.matrix[7])+Math.abs(b.matrix[11]))>1e-6)mm.transpose();
  const pos=new T.Vector3().setFromMatrixPosition(mm).multiplyScalar(M);mm.setPosition(pos);
  const e=parts[n]={me,rest:mm,p0:own?me.geometry.attributes.position.array.slice():null,n0:own?me.geometry.attributes.normal.array.slice():null};me.matrixAutoUpdate=false;me.frustumCulled=false;me.matrix.copy(mm);
  const key=n[0]==='r'?'c3':n[0]==='m'?n.slice(0,2):n[0]==='c'?n.slice(0,2):'c'+n[1];
  const G=wrap[key]??=Object.assign(new T.Group(),{name:key});e.g=G;G.add(me);car.add(G)}
 for(const n in tab.props){const p=tab.props[n];if(/^(dust|wind)/.test(n))continue;const G=propGroup(p.shapes,!!p.on);
  if(p.on){parts[p.on].me.add(G)}else{G.position.set(...p.at.map(v=>v*M));scene.add(G)}}
 ropes=tab.ropes;extras();
}
let ropes=[];
// actors: origin x,y
const CAM=['c1','c2','c3','c4','c5'],MER=['m1','m2','m3','m4','m5'];
const phC=[0,.37,.71,.18,.55],phM=[0,.3,.6,.45,.8];
const TC=1.8,SC=.62,TM=1.16,SM=.60;
const LEG={fl:{P:[.5,1.08],K:[.505,.56],A:[.5,.125],y:.165,o:0,dir:1,sh:.09,lift:.15},fr:{P:[.5,1.08],K:[.505,.56],A:[.5,.125],y:-.165,o:.5,dir:1,sh:.09,lift:.15},
 hl:{P:[-.6,1.17],K:[-.7,.61],A:[-.655,.125],y:.16,o:-.1,dir:-1,sh:.06,lift:.13},hr:{P:[-.6,1.17],K:[-.7,.61],A:[-.655,.125],y:-.16,o:.4,dir:-1,sh:.06,lift:.13}};
function foot(u,S,T0,lift){ // forward offset and height; stance keeps the foot fixed on the ground
 const s=V*T0*S/2; if(u<S)return{x:s-2*s*u/S,z:0,st:u/S,sw:-1};const q=(u-S)/(1-S);
 // the swing leaves and lands with the ground's own speed, so that no step jerks
 const e=q*q*q*(q*(q*6-15)+10);return{x:-s+2*s*e,z:lift*Math.sin(Math.PI*Math.pow(q,.85))*(1-.25*q),st:-1,sw:q}}
function ik(P,T1,L1,L2,dir){let dx=T1[0]-P[0],dz=T1[1]-P[1],d=Math.hypot(dx,dz);const mx=(L1+L2)*.9995;if(d>mx){const nz=-Math.sqrt(Math.max(mx*mx-dx*dx,.01));T1=[T1[0],P[1]+nz];dz=nz;d=mx}
 const a=Math.acos(clamp((L1*L1+d*d-L2*L2)/(2*L1*d),-1,1)),b=Math.atan2(dz,dx)+dir*a;return{K:[P[0]+Math.cos(b)*L1,P[1]+Math.sin(b)*L1],A:T1}}
const ang=(a,b)=>Math.atan2(b[1]-a[1],b[0]-a[0]);
const mk=(rest,from,to,da,y)=>{ // rotate in xz about 'from', then move it to 'to' (part axes = actor axes, plus y)
 const m=new T.Matrix4().makeTranslation(to[0],y,to[1]);m.multiply(new T.Matrix4().makeRotationY(-da));m.multiply(new T.Matrix4().makeTranslation(-from[0],0,-from[1]));return m};
// bend a rigid mesh at joints (list of {z0,z1,mat}) in its own axes
function skin(e,f){const p=e.me.geometry.attributes.position,n=e.me.geometry.attributes.normal;f(e.p0,e.n0,p.array,n.array);p.needsUpdate=n.needsUpdate=true}
const rot=(x,z,cx,cz,tx,tz,c,s)=>[tx+(x-cx)*c-(z-cz)*s,tz+(x-cx)*s+(z-cz)*c];
function pose(t){
 car.position.x=V*t;feet=[];
 CAM.forEach((n,i)=>{const G=wrap[n],x0=-4.3*i,y0=[0,.12,-.09,.08,-.06][i];G.position.set(0,0,0);
  const p=t/TC+phC[i],bob=-.034+.010*Math.cos(4*Math.PI*(p+.06)),roll=.020*Math.sin(2*Math.PI*(p+.2)),pit=.010*Math.sin(4*Math.PI*p+1),sway=.018*Math.sin(2*Math.PI*(p+.2));
  const B=new T.Matrix4().makeTranslation(x0,y0+sway,bob).multiply(new T.Matrix4().makeRotationFromEuler(new T.Euler(roll,pit,0)));
  const inv=parts[n+'_body'].rest.clone().invert();
  for(const k in parts)if(parts[k].g===G&&!/_(fl|fr|hl|hr)[us]$|_neck$/.test(k)){parts[k].me.matrix.copy(B).multiply(inv).multiply(parts[k].rest)}
  // neck: slow nod in time with the steps
  const N=[.69,1.33],nd=-.035+.045*Math.sin(4*Math.PI*p+.6)+.018*Math.sin(.7*t+i*2),yw=.05*Math.sin(.43*t+i*1.7);
  parts[n+'_neck'].me.matrix.copy(B).multiply(new T.Matrix4().makeTranslation(N[0],0,N[1])).multiply(new T.Matrix4().makeRotationFromEuler(new T.Euler(0,nd,yw))).multiply(new T.Matrix4().makeTranslation(-N[0],0,-N[1]));
  // tail swing
  skin(parts[n+'_body'],(p0,n0,P,Nn)=>{P.set(p0);for(let j=0;j<P.length;j+=3)if(p0[j]<-.84&&p0[j+2]<1.4){const w=ss(1.4,.95,p0[j+2]);P[j+1]+=w*.13*Math.sin(2*Math.PI*p+.5);P[j]+=w*.03*Math.sin(3*t+i)}});
  for(const l in LEG){const L=LEG[l],u=fr(p+L.o),f=foot(u,SC,TC,L.lift);const s=V*TC*SC/2;
   const Pv=[L.P[0]+f.x/s*L.sh,L.P[1]+bob];const L1=Math.hypot(L.K[0]-L.P[0],L.K[1]-L.P[1]),L2=Math.hypot(L.A[0]-L.K[0],L.A[1]-L.K[1]);
   const tx=L.P[0]+(l[0]==='h'?-.03:.0)+f.x;const r=ik(Pv,[tx,L.A[1]+f.z],L1,L2,l[0]==='f'?1:-1);
   const a1=ang(Pv,r.K)-ang(L.P,L.K),a2=ang(r.K,r.A)-ang(L.K,L.A);const y=y0+L.y;
   parts[`${n}_${l}u`].me.matrix.copy(mk(0,L.P,Pv,a1,y)).premultiply(new T.Matrix4().makeTranslation(x0,0,0));
   // heel lifts when the leg can no longer reach: the pad rolls over its toes; it droops in the air
   const up=f.sw<0?Math.max(0,r.A[1]-L.A[1]):0;let pad=f.sw<0?-Math.asin(clamp(up/.16,0,.6))*(f.st>.5?1:-1):-.55*Math.sin(Math.PI*Math.pow(f.sw,.7))*(f.sw<.95?1:.3);
   const c2=Math.cos(a2),s2=Math.sin(a2),cp=Math.cos(pad),sp=Math.sin(pad);
   const e=parts[`${n}_${l}s`];e.me.matrix.makeTranslation(x0,y,0);
   skin(e,(p0,n0,P,Nn)=>{for(let j=0;j<P.length;j+=3){const x=p0[j],z=p0[j+2],w=ss(.21,.10,z);const a=rot(x,z,L.K[0],L.K[1],r.K[0],r.K[1],c2,s2);const b=rot(x,z,L.A[0],L.A[1],r.A[0],r.A[1],cp,sp);
     P[j]=a[0]+(b[0]-a[0])*w;P[j+1]=p0[j+1];P[j+2]=a[1]+(b[1]-a[1])*w;const c=c2+(cp-c2)*w,q=s2+(sp-s2)*w;Nn[j]=n0[j]*c-n0[j+2]*q;Nn[j+1]=n0[j+1];Nn[j+2]=n0[j]*q+n0[j+2]*c}});
   feet.push({x:x0+L.P[0]+(l[0]==='h'?-.03:0)+.03,y,p:t/TC+phC[i]+L.o,T:TC,S:SC,r:1,id:i*4+Object.keys(LEG).indexOf(l)})}
 });
 MER.forEach((n,i)=>{const e0=parts[n+'_robe'],o=new T.Vector3().setFromMatrixPosition(e0.rest),p=t/TM+phM[i];
  const bob=-.028+.013*Math.cos(4*Math.PI*(p+.05)),yaw=.055*Math.sin(2*Math.PI*p),lean=.045;
  const B=new T.Matrix4().makeTranslation(o.x,o.y,bob).multiply(new T.Matrix4().makeRotationFromEuler(new T.Euler(.012*Math.sin(2*Math.PI*p),0,yaw)));
  const T9=new T.Matrix4().makeTranslation(0,0,.9).multiply(new T.Matrix4().makeRotationY(lean)).multiply(new T.Matrix4().makeTranslation(0,0,-.9));
  const inv=e0.rest.clone().invert(),U=B.clone().multiply(T9);const lx={};
  for(const s of 'lr'){const f=foot(fr(p+(s==='l'?.5:0)),SM,TM,.10);lx[s]=f.x;const P=[0,.88],K=[.005,.48],A=[-.004,.09];
   const Pv=[0,.88+bob],r=ik(Pv,[f.x-.02,A[1]+f.z],Math.hypot(.005,.4),Math.hypot(.009,.39),1);
   const a1=ang(Pv,r.K)-ang(P,K),a2=ang(r.K,r.A)-ang(K,A);const up=f.sw<0?Math.max(0,r.A[1]-A[1]):0;
   const pad=f.sw<0?(f.st>.5?-Math.asin(clamp(up/.14,0,.7)):Math.asin(clamp(up/.10,0,.4))+.22*ss(.12,0,f.st)):f.sw<.5?-.75*Math.sin(Math.PI*Math.min(1,f.sw*2)*.5+Math.PI*.5*0)*(1-f.sw):.22*ss(.5,1,f.sw)-.37*ss(1,.5,f.sw);
   const c1=Math.cos(a1),s1=Math.sin(a1),c2=Math.cos(a2),s2=Math.sin(a2),cp=Math.cos(pad),sp=Math.sin(pad);const e=parts[`${n}_boot${s}`];const y=s==='l'?.085:-.085;e.me.matrix.makeTranslation(o.x,o.y+y,0);
   skin(e,(p0,n0,Q,Nn)=>{for(let j=0;j<Q.length;j+=3){const z=p0[j+2],sk=1-.62*ss(.44,.56,z),x=p0[j]*sk;const w1=ss(.55,.41,z),w2=ss(.15,.07,z);const a=rot(x,z,P[0],P[1],Pv[0],Pv[1],c1,s1),b=rot(x,z,K[0],K[1],r.K[0],r.K[1],c2,s2),c=rot(x,z,A[0],A[1],r.A[0],r.A[1],cp,sp);
     let X=a[0]+(b[0]-a[0])*w1,Z=a[1]+(b[1]-a[1])*w1,co=c1+(c2-c1)*w1,si=s1+(s2-s1)*w1;X+=(c[0]-X)*w2;Z+=(c[1]-Z)*w2;co+=(cp-co)*w2;si+=(sp-si)*w2;if(Z>.35){const q=clamp(1-(Z-.35)*12,0,1);X=r.K[0]*.6+(X-r.K[0]*.6)*q*.8;Z=.35;Q[j+1]=p0[j+1]*q}else Q[j+1]=p0[j+1]*sk;Q[j]=X;Q[j+2]=Z;Nn[j]=n0[j]*co-n0[j+2]*si;Nn[j+1]=n0[j+1];Nn[j+2]=n0[j]*si+n0[j+2]*co}});
   feet.push({x:o.x-.02+.05,y:o.y+y,p:p+(s==='l'?.5:0),T:TM,S:SM,r:.5,id:20+i*2+(s==='l'?0:1)})}
  for(const k in parts)if(k.startsWith(n+'_')&&!/_boot|_arm|_hand/.test(k))parts[k].me.matrix.copy(U).multiply(inv).multiply(parts[k].rest);
  for(const s of 'lr'){const a=parts[`${n}_arm${s}`],h=parts[`${n}_hand${s}`],bent=/b_/.test('')||a.me.geometry.boundingBox;const other=lx[s==='l'?'r':'l'];a.bent??=(a.me.geometry.computeBoundingBox(),a.me.geometry.boundingBox.max.x>.2);
   const sw=a.bent?-.10*other/.25+.05*Math.sin(2*t+i):-.42*other/.25;const sp0=a.rest.clone().premultiply(inv);const pv=new T.Vector3(0,0,1.385).applyMatrix4(sp0);
   const m=U.clone().multiply(new T.Matrix4().makeTranslation(pv.x,pv.y,pv.z)).multiply(new T.Matrix4().makeRotationY(sw)).multiply(new T.Matrix4().makeTranslation(-pv.x,-pv.y,-pv.z)).multiply(inv);
   a.me.matrix.copy(m).multiply(a.rest);h.me.matrix.copy(m).multiply(h.rest)}
  // the skirt follows the knees and flutters in the wind
  skin(e0,(p0,n0,Q)=>{Q.set(p0);for(let j=0;j<Q.length;j+=3){const z=p0[j+2];if(z>.95)continue;const w=ss(.95,.33,z),y=p0[j+1],k=ss(-.14,.14,y),l=lx.l*k+lx.r*(1-k);Q[j]+=w*(l*.5*(1+.5*(p0[j]>0?1:-1)*Math.sign(l))-.02-.02*Math.sin(2.3*t+z*9+i))+w*w*.022*Math.sin(5.2*t-z*13+y*11+i);Q[j+1]+=w*w*(.018*Math.sin(4.1*t+z*11+p0[j]*12+i*2)+.012)}});
  const ha=parts[n+'_hat'];skin(ha,(p0,n0,Q)=>{Q.set(p0);for(let j=0;j<Q.length;j+=3)if(p0[j]<-.09&&p0[j+2]<1.62){const w=ss(1.62,1.36,p0[j+2]);Q[j]-=w*(.05+.035*Math.sin(3.1*t+p0[j+2]*14+i));Q[j+1]+=w*.05*Math.sin(2.4*t+p0[j+2]*9+i)}})
 });
 car.updateMatrixWorld(true);
 ropes.forEach((r,i)=>{const q=r.path.map(([n,...p])=>parts[n].me.localToWorld(new T.Vector3(...p).multiplyScalar(M)));const L=r.length*M,d=q[0].distanceTo(q[1]);const sag=Math.sqrt(Math.max(.02,(L*L-d*d))*3/16)*.8;const pts=[];
  for(let k=0;k<=10;k++){const u=k/10,v=q[0].clone().lerp(q[1],u);v.z-=4*sag*u*(1-u);v.y+=4*u*(1-u)*.03*Math.sin(2*t+i);pts.push(v.toArray())}
  const g=tubeGeo(pts,r.d*M,24,6);if(!ropeM[i]){ropeM[i]=new T.Mesh(g,mat('plain',r.color));ropeM[i].castShadow=true;ropeM[i].frustumCulled=false;scene.add(ropeM[i])}else{ropeM[i].geometry.dispose();ropeM[i].geometry=g}});
}
const ropeM=[];
// ---------- plants, stones, dust ----------
const spr=(()=>{const c=document.createElement('canvas');c.width=c.height=128;const x=c.getContext('2d'),im=x.createImageData(128,128);for(let j=0;j<128;j++)for(let i=0;i<128;i++){const r=Math.hypot(i-64,j-64)/64;const a=Math.pow(Math.max(0,1-r),1.7)*(.35+1.1*fbm(i*.05,j*.05,5));im.data.set([255,255,255,clamp(a,0,1)*255],(j*128+i)*4)}x.putImageData(im,0,0);return new T.CanvasTexture(c)})();
let puffs,prints,grains,veils,sheets=[];
const inst=(g,m,n)=>{const i=new T.InstancedMesh(g,m,n);i.frustumCulled=false;scene.add(i);return i};
const billV=`attribute vec4 a;attribute vec2 b;varying vec2 u;varying float o;varying vec3 vW;void main(){u=uv;o=b.x;vec4 c=viewMatrix*vec4(a.xyz,1.);float s=sin(b.y),k=cos(b.y);c.xy+=mat2(k,s,-s,k)*position.xy*a.w;vW=a.xyz;gl_Position=projectionMatrix*c;}`;
function bill(n,color){const g=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry(1,1));const A=new T.InstancedBufferAttribute(new Float32Array(n*4),4),B=new T.InstancedBufferAttribute(new Float32Array(n*2),2);g.setAttribute('a',A);g.setAttribute('b',B);g.instanceCount=0;
 const m=new T.Mesh(g,new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{map:{value:spr},c:{value:new T.Color(color)}},vertexShader:billV,fragmentShader:`uniform sampler2D map;uniform vec3 c;varying vec2 u;varying float o;varying vec3 vW;void main(){float a=texture2D(map,u).a*o;gl_FragColor=vec4(c,a);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}`}));m.frustumCulled=false;m.renderOrder=5;scene.add(m);return{m,g,A,B,n:0,put(x,y,z,s,o,r){const i=this.n++;if(i>=n)return;A.setXYZW(i,x,y,z,s);B.setXY(i,o,r)},done(){g.instanceCount=Math.min(this.n,n);A.needsUpdate=B.needsUpdate=true;this.n=0}}}
function extras(){
 // palms by the walls
 const tr=[],lf=[];for(let k=0;k<30;k++){const x=-62+R()*92,y=80+R()*9;if(Math.abs(x+16)<5)continue;const h=5+R()*4,a=R()*6.28,b=.6+R()*1.2,z=-.2;const top=[x+Math.cos(a)*b,y+Math.sin(a)*b,z+h];tr.push(tubeGeo([[x,y,z],[x+Math.cos(a)*b*.35,y+Math.sin(a)*b*.35,z+h*.5],top],[.42,.3,.26],10,7));
  for(let q=0;q<17;q++){const c=q/17*6.283+R()*.3,l=2+R()*.9,e=.5+R()*.7;const pts=[],ix=[];for(let s=0;s<=7;s++){const u=s/7,X=u*l,Z=e*Math.sin(u*2.2)*1.1-u*u*1.5,w=.26*Math.sin(Math.PI*Math.min(1,u*.9+.08));for(const g of [-1,0,1])pts.push(top[0]+Math.cos(c)*X-Math.sin(c)*w*g,top[1]+Math.sin(c)*X+Math.cos(c)*w*g,top[2]+Z-Math.abs(g)*.13);if(s<7)for(const g of [0,1]){const i=s*3+g;ix.push(i,i+1,i+3,i+1,i+4,i+3)}}
   const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pts,3));g.setIndex(ix);g.computeVertexNormals();lf.push(g)}}
 scene.add(new T.Mesh(merge(tr),mat('plain','#7a5a3a')),new T.Mesh(merge(lf),mat('leaf','#5f7038',{side:T.DoubleSide})));
 // stones
 const st=[];for(let k=0;k<230;k++){const x=-60+R()*130,s=R()<.5?-1:1,y=s*(3.2+Math.pow(R(),1.6)*30),r=.04+Math.pow(R(),5)*.55;const g=new T.IcosahedronGeometry(r,2),p=g.attributes.position;for(let i=0;i<p.count;i++){const a=p.getX(i),b=p.getY(i),c=p.getZ(i),f=.72+.6*vn(a/r*1.3+k,b/r*1.3+c/r*1.7+k);p.setXYZ(i,a*f*1.25,b*f,c*f*.66)}g.computeVertexNormals();g.translate(x,y,gh(x,y)+r*.12);st.push(g)}
 const sm=new T.Mesh(merge(st),mat('stone','#a2835e'));sm.castShadow=sm.receiveShadow=true;scene.add(sm);
 // dry scrub
 const bs=[];for(let k=0;k<90;k++){const x=-55+R()*120,s=R()<.45?-1:1,y=s*(5.5+Math.pow(R(),1.4)*32),z=gh(x,y),q=.35+R()*.7;for(let i=0;i<34;i++){const a=R()*6.28,e=.4+R()*1,l=q*(.5+R()*.6),X=Math.cos(a)*Math.cos(e)*l,Y=Math.sin(a)*Math.cos(e)*l,Z=Math.sin(e)*l;bs.push(tubeGeo([[x,y,z],[x+X*.5,y+Y*.5,z+Z*.62],[x+X,y+Y,z+Z]],[.012,.008,.003],3,3))}}
 const bm=new T.Mesh(merge(bs),mat('plain','#8c7446'));bm.castShadow=true;scene.add(bm);
 prints=inst(new T.CircleGeometry(1,18),new T.MeshBasicMaterial({color:'#6b4a28',transparent:true,opacity:.30,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-4}),2600);
 puffs=bill(3000,'#d9ae78');grains=bill(5200,'#f3d3a0');veils=bill(420,'#dfb684');
 // blown sand streaming low over the ground
 [[.05,.85],[.16,.6],[.34,.38]].forEach(([z,o],i)=>{const m=new T.Mesh(new T.PlaneGeometry(130,80,1,1),new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{t:{value:0},o:{value:o}},vertexShader:'varying vec3 w;void main(){w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}',
  fragmentShader:`varying vec3 w;uniform float t,o;${NOISE}void main(){vec2 p=w.xy;p.x+=t*2.6;p.y+=t*.5;float n=f3(vec3(p*vec2(.32,1.7),t*.35+${i}.));float g=f3(vec3(p*vec2(.06,.12),t*.05));float a=smoothstep(.47,.86,n)*smoothstep(.34,.62,g);float d=length(w-cameraPosition);a*=o*.72*smoothstep(1.2,6.,d)*smoothstep(75.,30.,d)*smoothstep(36.,16.,abs(w.y));gl_FragColor=vec4(vec3(.80,.56,.32),a);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}`}));m.position.z=z;m.renderOrder=4+i*.1;m.frustumCulled=false;scene.add(m);sheets.push(m)});
}
function dust(t){
 const m=new T.Matrix4();let np=0;
 for(const f of feet){const now=Math.floor(f.p);for(let k=now;k>now-34;k--){ // landing k happens when phase = k
   const td=t-(f.p-k)*f.T;const age=t-td;const s=V*f.T*f.S/2;const x=V*td+f.x+s,y=f.y;
   if(np<2600&&age>.05){m.makeScale(.115*(f.r>.7?1:.75),.085*(f.r>.7?1:.5),1).setPosition(x,y,gh(x,y)+.012);prints.setMatrixAt(np++,m)}
   for(let q=0;q<(f.r>.7?7:3);q++){const h=h2(f.id*7+q,k*3.1),h3=h2(k*5+q,f.id*2.3);const a0=age-(q>4?f.T*f.S*.96:0);const life=1.5+h*1.3;if(a0<0||a0>life)continue;const u=a0/life;
    puffs.put(x-.25*u-a0*(.32+.25*h)+(h3-.5)*.2,y+(h-.5)*.3+a0*.05,gh(x,y)+.05+u*(.12+.35*h3),(.16+u*(.55+.5*h))*(f.r*.5+.5),.62*f.r*Math.pow(1-u,1.6)*ss(0,.07,u),h*6.28+a0*.3)}}}
 prints.count=np;prints.instanceMatrix.needsUpdate=true;puffs.done();
 const c=cam.position;for(let i=0;i<5200;i++){const a=h2(i,1.3),b=h2(i,7.7),d=h2(i,3.9),w=h2(i,9.1);const sp=1.1+1.9*w;const L=34;let x=a*L-t*sp;x=((x-c.x+L/2)%L+L)%L-L/2+c.x;let y=((b*L-c.y+L/2)%L+L)%L-L/2+c.y+.3*Math.sin(t*1.3+i);const z=.03+Math.pow(d,2.6)*4.2+.08*Math.sin(t*2+i*1.7);const ds=Math.hypot(x-c.x,y-c.y,z-c.z);if(ds<1)continue;grains.put(x,y,gh(x,y)*.8+z,.014+.016*w,.75*ss(1,3,ds)*(1-ss(13,17,ds)),0)}grains.done();
 for(let i=0;i<150;i++){const a=h2(i,21.3),b=h2(i,17.7),d=h2(i,13.9);const L=120;let x=a*L-t*(1.5+d);x=((x-V*t+L/2)%L+L)%L-L/2+V*t;const y=-16+b*95,g=(3+7*d)*(y>16?1.5:.8);const near=Math.hypot(x-c.x,y-c.y);veils.put(x,y,gh(x,y)+g*.16,g,.105*ss(5,14,near)*(.5+.5*Math.sin(t*.4+i))*(y<3?.6:1),a*6.28+t*.03*(d-.5))}veils.done();
 sheets.forEach(s=>{s.material.uniforms.t.value=t;s.position.x=V*t});
}
// ---------- camera: one unbroken move, in the caravan's own frame ----------
const KEY=TALL?[[0,[5.4,-2.3,1.0],[1.2,-.1,1.45],52],[6,[4.7,-4.4,1.15],[1.25,0,1.5],53],[12,[1.6,-6.8,1.4],[-.3,0,1.65],53],[18,[-1.6,-8.2,2.0],[-4.0,0,1.85],55],[24,[2.2,-14,3.7],[-4.6,2.5,2.0],62],[30,[5.6,-20.5,6.0],[-8.6,4.6,2.0],73]]:[[0,[6.6,-3.3,1.05],[1.9,-.1,1.42],33],[6,[4.9,-5.2,1.15],[1.1,0,1.36],34],[12,[.6,-7.0,1.35],[-1.2,0,1.5],36],[18,[-5.6,-8.4,1.9],[-5.4,0,1.75],38],[24,[-11.5,-13.8,3.7],[-8.6,3,2.3],40],[30,[-15.8,-21,6.4],[-9.2,9,3.0],42]];
const herm=(f,t)=>{let i=0;while(i<KEY.length-2&&t>KEY[i+1][0])i++;const g=j=>f(KEY[clamp(j,0,KEY.length-1)]),h=KEY[i+1][0]-KEY[i][0],u=clamp((t-KEY[i][0])/h,0,1),a=g(i),b=g(i+1),ma=i?(b-g(i-1))/2:0,mb=i<KEY.length-2?(g(i+2)-a)/2:0;const u2=u*u,u3=u2*u;return a*(2*u3-3*u2+1)+ma*(u3-2*u2+u)+b*(3*u2-2*u3)+mb*(u3-u2)};
function camera(t){const p=[0,1,2].map(i=>herm(k=>k[1][i],t)),q=[0,1,2].map(i=>herm(k=>k[2][i],t));const j=(a,b)=>.012*Math.sin(t*a+b)+.007*Math.sin(t*a*2.3+b*2);
 cam.position.set(p[0]+V*t,p[1],p[2]+j(1.1,0));cam.fov=herm(k=>k[3],t);cam.lookAt(q[0]+V*t+j(.8,2),q[1],q[2]+j(.9,4));cam.updateProjectionMatrix();cam.updateMatrixWorld();
 const mid=clamp(q[0]-1.5,-8.6,1);sun.target.position.set(mid+V*t,0,.8);sun.position.copy(sun.target.position).addScaledVector(SUN,60);sun.target.updateMatrixWorld()}

// ================= SHORT: separate shots tied to the narration =================
const ease=u=>u*u*(3-2*u), out3=u=>1-Math.pow(1-u,2.2);
const silkMat=(c,o={})=>new T.MeshPhysicalMaterial({color:c,roughness:.42,sheen:1,sheenRoughness:.35,sheenColor:new T.Color('#fff1d0'),side:T.DoubleSide,...o});
// --- the tree that Rome imagined: silk growing on branches ---
let tree;const TR=[34,-46];
function buildTree(){tree=new T.Group();const z0=gh(...TR);tree.position.set(TR[0],TR[1],z0);const tubes=[],tips=[];
 const grow=(p,d,l,r,k)=>{const m=[p[0]+d[0]*l*.5+(R()-.5)*l*.18,p[1]+d[1]*l*.5+(R()-.5)*l*.18,p[2]+d[2]*l*.5+l*.04],e=[p[0]+d[0]*l,p[1]+d[1]*l,p[2]+d[2]*l];tubes.push(tubeGeo([p,m,e],[r*2,r*1.7,r*1.25],7,8));if(k<2||R()<.5)tips.push(e,m);if(!k)return;
  const n=k===4?5:3;for(let i=0;i<n;i++){const a=(i+R()*.6)/n*6.283+k,s=.62+R()*.25;const v=new T.Vector3(d[0]*.55+Math.cos(a)*s,d[1]*.55+Math.sin(a)*s,d[2]*.62+.22+R()*.12).normalize();grow(e,[v.x,v.y,v.z],l*(.66+R()*.14),r*.6,k-1)}};
 grow([0,0,-.2],[.05,.02,1],2.1,.19,4);const w=new T.Mesh(merge(tubes),mat('plain','#6b4c30'));w.castShadow=w.receiveShadow=true;tree.add(w);
 const lg=new T.SphereGeometry(.5,6,4);lg.scale(.17,.09,.02);const n=tips.length*9,li=new T.InstancedMesh(lg,mat('leaf','#6d8a3c',{side:T.DoubleSide}),n),m4=new T.Matrix4();for(let i=0;i<n;i++){const p=tips[i%tips.length];m4.compose(new T.Vector3(p[0]+(R()-.5)*.55,p[1]+(R()-.5)*.55,p[2]+(R()-.4)*.4),new T.Quaternion().setFromEuler(new T.Euler(R()*3,R()*3,R()*6)),new T.Vector3(1,1,1).multiplyScalar(.7+R()*.8));li.setMatrixAt(i,m4)}li.castShadow=true;li.frustumCulled=false;tree.add(li);
 const cs=['#f4e6c4','#f4e6c4','#e9c46a','#b3262e','#f0d9a8'];tree.rib=[];const low=tips.filter(p=>p[2]>2.3);for(let i=0;i<64;i++){const p=low[Math.floor(R()*low.length)],L=.9+R()*1.3,g=new T.PlaneGeometry(1,1,2,16),me=new T.Mesh(g,silkMat(cs[i%5]));me.castShadow=true;me.frustumCulled=false;tree.add(me);tree.rib.push({me,p,L,w:.10+R()*.13,a:R()*3.14,f:R()*6.28})}
 scene.add(tree)}
function poseTree(t){tree.rib.forEach(r=>{const P=r.me.geometry.attributes.position;for(let j=0;j<=16;j++)for(let k=0;k<3;k++){const v=j/16,s=(k-1)*r.w*.5,d=v*v*(.28+.18*Math.sin(t*1.5+r.f)),q=.09*v*Math.sin(t*3.2-v*7+r.f);P.setXYZ(j*3+k,r.p[0]+Math.cos(r.a+q*2)*s-d*.9,r.p[1]+Math.sin(r.a+q*2)*s+q,r.p[2]-v*r.L*(1-.10*v))}P.needsUpdate=true;r.me.geometry.computeVertexNormals()})}
// --- close-ups in their own small sets ---
const cv=(w,h,f)=>{const c=document.createElement('canvas');c.width=w;c.height=h;f(c.getContext('2d'),w,h);const x=new T.CanvasTexture(c);x.colorSpace=T.SRGBColorSpace;x.wrapS=x.wrapT=T.RepeatWrapping;x.anisotropy=8;return x};
const back=(a,b)=>cv(8,512,(g,w,h)=>{const l=g.createLinearGradient(0,0,0,h);l.addColorStop(0,a);l.addColorStop(1,b);g.fillStyle=l;g.fillRect(0,0,w,h)});
let staff,silk;
function buildStaff(){const s=staff=new T.Scene();s.background=back('#2a1a0e','#0d0805');const wood=cv(512,2048,(g,w,h)=>{const im=g.createImageData(w,h);for(let y=0;y<h;y++)for(let x=0;x<w;x++){const n=fbm(x*.035,y*.0035+3,5),k=.5+.5*Math.sin((x*.05+n*9)*2),v=.55+.35*n+.16*k-.18*(vn(x*.4,y*.01)>.82?1:0);im.data.set([170*v,112*v,62*v,255],(y*w+x)*4)}g.putImageData(im,0,0)});
 s.out=new T.Mesh(new T.BufferGeometry(),new T.MeshStandardMaterial({map:wood,bumpMap:wood,bumpScale:2,roughness:.62}));s.inn=new T.Mesh(new T.BufferGeometry(),new T.MeshStandardMaterial({color:'#7a4d26',roughness:.95,side:T.BackSide,map:wood}));s.rim=[0,1].map(()=>{const m=new T.Mesh(new T.PlaneGeometry(.27,14),new T.MeshStandardMaterial({color:'#9c6e3c',roughness:.9,side:T.DoubleSide}));s.add(m);return m});s.add(s.out,s.inn);
 const eg=new T.SphereGeometry(1,18,12);eg.scale(.092,.075,.056);const N=950,e=s.eggs=new T.InstancedMesh(eg,new T.MeshPhysicalMaterial({color:'#ffffff',roughness:.38,clearcoat:.35,clearcoatRoughness:.4}),N),m=new T.Matrix4(),c=new T.Color();
 for(let i=0;i<N;i++){const lay=i/N,y=-3.1+R()*6.0,a=(R()-.5)*2.5,r=.66-lay*.30-R()*.05;m.compose(new T.Vector3(Math.sin(a)*r,y,-Math.cos(a)*r+lay*.12),new T.Quaternion().setFromEuler(new T.Euler(R()*1.2-.6,-a+R()*.8-.4,R()*6)),new T.Vector3(1,1,1).multiplyScalar(.86+R()*.3));e.setMatrixAt(i,m);c.set(R()<.16?'#c9b48a':R()<.5?'#efe3c0':'#e2d2a4').multiplyScalar(.9+R()*.15);e.setColorAt(i,c)}e.castShadow=e.receiveShadow=true;s.add(e);
 s.key=new T.DirectionalLight('#ffd49a',4.2);s.key.castShadow=true;s.key.shadow.mapSize.set(2048,2048);Object.assign(s.key.shadow.camera,{left:-4,right:4,top:5,bottom:-5,near:.5,far:20});s.key.shadow.bias=-.0008;s.add(s.key,new T.HemisphereLight('#8fa6c4','#5a3517',.9));const p=s.glow=new T.PointLight('#ffcf80',0,5,1.6);p.position.set(0,0,1.2);s.add(p)}
function staffShot(u,k){const s=staff,op=ease(clamp((k-.12)/1.0,0,1)),gap=2.35*op+.0001;for(const[o,r]of[['out',1],['inn',.74]]){s[o].geometry.dispose();const g=new T.CylinderGeometry(r,r,14,72,1,true,gap/2,6.28318-gap);s[o].geometry=g}
 s.rim.forEach((m,i)=>{const a=(i?-1:1)*gap/2;m.position.set(Math.sin(a)*.87,0,Math.cos(a)*.87);m.rotation.set(0,a+Math.PI/2,0);m.visible=op>.01});s.glow.intensity=6*op;s.key.position.set(3.2-1.5*u,3,5);
 cam.up.set(.34,1,0).normalize();cam.position.set(.5-.55*ease(u),.5-.4*u,9.2-3.9*ease(u));cam.lookAt(0,.05,0);cam.fov=36}
function buildSilk(){const s=silk=new T.Scene();s.background=back('#2b0d22','#12040e');const tx=cv(1024,1024,(g,w,h)=>{g.fillStyle='#6d1840';g.fillRect(0,0,w,h);g.strokeStyle=g.fillStyle='#e2b04a';for(let i=-1;i<2;i++)for(let j=-1;j<2;j++)for(const[a,b]of[[0,0]]){const x=256+i*512,y=256+j*512;g.lineWidth=16;g.beginPath();g.arc(x,y,196,0,7);g.stroke();g.lineWidth=5;g.beginPath();g.arc(x,y,160,0,7);g.stroke();for(let k=0;k<20;k++){const q=k/20*6.283;g.beginPath();g.arc(x+178*Math.cos(q),y+178*Math.sin(q),8,0,7);g.fill()}for(let k=0;k<8;k++){g.save();g.translate(x,y);g.rotate(k/8*6.283);g.beginPath();g.ellipse(0,-84,20,52,0,0,7);g.fill();g.restore()}g.beginPath();g.arc(x,y,24,0,7);g.fill();g.save();g.translate(x+256,y+256);g.rotate(.785);g.fillRect(-34,-34,68,68);g.restore()}});tx.repeat.set(2.2,3.6);
 s.c=new T.Mesh(new T.PlaneGeometry(9,14,130,190),silkMat('#ffffff',{map:tx,roughness:.36,sheenColor:new T.Color('#ffb0d0')}));s.p0=s.c.geometry.attributes.position.array.slice();s.add(s.c);const k=new T.DirectionalLight('#ffe0b0',4.4);k.position.set(-5,4,4);k.castShadow=true;k.shadow.mapSize.set(2048,2048);Object.assign(k.shadow.camera,{left:-7,right:7,top:8,bottom:-8});k.shadow.bias=-.002;s.add(k,new T.HemisphereLight('#c9a0d0','#5a2038',2.4))}
function silkShot(u,k){const P=silk.c.geometry.attributes.position,a=silk.p0,t=k*1.25+3;for(let i=0;i<a.length;i+=3){const x=a[i],y=a[i+1];P.array[i+2]=.55*Math.sin(x*1.15+y*.35+t*1.5)+.26*Math.sin(x*2.3-y*.6+t*2.2)+.12*Math.sin(x*4.1+y*1.3-t*2.9)+.2*Math.sin(y*.9+t)}P.needsUpdate=true;silk.c.geometry.computeVertexNormals();cam.up.set(.18,1,0).normalize();cam.position.set(-1.2+1.6*u,-1.2+1.2*u,7.6-1.2*u);cam.lookAt(.1,.2,0);cam.fov=46}
// name:[scene time at the start, camera from, to, look from, to, fov from, to, easing]
const SH={
 a:[2,[8.2,-3.5,.8],[4.6,-2.7,1.25],[1.6,-.1,1.35],[1.5,-.1,1.5],50,48,out3],
 b:[8,[-1.6,-4.6,1.15],[.9,-3.7,1.75],[.1,0,1.45],[.6,0,1.6],52,48,ease],
 c:[12,[.5,-3.4,1.35],[-.35,-2.75,1.2],[-1.6,-1.3,1.1],[-1.38,-1.4,1.12],44,35,ease],
 d:[17,[-2,-19,10.5],[-13,-15,8.5],[-7,3,2.6],[-8.0,3,2.2],62,58,ease],
 f:[5,[-8.6,-2.1,1.0],[-9.4,-1.7,1.75],[-12.3,0,1.55],[-11.9,0,1.75],46,40,ease],
 f2:[8,[-14.8,-3.3,1.3],[-12.7,-3.1,1.5],[-13.1,0,1.35],[-12.9,0,1.4],44,42,ease],
 g:[14,[-5.6,-2.5,1.5],[-3.9,-2.1,1.3],[-4.5,0,1.2],[-4.3,0,1.2],42,38,ease],
 i:[20,[-7.4,-.5,.75],[-8.3,-.75,1.25],[-10.7,1.15,1.15],[-10.7,1.2,1.2],44,38,ease],
 l:[15,[-.35,-2.75,1.2],[5.6,-20.5,6],[-1.38,-1.4,1.12],[-8.6,4.6,2.0],36,73,u=>ease(Math.pow(u,1.15))]};
const L3=(a,b,u)=>a.map((x,i)=>x+(b[i]-x)*u);
window.shot=(n,k,dur)=>{ // k seconds into a shot of dur seconds
 const u=clamp(k/dur,0,1);cam.up.set(0,0,1);
 if(n==='j'||n==='k'){if(!staff){buildStaff();buildSilk()}(n==='j'?staffShot:silkShot)(u,k);cam.updateProjectionMatrix();rend.render(n==='j'?staff:silk,cam);return true}
 if(!tree)buildTree();tree.visible=n==='h';
 const solo=n==='i';for(const g in wrap)wrap[g].visible=!solo||g==='m4';
 if(n==='h'){const t=6+k,z=tree.position.z;pose(t);feet=[];poseTree(t);const e=ease(u),a=-2.2+.55*e,r=11.2-2.0*e;const c=[TR[0]+Math.cos(a)*r,TR[1]+Math.sin(a)*r,z+1.1+.5*e];cam.position.set(...c);cam.fov=48;cam.lookAt(TR[0],TR[1],z+3.0);cam.updateProjectionMatrix();cam.updateMatrixWorld();sun.target.position.set(TR[0],TR[1],z+2);sun.position.copy(sun.target.position).addScaledVector(SUN,60);sun.target.updateMatrixWorld();dust(t);sheets.forEach(s=>s.position.x=TR[0])}
 else{const s=SH[n],t=s[0]+k,e=s[7](u),X=V*t;pose(t);if(solo)feet=feet.filter(f=>f.id===26||f.id===27);ropeM.forEach(r=>r.visible=!solo);const p=L3(s[1],s[2],e),q=L3(s[3],s[4],e),h=.010*Math.sin(t*1.1);cam.position.set(p[0]+X,p[1],p[2]+h);cam.fov=s[5]+(s[6]-s[5])*e;cam.lookAt(q[0]+X,q[1],q[2]);cam.updateProjectionMatrix();cam.updateMatrixWorld();sun.target.position.set(clamp(q[0]-1,-10,1)+X,0,.8);sun.position.copy(sun.target.position).addScaledVector(SUN,60);sun.target.updateMatrixWorld();dust(t)}
 const sk=scene.getObjectByName('sky');sk.position.copy(cam.position);sk.material.uniforms.t.value=k+n.charCodeAt(0);rend.render(scene,cam);return true};
window.frame=t=>{pose(t);camera(t);dust(t);scene.getObjectByName('sky').position.copy(cam.position);scene.getObjectByName('sky').material.uniforms.t.value=t;rend.render(scene,cam);return true};
window.slip=()=>{ // how far does each planted foot move over the ground, in mm per frame?
 const last={},bad=[];let n=0,mx=0,sum=0,low=9,pen=0;for(let k=0;k<180;k++){pose(k/30);feet.forEach(f=>{const u=fr(f.p),i=f.id,nm=i<20?`c${(i>>2)+1}_${['fl','fr','hl','hr'][i%4]}s`:`m${((i-20)>>1)+1}_boot${i%2?'r':'l'}`;const e=parts[nm];
  if(u<.04||u>f.S-.04-.12){delete last[i];return}
  const P=e.me.geometry.attributes.position.array;e.ix??=(()=>{const a=[];for(let j=0;j<e.p0.length;j+=3)if(e.p0[j+2]<.035)a.push(j);return a})();let x=0,z=9;for(const j of e.ix){x+=P[j];z=Math.min(z,P[j+2])}x=(x/e.ix.length+e.me.matrixWorld.elements[12])*1000;
  low=Math.min(low,z);pen=Math.max(pen,z);if(last[i]!==undefined){const d=Math.abs(x-last[i]);n++;sum+=d;if(d>mx)mx=d}last[i]=x})}return{samples:n,meanMm:sum/n,maxMm:mx,lowestSoleMm:low*1000,highestSoleMm:pen*1000}};
window.freeCam=(p,q,f)=>{window.frame(window.T0||0);cam.position.set(p[0]+V*(window.T0||0),p[1],p[2]);cam.fov=f;cam.lookAt(q[0]+V*(window.T0||0),q[1],q[2]);cam.updateProjectionMatrix();rend.render(scene,cam)};
load().then(()=>{window.ready=true},e=>{window.err=String(e.stack)});
