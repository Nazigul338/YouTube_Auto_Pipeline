// "Magallanes–Elcano": two shots, each with its own light. departure = five ships at first light; return = the last ship, worn, at dusk.
import {T,makeStage,mix,ss} from '../kit/base.js';import {makeOcean} from '../kit/ocean.js';import {makeNaoKit} from '../kit/nao.js';
export const shots={
 departure:{mood:{sun:[.36,-.74,.34],zenith:'#2c5f94',horizon:'#d9c9ae',glow:'#ffc37a',cloud:.55,haze:.0017,sunColor:'#ffe0b0',sunPower:4.6,fillSky:'#a9c8e6',fillGround:'#2c5560',fillPower:1.15,exposure:.92,shadow:26},
  build(st){const sea=makeOcean(st,{height:.62,deep:'#062c42',scatter:'#1c7d8c',foam:.65,ships:5}),kit=makeNaoKit(st);
   const F=[[0,0,1],[-34,27,2],[-72,-13,3],[-98,44,4],[-138,12,5]].map(([x,y,s])=>({x,y,n:kit({seed:s,crew:s===1?9:4})}));F.forEach(f=>st.scene.add(f.n.obj));const V=4.2;
   return(t,D)=>{const u=t/D;F.forEach((f,i)=>{const x=f.x+V*t,y=f.y,r=sea.ride(x,y,1,0,t);f.n.obj.position.set(x,y,r.z);f.n.obj.rotation.set(r.roll+.05,r.pitch,0,'ZYX');f.n.update(t);sea.setShip(i,x,y,1,0,V)});
    const L=V*t;st.lightAt([L,0,8]);const e=ss(0,1,u);const p=[L+mix(33,25,e),mix(-32,-29,e),mix(2.6,4.4,e)];p[2]=Math.max(p[2],sea.heightAt(p[0],p[1],t)+1.6);
    st.aim(p,[L+mix(-7,-5,e),mix(5,3,e),mix(8.6,8.4,e)],st.tall?58:46,.008*Math.sin(t*1.3));sea.center(L,0)}}},
 return:{mood:{sun:[-.93,.30,.115],zenith:'#3a4a68',horizon:'#e2a06a',glow:'#ff8a3c',cloud:.72,haze:.0024,sunColor:'#ffb070',sunPower:4.0,fillSky:'#a08a9c',fillGround:'#40404a',fillPower:2.0,exposure:.95,shadow:22},
  build(st){const sea=makeOcean(st,{height:.42,wind:[1,-.4],deep:'#0d2030',scatter:'#3a5f62',foam:.45,ships:1,seed:9}),n=makeNaoKit(st)({worn:true,seed:8,crew:10});st.scene.add(n.obj);const V=2.6;
   return(t,D)=>{const e=ss(0,1,t/D),x=V*t,r=sea.ride(x,0,1,0,t);n.obj.position.set(x,0,r.z-.25);n.obj.rotation.set(r.roll*1.1-.04,r.pitch,0,'ZYX');n.update(t);sea.setShip(0,x,0,1,0,V);st.lightAt([x,0,7]);
    const a=mix(-.62,-.98,e),d=mix(43,37,e);st.aim([x+Math.cos(a)*d,Math.sin(a)*d,mix(6.5,4.4,e)],[x+1,0,mix(8.4,7.8,e)],st.tall?52:38,.006*Math.sin(t*1.1));sea.center(x,0)}}},
};
