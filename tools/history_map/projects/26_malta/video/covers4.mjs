import fs from 'fs';import {createRequire} from 'module';const require=createRequire('/tmp/claude-0/s/515921551081/scratchpad/kl/x.js');
const {chromium}=require('playwright');const d3=await import('d3-geo');const tj=await import('topojson-client');
const T=JSON.parse(fs.readFileSync('./node_modules/world-atlas/countries-10m.json'));const F=tj.feature(T,T.objects.countries).features;
const font=fs.readFileSync('/home/user/youtube_auto_pipeline/tools/history_map/public/fonts/MapDisplay.ttf').toString('base64');
const head=`<style>@font-face{font-family:D;src:url(data:font/ttf;base64,${font})}body{margin:0}text{font-family:D;font-weight:700;paint-order:stroke;stroke:#000;stroke-linejoin:round}</style><svg width="1280" height="720" viewBox="0 0 1280 720">`;
const T_=(s,x,y,size,fill,extra='')=>`<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" stroke-width="${size*.14}" ${extra}>${s}</text>`;

const galley=(x,y,k,fl=1)=>`<g transform="translate(${x},${y}) scale(${k*fl},${k})"><path d="M-60 0H65Q50 30 25 31H-42Z" fill="#1d1410" stroke="#fff" stroke-width="5"/><path d="M0 0V-72" stroke="#1d1410" stroke-width="7"/><path d="M4-70Q58-50 4-14Z" fill="#1f8a4c" stroke="#fff" stroke-width="4"/>${[-2,-1,0,1,2].map(i=>`<path d="M${i*18} 20l-13 30" stroke="#1d1410" stroke-width="5" stroke-linecap="round"/>`).join('')}</g>`;
const mc=(x,y,r)=>[0,90,180,270].map(a=>`<path transform="translate(${x},${y}) rotate(${a})" d="M0 0L${-r*.45} ${-r}L0 ${-r*.68}L${r*.45} ${-r}Z" fill="#fff"/>`).join('');
// A: relief of the island, huge and red, ringed by a fleet
const pa=d3.geoMercator().center([14.4,35.93]).scale(76000).translate([800,420]),ga=d3.geoPath(pa);
let A=head+`<defs><radialGradient id="s" cx=".62" cy=".58" r=".7"><stop offset="0" stop-color="#3ba0c4"/><stop offset="1" stop-color="#0b3552"/></radialGradient><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".02" numOctaves="5" seed="9"/><feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1.6 -0.55"/></filter></defs><rect width="1280" height="720" fill="url(#s)"/>`;
for(const f of F){if(f.id!=='470')continue;const d=ga(f);for(let i=34;i>0;i-=3)A+=`<path d="${d}" transform="translate(${i*.5},${i})" fill="#5a0d08"/>`;A+=`<path d="${d}" fill="#e02b1d" stroke="#fff" stroke-width="7" stroke-linejoin="round"/><clipPath id="m"><path d="${d}"/></clipPath><rect width="1280" height="720" clip-path="url(#m)" filter="url(#n)" opacity=".55"/>`}
for(const[x,y,k,fl]of[[1000,150,1,-1],[1170,270,.9,-1],[1190,480,1.1,-1],[1010,625,.9,-1],[780,660,1.1,1],[520,630,1,1],[330,540,1.2,1],[360,390,.8,1],[820,130,.75,1]])A+=galley(x,y,k,fl);
A+=`<rect x="0" y="30" width="660" height="280" fill="#000" opacity=".9"/>`+T_('LA ISLA',40,150,130,'#fff')+T_('IMPOSIBLE',40,284,128,'#ff3b2f')+`<path d="M150 390C140 520 340 570 560 470" fill="none" stroke="#fff" stroke-width="28" stroke-linecap="round"/><path d="M620 430L560 520L525 440Z" fill="#fff"/></svg>`;
// B: dark globe over the Mediterranean
const pb=d3.geoOrthographic().rotate([-14.4,1]).scale(1150).translate([640,1190]).clipAngle(90),gb=d3.geoPath(pb);
let B=head+`<defs><radialGradient id="o"><stop offset=".6" stop-color="#14406e"/><stop offset="1" stop-color="#04101f"/></radialGradient></defs><rect width="1280" height="720" fill="#01030a"/>`;
let s=19;const rnd=()=>(s=(s*16807)%2147483647)/2147483647;for(let i=0;i<260;i++)B+=`<circle cx="${rnd()*1280}" cy="${rnd()*720}" r="${rnd()*1.6}" fill="#fff" opacity="${rnd()}"/>`;
B+=`<circle cx="640" cy="1190" r="1180" fill="#3d8fe0" opacity=".18"/><circle cx="640" cy="1190" r="1150" fill="url(#o)"/>`;
for(const f of F){if(d3.geoArea(f)>6)continue;const d=gb(f);if(d)B+=`<path d="${d}" fill="#3c4a63" stroke="#6d7fa3" stroke-width="1"/>`}
const[mx,my]=pb([14.4,35.9]);
B+=`<circle cx="${mx}" cy="${my}" r="34" fill="#ffc62a" style="filter:drop-shadow(0 0 30px #ffb400)"/><circle cx="${mx}" cy="${my}" r="90" fill="none" stroke="#fff" stroke-width="11"/><path d="M${mx} ${my-20}V${my-190}" stroke="#eee" stroke-width="10"/><g transform="translate(${mx+5},${my-195})"><path d="M0 0H200V130H0Z" fill="#d11f2a" stroke="#000" stroke-width="4"/>${mc(100,65,55)}</g>`;
for(const[dx,dy,fl]of[[-330,-60,1],[-250,70,1],[300,-50,-1],[350,80,-1],[220,150,-1]])B+=galley(mx+dx,my+dy,1,fl);
B+=T_('UNA ISLA CONTRA',640,150,128,'#fff','text-anchor="middle"')+T_('UN IMPERIO',640,305,160,'#ffd21f','text-anchor="middle"')+'</svg>';
// C: two countryballs
let C=head+`<rect width="1280" height="720" fill="#2a0e05"/><g transform="translate(560,470)">`;
for(let i=0;i<36;i++){const a=i*Math.PI/18,b=a+.09;C+=`<path d="M0 0 L${Math.cos(a)*1100} ${Math.sin(a)*1100} L${Math.cos(b)*1100} ${Math.sin(b)*1100}Z" fill="${i%2?'#ff8a1f':'#ffc53a'}" opacity=".55"/>`}
const star=(R,r,n,fill)=>{let d='';for(let i=0;i<n*2;i++){const a=i*Math.PI/n,q=i%2?r:R*(.85+.3*rnd());d+=(i?'L':'M')+Math.cos(a)*q+' '+Math.sin(a)*q}return `<path d="${d}Z" fill="${fill}"/>`};
C+=star(470,280,18,'#e8451a')+star(340,210,15,'#ffb02a')+star(200,130,13,'#fff2b0')+`</g>`;
const eye=(x,y)=>`<ellipse cx="${x}" cy="${y}" rx="31" ry="38" fill="#fff" stroke="#000" stroke-width="7"/>`;
const ball=(x,y,r,inner,eyes)=>`<ellipse cx="${x}" cy="${y+r-6}" rx="${r*.9}" ry="22" fill="#000" opacity=".35"/><clipPath id="b${x}"><circle cx="${x}" cy="${y}" r="${r}"/></clipPath><g clip-path="url(#b${x})">${inner}</g><circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="#000" stroke-width="10"/>${eyes}`;

