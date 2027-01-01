import fs from 'fs';import {createRequire} from 'module';const require=createRequire('/tmp/claude-0/s/515921551081/scratchpad/kl/x.js');
const {chromium}=require('playwright');const d3=await import('d3-geo');const tj=await import('topojson-client');
const T=JSON.parse(fs.readFileSync('./node_modules/world-atlas/countries-10m.json'));const F=tj.feature(T,T.objects.countries).features;const US=F.find(f=>f.id==='840');
const font=fs.readFileSync('/home/user/youtube_auto_pipeline/tools/history_map/public/fonts/MapDisplay.ttf').toString('base64');
const head=`<style>@font-face{font-family:D;src:url(data:font/ttf;base64,${font})}body{margin:0}text{font-family:D;font-weight:700;paint-order:stroke;stroke:#000;stroke-linejoin:round}</style><svg width="1280" height="720" viewBox="0 0 1280 720">`;
const T_=(s,x,y,size,fill,extra='')=>`<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" stroke-width="${size*.14}" ${extra}>${s}</text>`;
const carve=(s,x,y,size)=>`<text x="${x+3}" y="${y+5}" font-size="${size}" style="fill:#ffe3b0;stroke:none" text-anchor="middle">${s}</text><text x="${x}" y="${y}" font-size="${size}" style="fill:#2b1608;stroke:none" text-anchor="middle">${s}</text>`;
let s=28;const rnd=()=>(s=(s*16807)%2147483647)/2147483647;
const relief=`<filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".014" numOctaves="5" seed="9"/><feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1.5 -0.5"/></filter>`;
const polys=US.geometry.coordinates.filter(c=>c[0].some(([a,b])=>a>-79&&a<-74.5&&b>33.5&&b<38.5));
const big=polys.reduce((a,b)=>a[0].length>b[0].length?a:b),isl=polys.filter(p=>p!==big);
const P=c=>({type:'Polygon',coordinates:c});const cen=c=>d3.geoCentroid(P(c));
const roa=isl.filter(c=>{const[a,b]=cen(c);return Math.hypot(a+75.69,b-35.9)<.08});
// A: coast, island red, empty
const pa=d3.geoMercator().center([-75.72,35.92]).scale(62000).translate([860,330]),ga=d3.geoPath(pa);
let A=head+`<defs>${relief}<linearGradient id="g"><stop offset="0" stop-color="#2f8ba6"/><stop offset="1" stop-color="#0b3552"/></linearGradient></defs><rect width="1280" height="720" fill="url(#g)"/>`;
const db=ga(P(big));A+=`<path d="${db}" fill="#8f9a5e" stroke="#2f2c18" stroke-width="5"/><clipPath id="l"><path d="${db}"/></clipPath><rect width="1280" height="720" clip-path="url(#l)" filter="url(#n)" opacity=".5"/>`;
for(const c of isl)if(!roa.includes(c))A+=`<path d="${ga(P(c))}" fill="#d9c48c" stroke="#2f2c18" stroke-width="5"/>`;
for(const c of roa){const d=ga(P(c));for(let i=26;i>0;i-=2)A+=`<path d="${d}" transform="translate(${i*.5},${i})" fill="#5a0d08"/>`;A+=`<path d="${d}" fill="#e02b1d" stroke="#fff" stroke-width="7" stroke-linejoin="round"/>`}
A+=`<rect x="0" y="36" width="690" height="150" fill="#000" opacity=".92"/>`+T_('115 PERSONAS',34,154,116,'#fff')+`<rect x="0" y="196" width="560" height="160" fill="#000" opacity=".92"/>`+T_('¿DÓNDE?',34,330,146,'#ff3b2f');
A+=`<path d="M430 400C520 560 690 560 800 420" fill="none" stroke="#fff" stroke-width="26" stroke-linecap="round"/><path d="M842 350L846 452L756 408Z" fill="#fff"/></svg>`;
// B: dark globe, golden zone, carved post
const pb=d3.geoOrthographic().rotate([78,-37]).scale(1500).translate([800,400]).clipAngle(90),gb=d3.geoPath(pb);
let B=head+`<defs><radialGradient id="o" cx=".62" cy=".45"><stop offset=".2" stop-color="#12457c"/><stop offset="1" stop-color="#030b17"/></radialGradient><radialGradient id="gl"><stop offset="0" stop-color="#ffd23f" stop-opacity=".95"/><stop offset="1" stop-color="#ffb400" stop-opacity="0"/></radialGradient></defs><rect width="1280" height="720" fill="url(#o)"/>`;
for(const f of F){const d=gb(f);if(d&&d3.geoArea(f)<6)B+=`<path d="${d}" fill="${f.id==='840'?'#3f5068':'#2c3950'}" stroke="#7486aa" stroke-width="1.6"/>`}
const[bx,by]=pb([-75.7,35.9]);B+=`<circle cx="${bx}" cy="${by}" r="190" fill="url(#gl)"/><circle cx="${bx}" cy="${by}" r="17" fill="#fff" stroke="#000" stroke-width="5"/><path d="M${bx} ${by}V${by-210}" stroke="#eee" stroke-width="10"/><g transform="translate(${bx+5},${by-214})"><rect width="180" height="116" fill="#f7f5f0"/><path d="M76 0h28v116h-28zM0 44h180v28h-180z" fill="#c9302c"/><rect width="180" height="116" fill="none" stroke="#000" stroke-width="5"/></g>`;
B+=`<g transform="translate(60,0) rotate(-3 180 360)"><path d="M20 760V70L180 -30L340 70V760Z" fill="#8a5a33" stroke="#1d0f06" stroke-width="9"/>${[60,110,170,230,290].map((x,i)=>`<path d="M${x} 60q${i%2?12:-12} 340 0 700" fill="none" stroke="#5a371c" stroke-width="5"/>`).join('')}<rect x="38" y="190" width="284" height="200" rx="18" fill="#dcb57e" stroke="#5a371c" stroke-width="6"/>${carve('CRO',180,345,150)}</g>`;
B+=T_('LA ÚLTIMA PISTA',430,152,116,'#fff')+`</svg>`;
// C: countryball in front of an empty palisade
let C=head+`<rect width="1280" height="720" fill="#2a0e05"/><g transform="translate(760,360)">`;
for(let i=0;i<36;i++){const a=i*Math.PI/18,b=a+.09;C+=`<path d="M0 0 L${Math.cos(a)*1200} ${Math.sin(a)*1200} L${Math.cos(b)*1200} ${Math.sin(b)*1200}Z" fill="${i%2?'#ff8a1f':'#ffc53a'}" opacity=".55"/>`}
const star=(R,r,n,fill)=>{let d='';for(let i=0;i<n*2;i++){const a=i*Math.PI/n,q=i%2?r:R*(.85+.3*rnd());d+=(i?'L':'M')+Math.cos(a)*q+' '+Math.sin(a)*q}return `<path d="${d}Z" fill="${fill}"/>`};
C+=star(430,270,18,'#e8451a')+star(310,200,15,'#ffb02a')+star(180,120,13,'#fff2b0')+`</g><rect y="590" width="1280" height="130" fill="#6f8a3c" stroke="#000" stroke-width="8"/>`;
for(let i=0;i<12;i++){const x=560+i*62,h=250+(i%3)*18;if(i>3&&i<7)continue;C+=`<path d="M${x} 640V${640-h}L${x+30} ${600-h}L${x+60} ${640-h}V640Z" fill="${i%2?'#8d5f38':'#a06f44'}" stroke="#000" stroke-width="7"/>`}
C+=`<path d="M870 640V430L905 392L940 430V640Z" fill="#b98250" stroke="#000" stroke-width="7"/><rect x="846" y="452" width="118" height="78" rx="8" fill="#e6c08a" stroke="#000" stroke-width="6"/>${carve('CRO',905,513,60)}`;
const eye=(x,y,k=1)=>`<ellipse cx="${x}" cy="${y}" rx="${34*k}" ry="${46*k}" fill="#fff" stroke="#000" stroke-width="8"/>`;
C+=`<clipPath id="b"><circle cx="290" cy="475" r="215"/></clipPath><g clip-path="url(#b)"><rect x="60" y="240" width="460" height="460" fill="#f7f5f0"/><path d="M345 240h70v460h-70zM60 500h460v66h-460z" fill="#c9302c"/></g><circle cx="290" cy="475" r="215" fill="none" stroke="#000" stroke-width="11"/>`+eye(265,420,1.3)+eye(400,420,1.3)+`<circle cx="285" cy="424" r="11"/><circle cx="420" cy="424" r="11"/><path d="M205 332l70 -24M455 332l-66 -24" stroke="#000" stroke-width="15" stroke-linecap="round"/><path d="M470 300q-30 46 0 60q30 -14 0 -60Z" fill="#7fd4ff" stroke="#000" stroke-width="6"/><path d="M60 300C150 232 420 226 520 290L470 268L440 150C380 118 220 118 166 156L140 268Z" fill="#3a2a20" stroke="#000" stroke-width="10" stroke-linejoin="round"/>`;
C+=T_('¿DÓNDE ESTÁN',860,150,118,'#fff','text-anchor="middle"')+T_('TODOS?',880,296,150,'#ff8c14','text-anchor="middle"')+'</svg>';
const b=await chromium.launch(),p=await b.newPage({viewport:{width:1280,height:720}});
for(const[n,h]of[['A',A],['B',B],['C',C]]){await p.setContent(h);await p.evaluate('document.fonts.ready');await p.screenshot({path:`../rk/28_roanoke_${n}.jpg`,type:'jpeg',quality:93})}
await b.close();
