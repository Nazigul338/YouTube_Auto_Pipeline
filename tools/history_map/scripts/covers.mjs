// Long-video covers in three styles (terrain map / dark map / countryballs): node covers.mjs [outDir] [name-filter]
// Needs in the current folder: npm i world-atlas d3-geo topojson-client (and playwright with Chromium).
import fs from 'fs';import path from 'path';import {createRequire} from 'module';
const req=createRequire(path.join(process.cwd(),'x.js'));const glob=createRequire('/tmp/x.js');
const need=n=>{try{return req(n)}catch{return glob(n)}};
const {geoMercator,geoOrthographic,geoPath}=need('d3-geo'),{feature}=need('topojson-client'),{chromium}=need('playwright');
const H=new URL('../public',import.meta.url).pathname,b64=f=>fs.readFileSync(f).toString('base64');
const atlas=r=>feature(JSON.parse(fs.readFileSync(req.resolve(`world-atlas/countries-${r}.json`))),'countries').features;
const C50=atlas('50m'),C10=atlas('10m');
const font=`<style>@font-face{font-family:D;src:url(data:font/ttf;base64,${b64(H+'/fonts/MapDisplay.ttf')})}text{font-family:D;font-weight:700}</style>`;
const svg=b=>`<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">${font}${b}</svg>`;
const merc=(c,s,at)=>{const p=geoMercator().center(c).scale(s).translate(at).clipExtent([[-30,-30],[1310,750]]);return {p,d:f=>f.map(x=>geoPath(p)(x)||'').join('')}};
const ids=(C,...i)=>C.filter(f=>i.includes(f.id));
// ---- shared drawing
const relief=(id,freq,seed,depth)=>`<filter id="${id}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="${freq}" numOctaves="6" seed="${seed}"/><feDiffuseLighting surfaceScale="${depth}" diffuseConstant="1.15" lighting-color="#fff"><feDistantLight azimuth="315" elevation="50"/></feDiffuseLighting></filter>`;
let cid=0;
const shaded=(d,fill,filt,op=.85)=>{const c='cl'+(++cid);return `<clipPath id="${c}"><path d="${d}"/></clipPath><g clip-path="url(#${c})" style="isolation:isolate"><rect width="1280" height="720" fill="${fill}"/><rect width="1280" height="720" filter="url(#${filt})" opacity="${op}" style="mix-blend-mode:multiply"/></g>`};
const lifted=(d,fill,edge='#fff',w=6)=>`<path d="${d}" fill="#000" opacity=".4" transform="translate(9 12)"/>${shaded(d,fill,'u',.55)}<path d="${d}" fill="none" stroke="${edge}" stroke-width="${w}" stroke-linejoin="round"/>`;
const terrain=(d,{sea='#4FA3A8',shore='#9FE0DC',land='#D9CF8E',line='#6b6a45'}={})=>`<defs>${relief('t','0.012',7,9)}${relief('u','0.016',3,7)}</defs><rect width="1280" height="720" fill="${sea}"/><path d="${d}" fill="none" stroke="${shore}" stroke-width="16" opacity=".55"/>${shaded(d,land,'t')}<path d="${d}" fill="none" stroke="${line}" stroke-width="1.4"/>`;
const dark=(d,{sea='#0B2440',land='#47604A'}={})=>`<defs>${relief('t','0.014',11,8)}${relief('u','0.016',3,7)}<radialGradient id="v"><stop offset="55%" stop-color="#000" stop-opacity="0"/><stop offset="100%" stop-color="#000" stop-opacity=".7"/></radialGradient></defs><rect width="1280" height="720" fill="${sea}"/><path d="${d}" fill="none" stroke="#2f6b93" stroke-width="12" opacity=".5"/>${shaded(d,land,'t')}<path d="${d}" fill="none" stroke="#8fa58c" stroke-width="1.2" opacity=".7"/>`;
const vignette='<rect width="1280" height="720" fill="url(#v)"/>';
const T=(x,y,t,size,fill,w,{stroke='#000',sw=16,anchor='middle'}={})=>`<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" stroke-linejoin="round" paint-order="stroke" text-anchor="${anchor}"${w?` textLength="${w}" lengthAdjust="spacingAndGlyphs"`:''}>${t}</text>`;
const box=(x,y,w,t,fill,size=92,bg='#0d0d0f')=>`<rect x="${x}" y="${y}" width="${w}" height="${size*1.27}" fill="${bg}"/>${T(x+w/2,y+size*.99,t,size,fill,w-56,{sw:0})}`;
const head=(x,y,a,c,s=1)=>`<path transform="translate(${x} ${y}) rotate(${a}) scale(${s})" d="M0 0 L-70 -42 L-58 0 L-70 42 Z" fill="${c}" stroke="#000" stroke-opacity=".35" stroke-width="3"/>`;
const curve=(d,c,w=24,dash='')=>`<path d="${d}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="${w+8}" stroke-linecap="round" transform="translate(5 8)" ${dash?`stroke-dasharray="${dash}"`:''}/><path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" ${dash?`stroke-dasharray="${dash}"`:''}/>`;
const route=(p,pts)=>pts.map((q,i)=>(i?'L':'M')+p(q).map(v=>v.toFixed(1))).join(' ');
// ---- flags (drawn in a -135..135 square)
const R=(x,y,w,h,f)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}"/>`;
const star=(x,y,r,f)=>`<polygon points="${Array.from({length:10},(_,i)=>{const a=-Math.PI/2+i*Math.PI/5,q=i%2?r*.42:r;return `${x+q*Math.cos(a)},${y+q*Math.sin(a)}`}).join(' ')}" fill="${f}"/>`;
const FLAG={
 es:R(-135,-135,270,270,'#C8102E')+R(-135,-62,270,124,'#FFC400')+'<path d="M-92 -22 h34 v34 q-17 22 -34 0 Z" fill="#C8102E" stroke="#7a4a00" stroke-width="4"/>',
 pt:R(-135,-135,270,270,'#D8202A')+R(-135,-135,105,270,'#046A38')+'<circle cx="-30" cy="28" r="36" fill="#FFD100"/><circle cx="-30" cy="28" r="18" fill="#D8202A"/>',
 fr:R(-135,-135,90,270,'#0055A4')+R(-45,-135,90,270,'#fff')+R(45,-135,90,270,'#EF4135'),
 us:R(-135,-135,270,270,'#fff')+Array.from({length:7},(_,i)=>R(-135,-135+i*42,270,21,'#B22234')).join('')+R(-135,-135,150,126,'#3C3B6E')+Array.from({length:9},(_,i)=>star(-100+(i%3)*42,-100+Math.floor(i/3)*32,9,'#fff')).join(''),
 pa:R(-135,-135,270,270,'#fff')+R(0,-135,135,135,'#D21034')+R(-135,0,135,135,'#005293')+star(-62,-62,30,'#005293')+star(62,62,30,'#D21034'),
};
const EYES={angry:'<path d="M-72 -40 L-12 -12 Q-30 26 -58 6 Z"/><path d="M72 -40 L12 -12 Q30 26 58 6 Z"/>',
 worry:'<ellipse cx="-40" cy="-12" rx="27" ry="36"/><ellipse cx="40" cy="-12" rx="27" ry="36"/><path fill="none" d="M-72 -66 L-22 -82 M72 -66 L22 -82"/>',
 side:'<path d="M-72 -22 H-12 Q-14 20 -42 20 Q-70 20 -72 -22 Z"/><path d="M12 -22 H72 Q70 20 42 20 Q14 20 12 -22 Z"/>',
 shut:'<path fill="none" d="M-70 -34 L-18 -10 L-70 10 M70 -34 L18 -10 L70 10"/>'};
