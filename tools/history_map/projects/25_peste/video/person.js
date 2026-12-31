const INK='#24170f';
const path=(g,f,fill,lw=6)=>{g.beginPath();f();if(fill){g.fillStyle=fill;g.fill()}if(lw){g.strokeStyle=INK;g.lineWidth=lw;g.stroke()}};
const line=(g,p,lw,col=INK)=>{g.beginPath();p.forEach((q,i)=>i?g.lineTo(...q):g.moveTo(...q));g.strokeStyle=col;g.lineWidth=lw;g.stroke()};
const limb=(g,p,lw,col)=>{line(g,p,lw+9);line(g,p,lw,col)};
function person(g,o,ph,amt,arm,mood,blink){
 const bob=Math.abs(Math.sin(ph))*9*amt,sw=Math.sin(ph)*38*amt,Y=y=>y-bob;g.lineJoin=g.lineCap='round';
 for(const s of[-1,1]){const fx=200+s*28+s*sw,l=Math.max(0,Math.cos(ph)*s)*24*amt;limb(g,[[200+s*22,Y(380)],[200+s*30+s*sw*.45,438-l*.6],[fx,478-l]],13,o.pants);
  path(g,()=>{g.moveTo(fx-16,458-l);g.lineTo(fx+10,458-l);g.quadraticCurveTo(fx+44,478-l,fx+34,492-l);g.lineTo(fx-16,492-l);g.closePath()},o.boot);line(g,[[fx-14,468-l],[fx+9,468-l]],6,o.trim)}
 limb(g,[[162,Y(285)],[130+sw*.4,Y(338)],[134+sw*.8,Y(382)]],17,o.dark);path(g,()=>g.arc(134+sw*.8,Y(390),12,0,7),o.skin,5);
 if(o.cape)path(g,()=>{g.moveTo(158,Y(262));g.quadraticCurveTo(100,Y(350),96-sw*.3,Y(440));g.lineTo(178,Y(415));g.closePath()},o.cape);
 const body=()=>{g.moveTo(160,Y(258));g.quadraticCurveTo(200,Y(244),240,Y(258));g.quadraticCurveTo(262,Y(320),276,Y(408));g.quadraticCurveTo(200,Y(432),124,Y(408));g.quadraticCurveTo(138,Y(320),160,Y(258))};
 path(g,body,o.coat,0);g.save();g.beginPath();body();g.clip();
 g.fillStyle='rgba(40,10,0,.22)';g.beginPath();g.moveTo(110,Y(240));g.lineTo(178,Y(240));g.quadraticCurveTo(160,Y(330),180,Y(440));g.lineTo(100,Y(440));g.fill();
 if(o.pattern)for(let y=270;y<420;y+=34)for(let x=130+(y%68?17:0);x<280;x+=34){g.fillStyle=o.trim;g.beginPath();g.moveTo(x,Y(y-8));g.lineTo(x+7,Y(y));g.lineTo(x,Y(y+8));g.lineTo(x-7,Y(y));g.fill()}
 if(o.armor){g.fillStyle='#aeb6bd';g.fillRect(130,Y(255),140,100);g.strokeStyle='#5d666e';g.lineWidth=3;for(let y=270;y<356;y+=17)for(let x=136+(y%34?9:0);x<272;x+=18){g.beginPath();g.arc(x,Y(y),9,0,Math.PI);g.stroke()}}
 g.fillStyle=o.trim;g.fillRect(100,Y(396),200,13);g.restore();path(g,body,null);
 line(g,[[176,Y(258)],[206,Y(300)],[200,Y(352)]],12,o.trim);if(!o.armor)line(g,[[226,Y(258)],[206,Y(300)]],12,o.trim);
 path(g,()=>g.roundRect(142,Y(346),118,20,8),o.sash,5);line(g,[[232,Y(362)],[240,Y(402)]],11,o.sash);path(g,()=>g.arc(206,Y(356),11,0,7),'#f0c44c',5);
 if(o.woman){for(const x of[136,262]){limb(g,[[x,Y(200)],[x-(x<200?8:-8),Y(268)],[x,Y(316)]],17,o.hair)}}
 const head=()=>g.ellipse(202,Y(178),84,82,0,0,7);path(g,head,o.skin,0);g.save();g.beginPath();head();g.clip();g.fillStyle='rgba(140,60,30,.18)';g.beginPath();g.ellipse(132,Y(196),52,96,0,0,7);g.fill();g.restore();path(g,head,null,8);
 path(g,()=>g.arc(132,Y(188),17,.9,5.3),o.skin,5);
 path(g,()=>{g.moveTo(122,Y(166));g.quadraticCurveTo(116,Y(92),200,Y(96));g.quadraticCurveTo(276,Y(94),284,Y(150));g.quadraticCurveTo(240,Y(122),200,Y(128));g.quadraticCurveTo(160,Y(128),146,Y(170));g.quadraticCurveTo(140,Y(200),128,Y(208));g.closePath()},o.hair);
 for(const x of[204,254]){if(blink)line(g,[[x-10,Y(170)],[x+10,Y(170)]],5);else{path(g,()=>g.ellipse(x,Y(170),12,14,0,0,7),'#fff',4);g.fillStyle=INK;g.beginPath();g.arc(x+3,Y(172),7,0,7);g.fill();g.fillStyle='#fff';g.beginPath();g.arc(x+5,Y(169),2.5,0,7);g.fill()}line(g,[[x-15,Y(146-mood*6+(x<220?0:2))],[x+13,Y(147-mood*3)]],8,o.hair)}
 line(g,[[232,Y(180)],[246,Y(196)],[230,Y(200)]],4);g.fillStyle='rgba(225,90,70,.35)';g.beginPath();g.ellipse(180,Y(200),17,10,0,0,7);g.fill();
 if(o.beard){path(g,()=>{g.moveTo(140,Y(196));g.quadraticCurveTo(156,Y(290),220,Y(292));g.quadraticCurveTo(274,Y(276),284,Y(196));g.quadraticCurveTo(230,Y(232),140,Y(196))},o.hair);path(g,()=>{g.moveTo(232,Y(208));g.quadraticCurveTo(200,Y(202),184,Y(222));g.quadraticCurveTo(216,Y(228),232,Y(214));g.quadraticCurveTo(250,Y(228),280,Y(220));g.quadraticCurveTo(262,Y(202),232,Y(208))},o.hair,4)}
 if(mood>.5)path(g,()=>{g.moveTo(206,Y(222));g.quadraticCurveTo(230,Y(252),254,Y(218));g.quadraticCurveTo(230,Y(228),206,Y(222))},'#8c2b28',5);else line(g,[[212,Y(224)],[232,Y(228)],[250,Y(221)]],5);
 const h=o.hat;
 if(h==='cap'){path(g,()=>{g.moveTo(120,Y(128));g.quadraticCurveTo(134,Y(38),236,Y(22));g.quadraticCurveTo(282,Y(30),262,Y(50));g.quadraticCurveTo(292,Y(78),288,Y(128));g.closePath()},o.hatc);limb(g,[[122,Y(128)],[286,Y(128)]],18,o.trim)}
 if(h==='wrap'){path(g,()=>g.ellipse(202,Y(108),100,50,0,0,7),o.hatc);for(let i=0;i<5;i++)line(g,[[118+i*30,Y(136-i%2*8)],[156+i*30,Y(70)]],4,'rgba(60,30,10,.55)');path(g,()=>g.arc(232,Y(100),12,0,7),'#d8402f',5)}
 if(h==='helm'){path(g,()=>{g.moveTo(116,Y(134));g.quadraticCurveTo(128,Y(56),202,Y(40));g.quadraticCurveTo(276,Y(56),290,Y(134));g.closePath()},'#b9c2ca');line(g,[[150,Y(108)],[196,Y(60)]],7,'#eef3f7');limb(g,[[118,Y(132)],[288,Y(132)]],14,'#c99a3a');line(g,[[202,Y(40)],[202,Y(8)]],10);path(g,()=>{g.moveTo(204,Y(8));g.quadraticCurveTo(150,Y(2),128,Y(40));g.quadraticCurveTo(168,Y(34),204,Y(34))},'#c0392b',5)}
 if(h==='scarf'){path(g,()=>{g.moveTo(112,Y(216));g.quadraticCurveTo(96,Y(74),202,Y(76));g.quadraticCurveTo(300,Y(82),290,Y(158));g.quadraticCurveTo(250,Y(110),190,Y(116));g.quadraticCurveTo(140,Y(134),146,Y(230));g.closePath()},o.hatc);limb(g,[[150,Y(118)],[280,Y(128)]],9,o.trim)}
 if(h==='fur'){path(g,()=>g.roundRect(128,Y(60),150,62,28),o.hatc);limb(g,[[120,Y(124)],[288,Y(124)]],30,'#6a4a34')}
 const ex=252+arm*36,ey=Y(336-arm*64),hx=258+arm*72,hy=Y(390-arm*176);limb(g,[[236,Y(282)],[ex,ey],[hx,hy]],19,o.coat);line(g,[[(ex+hx)/2-9,(ey+hy)/2+7],[(ex+hx)/2+11,(ey+hy)/2-7]],9,o.trim);
 if(o.spear){limb(g,[[hx,hy-190],[hx,Y(484)]],6,'#8a5a30');path(g,()=>{g.moveTo(hx,hy-244);g.lineTo(hx+15,hy-192);g.lineTo(hx-15,hy-192);g.closePath()},'#dde4ea',5)}
 path(g,()=>g.arc(hx,hy,15,0,7),o.skin,5);
 if(o.basket){path(g,()=>{g.moveTo(hx-34,hy+2);g.lineTo(hx+34,hy+2);g.lineTo(hx+24,hy+42);g.lineTo(hx-24,hy+42);g.closePath()},'#b07b3e',5);for(let i=0;i<3;i++)path(g,()=>g.arc(hx-18+i*18,hy-4,11,0,7),['#d8402f','#e8b93f','#e0772a'][i],4)}
}
export {INK,path,line,limb,person};
