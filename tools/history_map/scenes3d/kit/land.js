// Coast and weather for the sea scenes: rocky/snowy land from a height function, falling snow or rain, small shore fires.
import {T,surface,rng,mix,ss} from './base.js';
const hash=(x,y)=>{const s=Math.sin(x*127.1+y*311.7)*43758.5453;return s-Math.floor(s)};
const vn=(x,y)=>{const i=Math.floor(x),j=Math.floor(y),u=x-i,v=y-j,a=u*u*(3-2*u),b=v*v*(3-2*v);return mix(mix(hash(i,j),hash(i+1,j),a),mix(hash(i,j+1),hash(i+1,j+1),a),b)};
export const fbm=(x,y,o=5)=>{let s=0,a=.5;for(let i=0;i<o;i++){s+=a*vn(x,y);x=x*2.03+17.1;y=y*2.03+9.2;a*=.5}return s};
export const ridge=(x,y,o=6)=>{let s=0,a=.55,w=1;for(let i=0;i<o;i++){const n=1-Math.abs(vn(x,y)*2-1);s+=a*n*n*w;w=Math.min(1,n*1.6);x=x*2.07+11.3;y=y*2.07+4.7;a*=.48}return s};
// land patch: height(x,y) in metres, snow line `snow` (m), rock and low vegetation colours
export function makeLand(st,{x0,x1,y0,y1,nx=260,ny=200,height,snow=60,rock='#5f5a55',low='#5b6248',key='land',seaward=true}){
  const p=[],ix=[];for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++){const x=mix(x0,x1,i/nx),y=mix(y0,y1,j/ny);p.push(x,y,height(x,y))}
  for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const a=j*(nx+1)+i;ix.push(a,a+1,a+nx+2,a,a+nx+2,a+nx+1)}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('uv',new T.Float32BufferAttribute(new Float32Array(p.length/3*2),2));g.setIndex(ix);g.computeVertexNormals();
  const c=h=>{const q=new T.Color(h);return`vec3(${q.r.toFixed(4)},${q.g.toFixed(4)},${q.b.toFixed(4)})`};
  const m=new T.Mesh(g,surface(st,{color:'#ffffff',rough:.96,side:T.DoubleSide,key:key+snow+rock+low,body:`vec3 gn=normalize(cross(dFdx(vW),dFdy(vW)));float up=abs(gn.z);float a=f3(vW*.045),b=f3(vW*vec3(.22,.22,.5)),d=f3(vW*1.1);
   vec3 rk=${c(rock)}*mix(.45,1.35,b)*mix(.8,1.15,d);vec3 lo=${c(low)}*mix(.5,1.3,d);float veg=smoothstep(.52,.80,up+.25*(a-.5))*(1.-smoothstep(${(snow*.35).toFixed(1)},${(snow*.8).toFixed(1)},vW.z+20.*(a-.5)));
   vec3 k=mix(rk,lo,veg);float sn=smoothstep(${(snow*.72).toFixed(1)},${(snow*1.12).toFixed(1)},vW.z+${(snow*.55).toFixed(1)}*(a-.45))*smoothstep(.38,.66,up+.30*(b-.5));k=mix(k,vec3(.80,.85,.92)*mix(.86,1.06,b),sn);
   k*=mix(.42,1.,smoothstep(.2,2.6,vW.z));diffuseColor.rgb=k;bmp=(b*.5+d*.16)*(1.-.75*sn);`}));
  m.receiveShadow=true;m.castShadow=false;st.scene.add(m);return m}
// snow (streak≈0) or rain (streak in metres) in a box that travels with the camera
export function makeFall(st,{n=2600,box=[70,70,36],speed=[2,1,-2.4],streak=0,size=.09,color='#ffffff',opacity=.85,seed=5}){
  const R=rng(seed),P=Array.from({length:n},()=>[R()*box[0],R()*box[1],R()*box[2],R()*6.28,.7+.6*R()]);const wrap=(v,b)=>((v%b)+b)%b;
  const g=new T.BufferGeometry(),a=new Float32Array(n*(streak?6:3));g.setAttribute('position',new T.BufferAttribute(a,3));
  const o=streak?new T.LineSegments(g,new T.LineBasicMaterial({color,transparent:true,opacity,depthWrite:false})):new T.Points(g,new T.PointsMaterial({color,size,transparent:true,opacity,depthWrite:false,sizeAttenuation:true,map:disc(),alphaTest:.02}));
  o.frustumCulled=false;st.scene.add(o);const L=Math.hypot(...speed),dir=speed.map(v=>v/L*streak);
  return t=>{const c=st.cam.position;for(let i=0;i<n;i++){const q=P[i],sw=streak?0:.5*Math.sin(t*1.3+q[3]);const x=c.x-box[0]/2+wrap(q[0]+speed[0]*q[4]*t+sw-c.x+box[0]/2,box[0]),y=c.y-box[1]/2+wrap(q[1]+speed[1]*q[4]*t-c.y+box[1]/2,box[1]),z=c.z-box[2]/2+wrap(q[2]+speed[2]*q[4]*t-c.z+box[2]/2,box[2]);
    if(streak)a.set([x,y,z,x-dir[0],y-dir[1],z-dir[2]],i*6);else a.set([x,y,z],i*3)}g.attributes.position.needsUpdate=true}}
let D;function disc(){if(D)return D;const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d'),g=x.createRadialGradient(32,32,2,32,32,31);g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(.4,'rgba(255,255,255,.55)');g.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=g;x.fillRect(0,0,64,64);return D=new T.CanvasTexture(c)}
// camp fire seen from the water: flickering glow, light on the ground, reflection streak on the sea
export function makeFire(st,[x,y,z],k=1,ph=0){const add=(s,sx,sy,op,c,oz)=>{const o=new T.Sprite(new T.SpriteMaterial({map:disc(),color:c,transparent:true,opacity:op,blending:T.AdditiveBlending,depthWrite:false}));o.position.set(x,y,z+oz);o.scale.set(sx*k,sy*k,1);st.scene.add(o);return o};
  const a=add(0,3.2,4.6,1,'#ffd27a',1.6),b=add(0,15,12,.55,'#ff7a22',2.2),l=new T.PointLight('#ff8a35',900*k,75,1.7);l.position.set(x,y,z+4);st.scene.add(l);
  return t=>{const f=.82+.18*Math.sin(t*11+ph)+.12*Math.sin(t*23.7+ph*2);a.scale.set(3.0*k*f,4.8*k*(.9+.2*Math.sin(t*9+ph)),1);b.material.opacity=.5*f;l.intensity=900*k*f}}
