import fs from 'fs';import {createRequire} from 'module';const require=createRequire('/tmp/claude-0/s/515921551081/scratchpad/kl/x.js');
const {chromium}=require('playwright');const d3=await import('d3-geo');const tj=await import('topojson-client');
const T=JSON.parse(fs.readFileSync('./node_modules/world-atlas/countries-10m.json'));const F=tj.feature(T,T.objects.countries).features;
const font=fs.readFileSync('/home/user/youtube_auto_pipeline/tools/history_map/public/fonts/MapDisplay.ttf').toString('base64');
const head=`<style>@font-face{font-family:D;src:url(data:font/ttf;base64,${font})}body{margin:0}text{font-family:D;font-weight:700;paint-order:stroke;stroke:#000;stroke-linejoin:round}</style><svg width="1280" height="720" viewBox="0 0 1280 720">`;
const T_=(s,x,y,size,fill,extra='')=>`<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" stroke-width="${size*.14}" ${extra}>${s}</text>`;
// A: relief map, one country red, black band, white arrow
const pa=d3.geoMercator().center([13,41]).scale(2700).translate([760,430]),ga=d3.geoPath(pa);
let A=head+`<defs><linearGradient id="s" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2f86a8"/><stop offset="1" stop-color="#14506e"/></linearGradient><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".018" numOctaves="5" seed="4"/><feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1.6 -0.55"/></filter></defs><rect width="1280" height="720" fill="url(#s)"/>`;
for(const f of F){if(!['380','250','756','040','705','191','070','499','008','300','788','012'].includes(f.id))continue;const d=ga(f),k=f.id==='380';for(let i=18;i>0;i-=3)A+=`<path d="${d}" transform="translate(${i*.6},${i})" fill="${k?'#5a0d08':'#3d4a2c'}"/>`;A+=`<path d="${d}" fill="${k?'#e02b1d':'#97a96a'}" stroke="${k?'#fff':'#5d6b3e'}" stroke-width="${k?5:2}"/><clipPath id="c${f.id}"><path d="${d}"/></clipPath><rect width="1280" height="720" clip-path="url(#c${f.id})" filter="url(#n)" opacity=".55"/>`}


const rat=(x,y,k,fl=1)=>`<g transform="translate(${x},${y}) scale(${k*fl},${k})"><path d="M-70 20C-140 10-130-40-175-35" fill="none" stroke="#000" stroke-width="12" stroke-linecap="round"/><ellipse rx="85" ry="52" fill="#4a3a36" stroke="#000" stroke-width="8"/><path d="M50-38L160 25L60 40Z" fill="#4a3a36" stroke="#000" stroke-width="8" stroke-linejoin="round"/><circle cx="62" cy="-52" r="25" fill="#d99a94" stroke="#000" stroke-width="7"/><circle cx="98" cy="-4" r="10" fill="#ff3b2f"/><circle cx="160" cy="25" r="9" fill="#000"/></g>`;
const galley=(x,y,k)=>`<g transform="translate(${x},${y}) scale(${k})"><path d="M-210 0H220Q180 100 90 104H-150Z" fill="#1d1410" stroke="#fff" stroke-width="9"/><path d="M0 0V-260" stroke="#1d1410" stroke-width="16"/><path d="M10-250Q190-170 10-60Z" fill="#23181a" stroke="#fff" stroke-width="8"/><path d="M-12-250Q-140-180-12-80Z" fill="#23181a" stroke="#fff" stroke-width="8"/>${[-4,-3,-2,-1,0,1,2,3].map(i=>`<path d="M${i*38+10} 55l-34 90" stroke="#1d1410" stroke-width="11" stroke-linecap="round"/>`).join('')}</g>`;
A+=`<circle cx="930" cy="430" r="250" fill="#000" opacity=".25"/>`+galley(960,420,1.05)+rat(905,385,.62)+`<rect x="0" y="30" width="720" height="290" fill="#000" opacity=".9"/>`+T_('EL BARCO',40,158,132,'#fff')+T_('MALDITO',40,292,140,'#ff3b2f')+`<path d="M250 420C330 600 520 640 700 540" fill="none" stroke="#fff" stroke-width="28" stroke-linecap="round"/><path d="M748 498L722 594L662 522Z" fill="#fff"/></svg>`;
// B: dark globe, golden country, flag, big white text
const pb=d3.geoOrthographic().rotate([-72,-8]).scale(900).translate([620,1040]).clipAngle(90),gb=d3.geoPath(pb);
let B=head+`<defs><radialGradient id="o"><stop offset=".6" stop-color="#14406e"/><stop offset="1" stop-color="#04101f"/></radialGradient></defs><rect width="1280" height="720" fill="#01030a"/>`;
let s=7;const rnd=()=>(s=(s*16807)%2147483647)/2147483647;for(let i=0;i<260;i++)B+=`<circle cx="${rnd()*1280}" cy="${rnd()*720}" r="${rnd()*1.6}" fill="#fff" opacity="${rnd()}"/>`;
B+=`<circle cx="620" cy="1040" r="930" fill="#3d8fe0" opacity=".18"/><circle cx="620" cy="1040" r="900" fill="url(#o)"/>`;
for(const f of F){if(d3.geoArea(f)>6)continue;const d=gb(f);if(d)B+=`<path d="${d}" fill="${f.id==='417'?'#ffc62a':'#3c4a63'}" stroke="${f.id==='417'?'#fff6c8':'#6d7fa3'}" stroke-width="${f.id==='417'?4:1}" ${f.id==='417'?'style="filter:drop-shadow(0 0 18px #ffb400)"':''}/>`}