const ball=(x,y,r,f,eye,extra='')=>{const c='cl'+(++cid);return `<g transform="translate(${x} ${y}) scale(${r/130})"><ellipse cy="138" rx="120" ry="22" fill="#000" opacity=".35"/><clipPath id="${c}"><circle r="130"/></clipPath><g clip-path="url(#${c})">${FLAG[f]}<path d="M-130 20 Q0 190 130 20 L135 140 L-135 140 Z" fill="#000" opacity=".2"/></g><circle r="130" fill="none" stroke="#111" stroke-width="9"/><g fill="#fff" stroke="#111" stroke-width="7" stroke-linejoin="round" stroke-linecap="round">${EYES[eye]}</g>${extra}</g>`};
const burst=(cx,cy,Ro,r,n,f)=>`<polygon points="${Array.from({length:n*2},(_,i)=>{const a=i*Math.PI/n,q=i%2?r:Ro*(1-.25*((i*7)%5)/5);return `${cx+q*Math.cos(a)},${cy+q*Math.sin(a)}`}).join(' ')}" fill="${f}"/>`;
const sky=(a,b,c)=>`<defs>${relief('s','0.008',4,4)}<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${a}"/><stop offset=".65" stop-color="${b}"/><stop offset="1" stop-color="${c}"/></linearGradient><linearGradient id="or" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE45A"/><stop offset="1" stop-color="#FF6A13"/></linearGradient></defs><rect width="1280" height="720" fill="url(#bg)"/><rect width="1280" height="720" filter="url(#s)" opacity=".35" style="mix-blend-mode:multiply"/>`;
const ship=(x,y,s)=>`<g transform="translate(${x} ${y}) scale(${s})" stroke="#111" stroke-width="7" stroke-linejoin="round"><path d="M-150 20 H150 L105 95 H-105 Z" fill="#8a5a2b"/><path d="M-150 20 L-150 -25 H-85 V20 M150 20 L162 -12 H100 V20" fill="#a56c34"/><path d="M-55 20 V-170 M55 20 V-135" fill="none"/><path d="M-115 -145 Q-55 -120 5 -145 Q-20 -90 5 -35 Q-55 -10 -115 -35 Q-90 -90 -115 -145 Z" fill="#f3ead2"/><path d="M20 -115 Q60 -100 105 -115 Q88 -75 105 -30 Q60 -12 20 -30 Q38 -75 20 -115 Z" fill="#f3ead2"/><path d="M-78 -90 H-32 M-55 -113 V-55" stroke="#C8102E" stroke-width="13"/><path d="M-55 -170 l52 14 l-52 16 Z" fill="#C8102E"/></g>`;
const virus=(x,y,r,f='#7ED321')=>`<g transform="translate(${x} ${y})">${Array.from({length:12},(_,i)=>`<g transform="rotate(${i*30})" stroke="#111" stroke-width="${r*.07}"><path d="M0 ${-r*.9} V${-r*1.3}" fill="none"/><circle cy="${-r*1.34}" r="${r*.14}" fill="${f}"/></g>`).join('')}<circle r="${r}" fill="${f}" stroke="#111" stroke-width="${r*.09}"/>${[[-.35,-.3,.2],[.3,.1,.26],[-.15,.45,.14],[.42,-.42,.11]].map(([a,b,c])=>`<circle cx="${a*r}" cy="${b*r}" r="${c*r}" fill="#000" opacity=".22"/>`).join('')}</g>`;
const mask=`<g stroke="#111" stroke-width="6" stroke-linejoin="round"><path d="M-72 30 Q0 8 72 30 L62 92 Q0 118 -62 92 Z" fill="#eaf6ff"/><path d="M-72 34 L-126 4 M72 34 L126 4 M-62 90 L-118 52 M62 90 L118 52" fill="none"/><path d="M-52 55 Q0 40 52 55 M-48 78 Q0 66 48 78" fill="none" stroke-width="4"/></g>`;
const thermo=`<g transform="translate(62 62) rotate(35)" stroke="#111" stroke-width="6"><rect x="-10" y="-8" width="20" height="92" rx="10" fill="#fff"/><circle cy="92" r="19" fill="#E4212B"/><path d="M0 90 V30" stroke="#E4212B" stroke-width="7"/></g>`;
const mosquito=(x,y,s)=>`<g transform="translate(${x} ${y}) scale(${s}) rotate(-12)" stroke="#111" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"><g fill="#dff4ff" opacity=".9"><path d="M-10 -20 Q-90 -150 -130 -95 Q-110 -40 -10 -20 Z"/><path d="M15 -20 Q50 -165 110 -125 Q110 -55 15 -20 Z"/></g><g fill="none"><path d="M-30 15 L-80 75 L-90 130 M0 20 L-5 90 L-35 140 M30 15 L75 80 L70 135 M55 5 L125 55 L150 105"/><path d="M-85 0 L-160 60"/></g><ellipse cx="55" cy="0" rx="92" ry="30" fill="#5b4a43"/><path d="M45 -28 V28 M80 -26 V26 M112 -18 V18" stroke="#c9b8a8"/><circle cx="-55" cy="-4" r="38" fill="#3d322e"/><circle cx="-68" cy="-16" r="13" fill="#E4212B"/></g>`;
const flagpole=(x,y,f,w=170,h=104)=>{const c='cl'+(++cid);return `<rect x="${x-5}" y="${y-h-55}" width="10" height="${h+55}" fill="#e8e8e8"/><circle cx="${x}" cy="${y-h-57}" r="10" fill="#FFC928"/><clipPath id="${c}"><rect x="-135" y="-82" width="270" height="164"/></clipPath><g transform="translate(${x+5+w/2} ${y-h/2-50}) scale(${w/270} ${h/164})"><g clip-path="url(#${c})">${FLAG[f]}</g><rect x="-135" y="-82" width="270" height="164" fill="none" stroke="#fff" stroke-width="7"/></g>`};
const pin=(x,y,c='#FFD21F',r=16)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" stroke="#111" stroke-width="5"/>`;

