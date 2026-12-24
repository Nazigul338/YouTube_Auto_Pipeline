// Shared base for selected 3D scenes: deterministic noise, sky, haze, camera, weathered materials.
import * as T from 'three';
export {T};
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), ss=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)}, mix=(a,b,k)=>a+(b-a)*k, fr=x=>x-Math.floor(x);
export const rng=seed=>{let s=seed>>>0;return()=>{s=Math.imul(s^s>>>15,1|s);s^=s+Math.imul(s^s>>>7,61|s);return((s^s>>>14)>>>0)/4294967296}};
export const GLSL_NOISE=`
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float f3(vec3 p){return .5*n3(p)+.25*n3(p*2.03+7.)+.125*n3(p*4.1+3.)+.0625*n3(p*8.3+1.);}`;
// one sky function for dome, water reflections and haze, so everything agrees on the light
export const GLSL_SKY=`uniform vec3 uSun,uZen,uHor,uGlow;uniform float uCloud,uTime,uDens;
vec3 skyBase(vec3 v){float h=max(v.z,0.);vec3 c=mix(uHor,uZen,pow(smoothstep(0.,.62,h),.62));float s=max(dot(v,uSun),0.);return c+uGlow*(pow(s,5.)*.30+pow(s,40.)*.55);}
vec3 haze(vec3 col,vec3 w){vec3 d=w-cameraPosition;float l=length(d);vec3 v=d/l;v.z=max(v.z,.0);return mix(col,skyBase(normalize(v)),clamp(1.-exp(-l*uDens),0.,.985));}`;
export function makeStage(W,H,mood){
  const U={uSun:{value:new T.Vector3(...mood.sun).normalize()},uZen:{value:new T.Color(mood.zenith)},uHor:{value:new T.Color(mood.horizon)},uGlow:{value:new T.Color(mood.glow)},uCloud:{value:mood.cloud??.5},uTime:{value:0},uDens:{value:mood.haze??.0016}};
  const scene=new T.Scene(),rend=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
  rend.setSize(W,H);rend.shadowMap.enabled=true;rend.shadowMap.type=T.PCFSoftShadowMap;rend.toneMapping=T.ACESFilmicToneMapping;rend.toneMappingExposure=mood.exposure??1;
  document.body.style.margin=0;document.body.appendChild(rend.domElement);
  const cam=new T.PerspectiveCamera(34,W/H,.2,6000);cam.up.set(0,0,1);
  const sun=new T.DirectionalLight(mood.sunColor,mood.sunPower);sun.castShadow=true;sun.shadow.mapSize.set(4096,4096);const r=mood.shadow??24;Object.assign(sun.shadow.camera,{left:-r,right:r,top:r,bottom:-r,near:1,far:220});sun.shadow.bias=-.0005;sun.shadow.normalBias=.03;scene.add(sun,sun.target);
  const hem=new T.HemisphereLight(mood.fillSky,mood.fillGround,mood.fillPower);hem.position.set(0,0,1);scene.add(hem);
  const sky=new T.Mesh(new T.SphereGeometry(4000,64,40),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,uniforms:U,vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
   fragmentShader:`varying vec3 d;${GLSL_NOISE}${GLSL_SKY}
   void main(){vec3 v=normalize(d);vec3 c=skyBase(v);float h=max(v.z,0.);vec2 q=v.xy/(h+.16);
    float a=f3(vec3(q*vec2(.9,1.5)+uTime*.010,1.));float b=f3(vec3(q*2.6-uTime*.006,4.));float cl=smoothstep(.62-.30*uCloud,.92-.22*uCloud,a+.32*b)*smoothstep(.0,.14,h);
    float s=max(dot(v,uSun),0.);float edge=f3(vec3(q*vec2(.9,1.5)+uSun.xy*.16+uTime*.010,1.));vec3 lit=mix(uHor*1.05,vec3(1.)*.95+uGlow*.4,clamp(.45+(a-edge)*2.6,0.,1.))+uGlow*pow(s,4.)*.35;vec3 sh=mix(uZen,uHor,.45)*.72;
    c=mix(c,mix(sh,lit,clamp(.55+(a-edge)*3.,0.,1.)),cl*.82);c+=uGlow*smoothstep(.99955,.9998,dot(v,uSun))*6.*(1.-cl*.6);
    gl_FragColor=vec4(c,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}`}));sky.frustumCulled=false;sky.renderOrder=-10;scene.add(sky);
  const aim=(p,q,fov,roll=0)=>{cam.position.set(...p);cam.fov=fov;cam.up.set(0,0,1);cam.lookAt(...q);if(roll)cam.rotateZ(roll);cam.updateProjectionMatrix();cam.updateMatrixWorld()};
  const lightAt=c=>{sun.target.position.set(...c);sun.position.set(...c).addScaledVector(U.uSun.value,110)};
  return{scene,rend,cam,sun,U,aim,lightAt,draw(t){U.uTime.value=t;sky.position.copy(cam.position);rend.render(scene,cam)}};
}
// standard material + procedural surface + common haze. `body` may change diffuseColor, rough and bmp (bump, metres)
export function surface(stage,{color='#888',rough=.85,metal=0,side=T.FrontSide,body='',key,vars='',glow=''}){
  const m=new T.MeshStandardMaterial({color,roughness:rough,metalness:metal,side,vertexColors:/vColor/.test(body)});
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,stage.U);
   s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW,vO;varying vec2 vT;').replace('#include <project_vertex>','#include <project_vertex>\nvec4 wp=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nwp=instanceMatrix*wp;\n#endif\nvW=(modelMatrix*wp).xyz;vO=position;vT=uv;');
   s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec3 vW,vO;varying vec2 vT;float bmp=0.;${GLSL_NOISE}${GLSL_SKY}${vars}`)
    .replace('#include <color_fragment>','#include <color_fragment>\n'+body)
    .replace('#include <normal_fragment_maps>',`{vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition);vec3 r1=cross(sy,normal),r2=cross(normal,sx);float dt=dot(sx,r1);vec3 g=sign(dt)*(dFdx(bmp)*r1+dFdy(bmp)*r2);normal=normalize(max(abs(dt),1e-9)*normal-g);}`)
    .replace('#include <opaque_fragment>',glow+'\n#include <opaque_fragment>\ngl_FragColor.rgb=haze(gl_FragColor.rgb,vW);')};
  m.customProgramCacheKey=()=>key+side;return m}