const [kx,ky]=pb([75,41.5]);
let rays='';for(let i=0;i<40;i++){const a=i*Math.PI/20;rays+=`<path d="M${Math.cos(a-.055)*38} ${Math.sin(a-.055)*38}L${Math.cos(a)*63} ${Math.sin(a)*63}L${Math.cos(a+.055)*38} ${Math.sin(a+.055)*38}Z" fill="#ffd21f"/>`}
B+=T_('¿LA PESTE',640,145,150,'#fff','text-anchor="middle"')+T_('NACIÓ AQUÍ?',640,300,150,'#ffd21f','text-anchor="middle"')+`<path d="M${kx} ${ky}V${ky-150}" stroke="#eee" stroke-width="10"/><g transform="translate(${kx+5},${ky-160})"><rect width="220" height="132" fill="#e8112d" stroke="#000" stroke-width="3"/><g transform="translate(110,66)">${rays}<circle r="30" fill="#ffd21f"/><circle r="21" fill="#e8112d"/><path d="M-17-7Q0 6 17-7M-19 2Q0 15 19 2M-7-17Q6 0-7 17M2-19Q15 0 2 19" fill="none" stroke="#ffd21f" stroke-width="3"/></g></g><circle cx="${kx}" cy="${ky}" r="80" fill="none" stroke="#fff" stroke-width="12"/>`+rat(kx-300,ky+10,.8)+`<path d="M${kx-190} ${ky-20}Q${kx-140} ${ky-70} ${kx-100} ${ky-28}" fill="none" stroke="#ff3b2f" stroke-width="18" stroke-linecap="round"/><path d="M${kx-78} ${ky-4}L${kx-132} ${ky-20}L${kx-90} ${ky-58}Z" fill="#ff3b2f"/></svg>`;
// C: countryballs, orange text, explosion background
let C=head+`<rect width="1280" height="720" fill="#2a0e05"/><g transform="translate(640,420)">`;
for(let i=0;i<36;i++){const a=i*Math.PI/18,b=a+.09;C+=`<path d="M0 0 L${Math.cos(a)*1100} ${Math.sin(a)*1100} L${Math.cos(b)*1100} ${Math.sin(b)*1100}Z" fill="${i%2?'#ff8a1f':'#ffc53a'}" opacity=".55"/>`}
const star=(R,r,n,fill)=>{let d='';for(let i=0;i<n*2;i++){const a=i*Math.PI/n,q=i%2?r:R*(.85+.3*rnd());d+=(i?'L':'M')+Math.cos(a)*q+' '+Math.sin(a)*q}return `<path d="${d}Z" fill="${fill}"/>`};
C+=star(520,300,18,'#e8451a')+star(380,230,15,'#ffb02a')+star(240,160,13,'#fff2b0')+`</g>`;
const eye=(x,y)=>`<ellipse cx="${x}" cy="${y}" rx="31" ry="38" fill="#fff" stroke="#000" stroke-width="7"/>`;
const ball=(x,y,r,inner,eyes)=>`<ellipse cx="${x}" cy="${y+r-6}" rx="${r*.9}" ry="22" fill="#000" opacity=".35"/><clipPath id="b${x}"><circle cx="${x}" cy="${y}" r="${r}"/></clipPath><g clip-path="url(#b${x})">${inner}</g><circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="#000" stroke-width="10"/>${eyes}`;
const kr=`<rect x="140" y="220" width="520" height="520" fill="#fff"/><g transform="translate(400,545) rotate(33.7)"><path d="M-80 0 A80 80 0 0 1 80 0 Z" fill="#cd2e3a"/><path d="M80 0 A80 80 0 0 1 -80 0 Z" fill="#0047a0"/><circle cx="-40" r="40" fill="#cd2e3a"/><circle cx="40" r="40" fill="#0047a0"/></g>`;


const pupils=(a,b,y,r=14)=>`<circle cx="${a}" cy="${y}" r="${r}"/><circle cx="${b}" cy="${y}" r="${r}"/>`;
const flag3=(x0,c)=>`<rect x="${x0}" y="250" width="140" height="500" fill="${c[0]}"/><rect x="${x0+140}" y="250" width="140" height="500" fill="${c[1]}"/><rect x="${x0+280}" y="250" width="140" height="500" fill="${c[2]}"/>`;
C+=ball(320,490,185,flag3(110,['#009246','#fff','#ce2b37']),eye(268,428)+eye(388,428)+pupils(290,410,430,9)+`<ellipse cx="325" cy="565" rx="34" ry="40" fill="#000"/><path d="M225 372l60-22M430 372l-60-22" stroke="#000" stroke-width="12" stroke-linecap="round"/><path d="M175 455q-22 34 0 44q22-10 0-44Z" fill="#7fd4ff" stroke="#000" stroke-width="5"/>`);
C+=rat(850,560,1.7,-1)+`<g transform="translate(905,440) rotate(14)"><path d="M-70 0Q-80 110 0 112Q80 110 70 0Q40-25 30-55H-30Q-40-25-70 0Z" fill="#c9a86a" stroke="#000" stroke-width="9"/><path d="M-32-45H32" stroke="#000" stroke-width="10"/></g>`;
C+=T_('¿QUIÉN TRAJO',640,135,126,'#fff','text-anchor="middle"')+T_('LA MUERTE?',640,285,148,'#ff8c14','text-anchor="middle"')+'</svg>';
const b=await chromium.launch(),p=await b.newPage({viewport:{width:1280,height:720}});
for(const[n,h]of[['A',A],['B',B],['C',C]]){await p.setContent(h);await p.evaluate('document.fonts.ready');await p.screenshot({path:`25_peste_${n}.jpg`,type:'jpeg',quality:93})}
await b.close();