// ---- voyage of 1519-1522 (rounded waypoints)
const OUT=[[-6.3,36.8],[-16,28],[-25,12],[-30,-5],[-43,-23],[-55,-36],[-66,-45],[-68,-52.5],[-76,-52],[-80,-35],[-100,-20],[-140,-10],[-175,5]];
const BACK=[[125,10],[127,1],[126,-9],[105,-20],[60,-38],[20,-37],[0,-20],[-22,5],[-25,28],[-6.3,36.8]];

export const COVERS={
// 18 · gripe española
'18_gripe_a_mapa':()=>{const {p,d}=merc([3,42],1900,[520,400]);const [x,y]=p([-3.7,40.3]);
 return terrain(d(C50),{land:'#CFC9A0'})+lifted(d(ids(C50,'724')),'#E4212B')+virus(x+10,y+5,50)+box(690,70,550,'LA GRIPE «ESPAÑOLA»','#fff',74)+box(690,166,550,'NO NACIÓ AQUÍ','#FF2D2D',96)+curve(`M930 320 C 930 560, 700 640, ${x+150} ${y+60}`,'#fff',26)+head(x+85,y+32,207,'#fff')},
'18_gripe_b_mundo':()=>{const {p,d}=merc([-30,28],330,[640,440]);const arc=(a,b,k)=>{const [x1,y1]=p(a),[x2,y2]=p(b);return `M${x1} ${y1} Q ${(x1+x2)/2} ${Math.min(y1,y2)-k} ${x2} ${y2}`};
 return dark(d(C50))+lifted(d(ids(C50,'840','250','724','826','356')),'#FFC928','#FFF2B0',3)+vignette+[[[-74,40],[-4,48],90],[[-4,44],[-17,15],20],[[0,50],[72,20],130],[[-80,30],[-70,-30],-60]].map(([a,b,k])=>curve(arc(a,b,k),'#B6FF3B',9,'20 15')+pin(...p(b),'#B6FF3B',13)).join('')+virus(...p([-4,44]),38)+T(640,148,'PEOR QUE LA GUERRA',120,'#fff',1190)+T(640,668,'50 MILLONES DE MUERTOS',70,'#FFC928',820,{sw:13})},
'18_gripe_c_balls':()=>sky('#10261f','#2e5b3c','#0e1a14')+burst(640,430,320,185,15,'#3f8f3a')+burst(640,430,220,130,13,'#9fd84a')+virus(640,420,120,'#63b81f')+ball(245,500,170,'es','worry',mask+thermo)+ball(985,520,135,'fr','side')+ball(1150,555,105,'us','side')+'<path d="M0 720 V650 Q640 600 1280 655 V720 Z" fill="#0b120e"/>'+T(640,170,'¿FUE ESPAÑA?',168,'url(#or)',1060,{stroke:'#111',sw:24}),
// 19 · canal de Panamá
'19_panama_a_mapa':()=>{const {p,d}=merc([-80,8.8],8800,[640,250]);const [ax,ay]=p([-79.95,9.45]),[bx,by]=p([-79.45,8.85]);
 return terrain(d(C10),{land:'#C9D08A'})+lifted(d(ids(C10,'591')),'#E4212B')+curve(`M${ax-30} ${ay-80} C ${ax-10} ${ay}, ${bx-40} ${by-30}, ${bx+12} ${by+45}`,'#FFD21F',24)+head(bx+50,by+90,50,'#FFD21F')+pin(ax,ay,'#fff')+pin(bx,by,'#fff')+T(ax-190,ay-90,'ATLÁNTICO',54,'#fff',0,{sw:12})+T(bx+210,by+120,'PACÍFICO',54,'#fff',0,{sw:12})+box(40,478,600,'ESTE PAÍS','#fff')+box(40,588,600,'ESTÁ TORCIDO','#FF2D2D')},
'19_panama_b_atajo':()=>{const {p,d}=merc([-95,0],360,[850,385]);const ny=[-74,40.7],sf=[-122.4,37.8];
 const horn=[ny,[-55,25],[-33,-5],[-45,-30],[-62,-52],[-68,-58],[-82,-50],[-78,-25],[-90,-2],[-118,25],sf],short=[ny,[-73,22],[-80,9],[-95,12],[-115,25],sf];
 return dark(d(C50))+lifted(d(ids(C50,'591')),'#FFC928','#fff',5)+vignette+curve(route(p,horn),'#FF3B30',9,'22 16')+curve(route(p,short),'#B6FF3B',13)+pin(...p(ny))+pin(...p(sf))+flagpole(...p([-80,8.8]),'pa',150,92)+T(48,215,'EL ATAJO',128,'#fff',520,{anchor:'start'})+T(48,375,'DE 80 KM',150,'#FFC928',520,{anchor:'start'})+T(48,478,'casi imposible',66,'#fff',0,{anchor:'start',sw:11})},
'19_panama_c_balls':()=>sky('#123a5c','#2f7d86','#0f2a22')+'<path d="M0 720 V560 L250 300 L520 640 L640 640 V720 Z" fill="#2f5d34" stroke="#111" stroke-width="7"/><path d="M1280 720 V540 L1010 290 L760 640 L640 640 V720 Z" fill="#387040" stroke="#111" stroke-width="7"/><path d="M520 640 L600 500 H680 L760 640 L800 720 H480 Z" fill="#35a6d6" stroke="#111" stroke-width="7"/>'+ship(640,575,.55)+mosquito(645,345,1.05)+ball(235,535,150,'fr','shut')+ball(1040,535,150,'us','side')+T(640,165,'FRANCIA FRACASÓ',152,'url(#or)',1180,{stroke:'#111',sw:24}),
// 21 · Magallanes y Elcano
'21_magallanes_a_mapa':()=>{const {p,d}=merc([-20,-2],330,[640,335]);
 return terrain(d(C50),{sea:'#3C87B5',shore:'#8FCBE8',land:'#D8C48A'})+lifted(d(ids(C50,'724')),'#E4212B','#fff',4)+curve(route(p,OUT),'#fff',11,'26 17')+curve(route(p,BACK.slice(2)),'#fff',11,'26 17')+head(...p([-9,35]),-25,'#fff',.8)+pin(...p([-6.3,36.8]),'#FFD21F',15)+ship(...p([-100,-20]),.42)+box(225,575,410,'SALIERON 5','#fff')+box(645,575,410,'VOLVIÓ 1','#FF2D2D')},
'21_magallanes_b_dia':()=>{const g=geoOrthographic().rotate([105,8]).scale(330).translate([925,385]).clipAngle(90),gp=geoPath(g);const d=C50.map(f=>gp(f)||'').join('');const line={type:'LineString',coordinates:OUT};
 const cal=`<g transform="translate(95 395) rotate(-7)"><rect width="300" height="270" rx="22" fill="#fff" stroke="#111" stroke-width="8"/><path d="M0 22 Q0 0 22 0 H278 Q300 0 300 22 V72 H0 Z" fill="#E4212B"/>${T(150,54,'1522',52,'#fff',0,{sw:0})}${T(150,232,'?',190,'#E4212B',0,{sw:0})}</g>`;
 return `<defs>${relief('t','0.014',11,8)}<radialGradient id="o" cx="40%" cy="35%"><stop offset="0" stop-color="#2b78a8"/><stop offset="1" stop-color="#082238"/></radialGradient></defs><rect width="1280" height="720" fill="#050b14"/>${Array.from({length:90},(_,i)=>`<circle cx="${(i*383)%1280}" cy="${(i*197)%720}" r="${1+i%3*.7}" fill="#fff" opacity=".6"/>`).join('')}<circle cx="925" cy="385" r="348" fill="#3aa0e0" opacity=".18"/><circle cx="925" cy="385" r="330" fill="url(#o)"/>${shaded(d,'#8a9a55','t')}<path d="${d}" fill="none" stroke="#dfe8b0" stroke-width="1.2"/>${curve(gp(line),'#FFC928',11,'22 15')}${ship(...g([-125,-14]),.5)}${cal}${T(48,160,'PERDIERON',122,'#fff',540,{anchor:'start'})}${T(48,310,'UN DÍA',170,'#FFC928',540,{anchor:'start'})}`},
'21_magallanes_c_balls':()=>sky('#2a1f4d','#c45a2c','#10243a')+burst(640,380,300,180,18,'#ff8a2a')+burst(640,380,200,130,15,'#ffd35a')+'<path d="M0 500 Q160 465 320 500 T640 500 T960 500 T1280 500 V720 H0 Z" fill="#14496b" stroke="#111" stroke-width="7"/>'+ship(640,475,1.05)+'<path d="M0 610 Q160 575 320 610 T640 610 T960 610 T1280 610 V720 H0 Z" fill="#0d3552"/>'+ball(210,455,155,'es','angry')+ball(1070,455,155,'pt','angry')+T(640,135,'LA PRIMERA VUELTA',118,'url(#or)',1150,{stroke:'#111',sw:22})+T(640,690,'AL MUNDO',112,'#fff',560,{stroke:'#111',sw:20}),
};

const out=process.argv[2]||'out';fs.mkdirSync(out,{recursive:true});
const br=await chromium.launch(),pg=await br.newPage({viewport:{width:1280,height:720}});
for(const [n,f] of Object.entries(COVERS)){if(process.argv[3]&&!n.includes(process.argv[3]))continue;
 await pg.setContent(`<body style="margin:0">${svg(f())}</body>`);await pg.evaluate(()=>document.fonts.ready);await pg.waitForTimeout(400);
 await pg.screenshot({path:`${out}/${n}.jpg`,type:'jpeg',quality:92});console.log(n)}
await br.close();
