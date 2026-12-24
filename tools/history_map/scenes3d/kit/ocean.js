// Open sea: the same waves move the water surface (GPU) and carry the ships (CPU).
import {T,GLSL_NOISE,GLSL_SKY,rng} from './base.js';
export function makeOcean(stage,{wind=[1,.25],height=.55,deep='#06283a',scatter='#1f7f86',foam=.5,seed=3,ships=5}){
  const R=rng(seed),a0=Math.atan2(wind[1],wind[0]),waves=[];
  [[46,1],[31,.72],[19,.46],[12.5,.3],[7.6,.17],[4.7,.1]].forEach(([L,k],i)=>{const a=a0+(R()-.5)*(i<2?.5:1.5),q=2*Math.PI/L;waves.push([Math.cos(a)*q,Math.sin(a)*q,height*k*.62,Math.sqrt(9.81*q),R()*6.28])});
  const N=waves.length,wv=waves.map(w=>new T.Vector4(w[0],w[1],w[2],w[3])),ph=waves.map(w=>w[4]);
  const heightAt=(x,y,t)=>{let z=0;for(const w of waves)z+=w[2]*Math.sin(w[0]*x+w[1]*y-w[3]*t+w[4]);return z};
  const wake=Array.from({length:ships},()=>new T.Vector4(0,0,1,0)),wakeW=Array.from({length:ships},()=>new T.Vector2(26,7));
  const n=420,p=[],ix=[];const m=i=>{const u=i/n*2-1;return Math.sign(u)*(Math.abs(u)*70+Math.pow(Math.abs(u),5)*3300)};
  for(let j=0;j<=n;j++)for(let i=0;i<=n;i++)p.push(m(i),m(j),0);for(let j=0;j<n;j++)for(let i=0;i<n;i++){const a=j*(n+1)+i;ix.push(a,a+1,a+n+2,a,a+n+2,a+n+1)}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(ix);
  const mat=new T.ShaderMaterial({uniforms:{...stage.U,uW:{value:wv},uP:{value:ph},uOff:{value:new T.Vector2()},uDeep:{value:new T.Color(deep)},uScat:{value:new T.Color(scatter)},uFoam:{value:foam},uWake:{value:wake},uWakeS:{value:wakeW}},
   vertexShader:`uniform vec4 uW[${N}];uniform float uP[${N}];uniform float uTime;uniform vec2 uOff;varying vec3 vP;void main(){vec3 q=position;q.xy+=uOff;float l=length(position.xy);float k=1.-smoothstep(500.,1600.,l);float z=0.;for(int i=0;i<${N};i++)z+=uW[i].z*sin(dot(uW[i].xy,q.xy)-uW[i].w*uTime+uP[i]);q.z=z*k;vP=q;gl_Position=projectionMatrix*viewMatrix*vec4(q,1.);}`,
   fragmentShader:`varying vec3 vP;uniform vec4 uW[${N}];uniform float uP[${N}];uniform vec3 uDeep,uScat;uniform float uFoam;uniform vec4 uWake[${ships}];uniform vec2 uWakeS[${ships}];${GLSL_NOISE}${GLSL_SKY}
   void main(){vec3 V=cameraPosition-vP;float ds=length(V);V/=ds;vec2 g=vec2(0.);float z=0.;
    for(int i=0;i<${N};i++){float a=dot(uW[i].xy,vP.xy)-uW[i].w*uTime+uP[i];g+=uW[i].xy*uW[i].z*cos(a);z+=uW[i].z*sin(a);}
    float nf=exp(-ds*.006),nn=exp(-ds*.03);vec2 q=vP.xy;float e=.09;
    #define RIP(o) (n3(vec3((q+o)*.9+vec2(uTime*.55,uTime*.2),uTime*.55))*.42+n3(vec3((q+o)*2.3-vec2(uTime*.4,uTime*.7),uTime*.9))*.20)
    #define RIPS(o) (n3(vec3((q+o)*6.5+vec2(uTime*1.1,-uTime*.6),uTime*1.6))*.05)
    float r0=RIP(vec2(0.))+RIPS(vec2(0.))*nn;g+=vec2(RIP(vec2(e,0.))+RIPS(vec2(e,0.))*nn-r0,RIP(vec2(0.,e))+RIPS(vec2(0.,e))*nn-r0)/e*(.10+.42*nf);
    vec3 n=normalize(vec3(-g*mix(.45,1.,nf),1.));float F=.02+.98*pow(1.-max(dot(n,V),0.),5.);F=min(F,.86);
    vec3 r=reflect(-V,n);r.z=abs(r.z);vec3 sk=skyBase(normalize(r));
    float crest=smoothstep(-.4,1.3,z/(${(height*1.5).toFixed(2)}));float back=pow(max(dot(-V,normalize(vec3(uSun.xy,.0)+1e-4)),0.),2.);
    vec3 body=mix(uDeep,uScat,crest*(.32+.40*back)+.10*max(dot(n,uSun),0.));vec3 c=mix(body,sk,F);
    vec3 hv=normalize(uSun+V);float sp=pow(max(dot(n,hv),0.),mix(260.,900.,nn));c+=uGlow*sp*mix(1.6,4.5,nn);
    float cap=smoothstep(.70,1.08,z/(${height.toFixed(2)}*1.35)+.35*f3(vec3(q*.35,uTime*.2))),tex=f3(vec3(q*1.7+vec2(uTime*.3,0.),uTime*.25));float fo=cap*smoothstep(.40,.72,tex+.18*cap)*uFoam;
    for(int i=0;i<${ships};i++){vec2 d=q-uWake[i].xy;vec2 f=uWake[i].zw;float s=length(f);if(s<.01)continue;f/=s;float x=dot(d,f),y=dot(d,vec2(-f.y,f.x));float L=uWakeS[i].x,B=uWakeS[i].y;float ay=abs(y);
      float hull=B*.5*sqrt(max(0.,1.-pow(clamp(x/(L*.52),-1.,1.),2.)));float side=smoothstep(1.5,.0,abs(ay-hull-.25))*step(abs(x),L*.52)*smoothstep(-L*.6,L*.45,x);
      float bow=smoothstep(2.6,0.,abs(ay-(B*.18+(L*.5-x)*.23)))*smoothstep(L*.53,L*.42,x)*smoothstep(-L*1.1,L*.35,x);
      float aft=-x-L*.42;float st=step(0.,aft)*smoothstep(B*.55+aft*.10,B*.12,ay)*exp(-aft*.022);
      float arm=step(0.,aft)*smoothstep(1.4+aft*.03,0.,abs(ay-(B*.5+aft*.2)))*exp(-aft*.028);
      float t2=f3(vec3(vec2(x+uTime*s*.9,y)*1.25,uTime*.5));fo+=(side*1.1+bow*.95+st*.72+arm*.5)*smoothstep(.30,.66,t2+.12)*1.05;}
    fo=clamp(fo,0.,1.)*exp(-ds*.0022);float li=.55+.45*max(dot(n,uSun),0.);c=mix(c,(uHor*.45+vec3(.52)+uGlow*.16)*li,fo*.88);
    c=haze(c,vP);gl_FragColor=vec4(c,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}`});
  const mesh=new T.Mesh(g,mat);mesh.frustumCulled=false;stage.scene.add(mesh);
  return{heightAt,mesh,center(x,y){mat.uniforms.uOff.value.set(Math.round(x*2)/2,Math.round(y*2)/2)},setShip(i,x,y,hx,hy,speed,L=26,B=7){wake[i].set(x,y,hx*speed,hy*speed);wakeW[i].set(L,B)},
   // pitch/roll/heave of a hull of length L, beam B at x,y with heading (hx,hy)
   ride(x,y,hx,hy,t,L=26,B=7){const f=heightAt(x+hx*L*.36,y+hy*L*.36,t),a=heightAt(x-hx*L*.36,y-hy*L*.36,t),l=heightAt(x-hy*B*.5,y+hx*B*.5,t),r=heightAt(x+hy*B*.5,y-hx*B*.5,t),c=heightAt(x,y,t);return{z:(f+a+l+r+2*c)/6*.8,pitch:-Math.atan2(f-a,L*.72)*.75,roll:Math.atan2(l-r,B)*.45}}};
}
