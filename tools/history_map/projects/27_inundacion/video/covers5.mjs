import fs from 'fs';import {createRequire} from 'module';const require=createRequire('/tmp/claude-0/s/515921551081/scratchpad/kl/x.js');
const {chromium}=require('playwright');const d3=await import('d3-geo');const tj=await import('topojson-client');
const T=JSON.parse(fs.readFileSync('./node_modules/world-atlas/countries-10m.json'));const F=tj.feature(T,T.objects.countries).features;
const font=fs.readFileSync('/home/user/youtube_auto_pipeline/tools/history_map/public/fonts/MapDisplay.ttf').toString('base64');
const head=`<style>@font-face{font-family:D;src:url(data:font/ttf;base64,${font})}body{margin:0}text{font-family:D;font-weight:700;paint-order:stroke;stroke:#000;stroke-linejoin:round}</style><svg width="1280" height="720" viewBox="0 0 1280 720">`;
const T_=(s,x,y,size,fill,extra='')=>`<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" stroke-width="${size*.14}" ${extra}>${s}</text>`;
let s=23;const rnd=()=>(s=(s*16807)%2147483647)/2147483647;
const wave=(x,y,k)=>`<g transform="translate(${x},${y}) scale(${k})"><path d="M-260 210C-230 20 -120 -150 60 -150C170 -150 235 -70 215 10C200 -50 130 -80 75 -40C20 0 40 110 150 210Z" fill="#1f7fb8" stroke="#06273d" stroke-width="10" stroke-linejoin="round"/><path d="M-190 200C-150 50 -60 -80 60 -95M-110 205C-90 90 -40 0 20 -30" fill="none" stroke="#8fd6f2" stroke-width="12" stroke-linecap="round"/>${[[-20,-138,26],[40,-158,32],[105,-146,32],[165,-112,30],[207,-62,26],[218,-6,22]].map(([a,b,r])=>`<circle cx="${a}" cy="${b}" r="${r}" fill="#fff" stroke="#06273d" stroke-width="7"/>`).join('')}${[[-20,-134,23],[40,-152,28],[105,-140,28],[163,-108,26],[203,-60,22]].map(([a,b,r])=>`<circle cx="${a}" cy="${b}" r="${r}" fill="#fff"/>`).join('')}</g>`;
// A: relief map, Netherlands red, wave heading for it
const pa=d3.geoMercator().center([5.1,52.2]).scale(8200).translate([880,400]),ga=d3.geoPath(pa);
let A=head+`<defs><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".014" numOctaves="5" seed="4"/><feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1.5 -0.5"/></filter><linearGradient id="g" x2="0" y2="1"><stop offset="0" stop-color="#0b3552"/><stop offset="1" stop-color="#2a86ab"/></linearGradient></defs><rect width="1280" height="720" fill="url(#g)"/>`;
let land='';const near=new Set(['528','056','276','826','250','442','208']);
for(const f of F)if(near.has(f.id)&&f.id!=='528'){const d=ga(f);A+=`<path d="${d}" fill="#b9a56b" stroke="#3a301a" stroke-width="3"/>`;land+=d}
A+=`<clipPath id="l"><path d="${land}"/></clipPath><rect width="1280" height="720" clip-path="url(#l)" filter="url(#n)" opacity=".5"/>`;
{const nl=F.find(f=>f.id==='528'),d=ga({...nl,geometry:{type:'MultiPolygon',coordinates:nl.geometry.coordinates.filter(c=>c[0][0][1]>50)}});for(let i=26;i>0;i-=3)A+=`<path d="${d}" transform="translate(${i*.4},${i})" fill="#5a0d08"/>`;A+=`<path d="${d}" fill="#e02b1d" stroke="#fff" stroke-width="6" stroke-linejoin="round"/><clipPath id="m"><path d="${d}"/></clipPath><rect width="1280" height="720" clip-path="url(#m)" filter="url(#n)" opacity=".5"/>`}
A+=wave(330,500,1.15)+`<rect x="0" y="26" width="790" height="270" fill="#000" opacity=".9"/>`+T_('EL MAR ENTRÓ',36,146,116,'#fff')+T_('DE NOCHE',36,274,128,'#ff3b2f')+`<path d="M560 600C650 660 740 620 790 520" fill="none" stroke="#fff" stroke-width="26" stroke-linecap="round"/><path d="M822 455L838 560L742 520Z" fill="#fff"/></svg>`;
// B: dark globe, golden coast zone, flag
const pb=d3.geoOrthographic().rotate([-5,-52.5]).scale(4300).translate([800,400]).clipAngle(90),gb=d3.geoPath(pb);
let B=head+`<defs><radialGradient id="o" cx=".5" cy=".5"><stop offset=".3" stop-color="#14508a"/><stop offset="1" stop-color="#04101f"/></radialGradient></defs><rect width="1280" height="720" fill="url(#o)"/>`;
for(const f of F){if(d3.geoArea(f)>6)continue;const d=gb(f);if(d)B+=`<path d="${d}" fill="${f.id==='528'?'#ffc62a':'#33415a'}" stroke="${f.id==='528'?'#fff':'#6d7fa3'}" stroke-width="${f.id==='528'?4:1.2}" ${f.id==='528'?'style="filter:drop-shadow(0 0 26px #ffb400)"':''}/>`}
const[nx,ny]=pb([5.3,52.2]);
for(let k=0;k<3;k++){const[a,b]=pb([2.6-k*.5,53.9+k*.75]);B+=`<path d="M${a-90-k*26} ${b+10}Q${a} ${b+70} ${a+90+k*26} ${b-14}" fill="none" stroke="#bfeaff" stroke-width="${20-k*4}" stroke-linecap="round" opacity="${.95-k*.22}"/>`}
B+=`<path d="M${nx} ${ny}V${ny-190}" stroke="#eee" stroke-width="10"/><g transform="translate(${nx+5},${ny-195})"><path d="M0 0H190V40H0Z" fill="#c8313a"/><path d="M0 40H190V84H0Z" fill="#fff"/><path d="M0 84H190V124H0Z" fill="#27509c"/><path d="M0 0H190V124H0Z" fill="none" stroke="#000" stroke-width="5"/></g>`;
B+=T_('1953',60,170,170,'#ffd21f')+T_('BAJO EL MAR',60,690,138,'#fff')+`</svg>`;
// C: small Netherlands ball behind its dike, huge sea
let C=head+`<rect width="1280" height="720" fill="#2a0e05"/><g transform="translate(700,420)">`;
for(let i=0;i<36;i++){const a=i*Math.PI/18,b=a+.09;C+=`<path d="M0 0 L${Math.cos(a)*1200} ${Math.sin(a)*1200} L${Math.cos(b)*1200} ${Math.sin(b)*1200}Z" fill="${i%2?'#ff8a1f':'#ffc53a'}" opacity=".55"/>`}
const star=(R,r,n,fill)=>{let d='';for(let i=0;i<n*2;i++){const a=i*Math.PI/n,q=i%2?r:R*(.85+.3*rnd());d+=(i?'L':'M')+Math.cos(a)*q+' '+Math.sin(a)*q}return `<path d="${d}Z" fill="${fill}"/>`};
C+=star(430,260,18,'#e8451a')+star(300,190,15,'#ffb02a')+star(170,110,13,'#fff2b0')+`</g>`;
const eye=(x,y,k=1)=>`<ellipse cx="${x}" cy="${y}" rx="${31*k}" ry="${40*k}" fill="#fff" stroke="#000" stroke-width="7"/>`;
const ball=(x,y,r,inner,eyes)=>`<clipPath id="b${x}"><circle cx="${x}" cy="${y}" r="${r}"/></clipPath><g clip-path="url(#b${x})">${inner}</g><circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="#000" stroke-width="10"/>${eyes}`;
C+=[[150,230,62],[245,186,74],[355,186,74],[450,236,60]].map(([x,y,r])=>`<circle cx="${x}" cy="${y}" r="${r}" fill="#fff" stroke="#000" stroke-width="10"/>`).join('');
C+=ball(300,440,255,`<rect x="0" y="150" width="600" height="600" fill="#2383bd"/>${[500,560,620].map(y=>`<path d="M30 ${y}q34-26 68 0t68 0t68 0t68 0t68 0t68 0t68 0t68 0" fill="none" stroke="#a9e0f5" stroke-width="11"/>`).join('')}`,eye(250,395,1.3)+eye(410,395,1.3)+`<circle cx="272" cy="404" r="17"/><circle cx="432" cy="404" r="17"/><path d="M190 312l104 48M466 312l-100 48" stroke="#000" stroke-width="18" stroke-linecap="round"/>`);
C+=`<path d="M520 720L640 470H730L860 720Z" fill="#8c7350" stroke="#000" stroke-width="9"/><path d="M640 470H730L860 720H800L708 500H626Z" fill="#79a852"/><path d="M655 480L690 560L662 600L705 690" fill="none" stroke="#000" stroke-width="9"/>`;
C+=ball(960,570,118,`<rect x="800" y="440" width="320" height="92" fill="#c8313a"/><rect x="800" y="530" width="320" height="82" fill="#f5f3ee"/><rect x="800" y="610" width="320" height="120" fill="#27509c"/>`,eye(915,540,.95)+eye(995,540,.95)+`<circle cx="905" cy="542" r="6"/><circle cx="985" cy="542" r="6"/><path d="M1052 470q-22 34 0 44q22-10 0-44Z" fill="#7fd4ff" stroke="#000" stroke-width="5"/>`);
C+=T_('¿AGUANTARÁ',900,180,126,'#fff','text-anchor="middle"')+T_('EL DIQUE?',900,325,146,'#ff8c14','text-anchor="middle"')+'</svg>';
const b=await chromium.launch(),p=await b.newPage({viewport:{width:1280,height:720}});
for(const[n,h]of[['A',A],['B',B],['C',C]]){await p.setContent(h);await p.evaluate('document.fonts.ready');await p.screenshot({path:`../in/27_inundacion_${n}.jpg`,type:'jpeg',quality:93})}
await b.close();
