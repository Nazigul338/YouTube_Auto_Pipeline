import fs from 'fs';import {createRequire} from 'module';const require=createRequire('/tmp/claude-0/s/515921551081/scratchpad/kl/x.js');
const {chromium}=require('playwright');const d3=await import('d3-geo');const tj=await import('topojson-client');
const T=JSON.parse(fs.readFileSync('./node_modules/world-atlas/countries-10m.json'));const F=tj.feature(T,T.objects.countries).features;
const font=fs.readFileSync('/home/user/youtube_auto_pipeline/tools/history_map/public/fonts/MapDisplay.ttf').toString('base64');
const head=`<style>@font-face{font-family:D;src:url(data:font/ttf;base64,${font})}body{margin:0}text{font-family:D;font-weight:700;paint-order:stroke;stroke:#000;stroke-linejoin:round}</style><svg width="1280" height="720" viewBox="0 0 1280 720">`;
const T_=(s,x,y,size,fill,extra='')=>`<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" stroke-width="${size*.14}" ${extra}>${s}</text>`;
// A: relief map, one country red, black band, white arrow
const pa=d3.geoMercator().center([128.2,36.6]).scale(5200).translate([800,420]),ga=d3.geoPath(pa);
let A=head+`<defs><linearGradient id="s" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2f86a8"/><stop offset="1" stop-color="#14506e"/></linearGradient><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".018" numOctaves="5" seed="4"/><feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1.6 -0.55"/></filter></defs><rect width="1280" height="720" fill="url(#s)"/>`;
for(const f of F){if(!['410','408','392','156','643'].includes(f.id))continue;const d=ga(f),k=f.id==='410';for(let i=18;i>0;i-=3)A+=`<path d="${d}" transform="translate(${i*.6},${i})" fill="${k?'#5a0d08':'#3d4a2c'}"/>`;A+=`<path d="${d}" fill="${k?'#e02b1d':'#97a96a'}" stroke="${k?'#fff':'#5d6b3e'}" stroke-width="${k?5:2}"/><clipPath id="c${f.id}"><path d="${d}"/></clipPath><rect width="1280" height="720" clip-path="url(#c${f.id})" filter="url(#n)" opacity=".55"/>`}
A+=`<rect x="0" y="34" width="700" height="290" fill="#000" opacity=".88"/>`+T_('DE CHICLES',40,165,132,'#fff')+T_('A GIGANTES',40,295,132,'#ffd21f')+`<path d="M230 430 C300 610 520 640 690 520" fill="none" stroke="#fff" stroke-width="26" stroke-linecap="round"/><path d="M735 478 L712 570 L650 500 Z" fill="#fff"/></svg>`;
// B: dark globe, golden country, flag, big white text
const pb=d3.geoOrthographic().rotate([-126,-4]).scale(820).translate([560,1000]).clipAngle(90),gb=d3.geoPath(pb);
let B=head+`<defs><radialGradient id="o"><stop offset=".6" stop-color="#14406e"/><stop offset="1" stop-color="#04101f"/></radialGradient></defs><rect width="1280" height="720" fill="#01030a"/>`;
let s=7;const rnd=()=>(s=(s*16807)%2147483647)/2147483647;for(let i=0;i<260;i++)B+=`<circle cx="${rnd()*1280}" cy="${rnd()*720}" r="${rnd()*1.6}" fill="#fff" opacity="${rnd()}"/>`;
B+=`<circle cx="560" cy="1000" r="850" fill="#3d8fe0" opacity=".18"/><circle cx="560" cy="1000" r="820" fill="url(#o)"/>`;
for(const f of F){if(d3.geoArea(f)>6)continue;const d=gb(f);if(d)B+=`<path d="${d}" fill="${f.id==='410'?'#ffc62a':'#3c4a63'}" stroke="${f.id==='410'?'#fff6c8':'#6d7fa3'}" stroke-width="${f.id==='410'?4:1}" ${f.id==='410'?'style="filter:drop-shadow(0 0 18px #ffb400)"':''}/>`}
B+=T_('EL MILAGRO',640,142,150,'#fff','text-anchor="middle"')+T_('COREANO',640,292,158,'#fff','text-anchor="middle"');
const [kx,ky]=pb([127.8,36.3]);const bars=(x,y,a,p)=>`<g transform="translate(${x},${y}) rotate(${a})">${p.map((v,i)=>`<rect x="-22" y="${i*11-16}" width="${v?44:20}" height="7" fill="#111"/>${v?'':`<rect x="2" y="${i*11-16}" width="20" height="7" fill="#111"/>`}`).join('')}</g>`;
B+=`<g transform="translate(${kx},${ky})"><path d="M40 0 L40 -170" stroke="#eee" stroke-width="9"/><g transform="translate(44,-180)"><rect width="210" height="140" fill="#fff" stroke="#000" stroke-width="3"/><g transform="translate(105,70) rotate(33.7)"><path d="M-36 0 A36 36 0 0 1 36 0 Z" fill="#cd2e3a"/><path d="M36 0 A36 36 0 0 1 -36 0 Z" fill="#0047a0"/><circle cx="-18" cy="0" r="18" fill="#cd2e3a"/><circle cx="18" cy="0" r="18" fill="#0047a0"/></g>${bars(38,30,-56,[1,1,1])}${bars(172,30,56,[0,1,0])}${bars(38,110,56,[1,0,1])}${bars(172,110,-56,[0,0,0])}</g></g></svg>`;
// C: countryballs, orange text, explosion background
let C=head+`<rect width="1280" height="720" fill="#2a0e05"/><g transform="translate(640,420)">`;
for(let i=0;i<36;i++){const a=i*Math.PI/18,b=a+.09;C+=`<path d="M0 0 L${Math.cos(a)*1100} ${Math.sin(a)*1100} L${Math.cos(b)*1100} ${Math.sin(b)*1100}Z" fill="${i%2?'#ff8a1f':'#ffc53a'}" opacity=".55"/>`}
const star=(R,r,n,fill)=>{let d='';for(let i=0;i<n*2;i++){const a=i*Math.PI/n,q=i%2?r:R*(.85+.3*rnd());d+=(i?'L':'M')+Math.cos(a)*q+' '+Math.sin(a)*q}return `<path d="${d}Z" fill="${fill}"/>`};
C+=star(520,300,18,'#e8451a')+star(380,230,15,'#ffb02a')+star(240,160,13,'#fff2b0')+`</g>`;
const eye=(x,y)=>`<ellipse cx="${x}" cy="${y}" rx="31" ry="38" fill="#fff" stroke="#000" stroke-width="7"/>`;
const ball=(x,y,r,inner,eyes)=>`<ellipse cx="${x}" cy="${y+r-6}" rx="${r*.9}" ry="22" fill="#000" opacity=".35"/><clipPath id="b${x}"><circle cx="${x}" cy="${y}" r="${r}"/></clipPath><g clip-path="url(#b${x})">${inner}</g><circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="#000" stroke-width="10"/>${eyes}`;
const kr=`<rect x="140" y="220" width="520" height="520" fill="#fff"/><g transform="translate(400,545) rotate(33.7)"><path d="M-80 0 A80 80 0 0 1 80 0 Z" fill="#cd2e3a"/><path d="M80 0 A80 80 0 0 1 -80 0 Z" fill="#0047a0"/><circle cx="-40" r="40" fill="#cd2e3a"/><circle cx="40" r="40" fill="#0047a0"/></g>`;
C+=ball(390,480,200,kr,eye(335,420)+eye(455,420)+`<circle cx="345" cy="428" r="14"/><circle cx="465" cy="428" r="14"/><path d="M290 360 L370 380 M500 360 L420 380" stroke="#000" stroke-width="12" stroke-linecap="round"/>`);
C+=ball(890,520,160,`<rect x="700" y="340" width="380" height="380" fill="#fff"/><circle cx="890" cy="560" r="62" fill="#bc002d"/>`,eye(845,470)+eye(935,470)+`<circle cx="830" cy="462" r="14"/><circle cx="920" cy="462" r="14"/><ellipse cx="890" cy="640" rx="22" ry="26" fill="#000"/>`);
C+=`<g transform="translate(645,600) rotate(-12)"><path d="M-72 -30h-22M-72 0h-22M-72 30h-22M72 -30h22M72 0h22M72 30h22M-30 -72v-22M0 -72v-22M30 -72v-22M-30 72v22M0 72v22M30 72v22" stroke="#dfe6ee" stroke-width="11"/><rect x="-72" y="-72" width="144" height="144" rx="16" fill="#20242e" stroke="#000" stroke-width="8"/><rect x="-38" y="-38" width="76" height="76" rx="8" fill="#ffd964"/></g>`;
C+=T_('¿CÓMO LO',640,135,140,'#ff8c14','text-anchor="middle"')+T_('HIZO COREA?',640,262,128,'#ff8c14','text-anchor="middle"')+'</svg>';
const b=await chromium.launch(),p=await b.newPage({viewport:{width:1280,height:720}});
for(const[n,h]of[['A',A],['B',B],['C',C]]){await p.setContent(h);await p.evaluate('document.fonts.ready');await p.screenshot({path:`24_korea_${n}.jpg`,type:'jpeg',quality:92})}
await b.close();