const pupils=(a,b,y,r=14)=>`<circle cx="${a}" cy="${y}" r="${r}"/><circle cx="${b}" cy="${y}" r="${r}"/>`;
C+=ball(880,460,215,`<rect x="600" y="200" width="600" height="600" fill="#1f8a4c"/><circle cx="880" cy="535" r="74" fill="#fff"/><circle cx="908" cy="535" r="60" fill="#1f8a4c"/>`,eye(815,395)+eye(945,395)+pupils(797,925,402)+`<path d="M772 335l80 34M990 335l-80 34" stroke="#000" stroke-width="15" stroke-linecap="round"/>`);
C+=ball(290,550,125,`<rect x="100" y="380" width="400" height="400" fill="#d11f2a"/>${mc(290,615,72)}`,eye(252,505)+eye(330,505)+pupils(268,346,508,11)+`<path d="M210 452l66 20M372 452l-66 20" stroke="#000" stroke-width="11" stroke-linecap="round"/><path d="M160 520q-22 34 0 44q22-10 0-44Z" fill="#7fd4ff" stroke="#000" stroke-width="5"/>`);
C+=T_('NADIE APOSTABA',640,140,132,'#fff','text-anchor="middle"')+T_('POR ELLOS',640,285,150,'#ff8c14','text-anchor="middle"')+'</svg>';
const b=await chromium.launch(),p=await b.newPage({viewport:{width:1280,height:720}});
for(const[n,h]of[['A',A],['B',B],['C',C]]){await p.setContent(h);await p.evaluate('document.fonts.ready');await p.screenshot({path:`26_malta_${n}.jpg`,type:'jpeg',quality:93})}
await b.close();
