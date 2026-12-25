import fs from 'fs';import {createRequire} from 'module';
import {geoMercator,geoPath} from 'd3-geo';import {feature} from 'topojson-client';
const require=createRequire('/home/user/youtube_auto_pipeline/tools/history_map/package.json');
let chromium;try{({chromium}=require('playwright'))}catch{({chromium}=createRequire('/tmp/x.js')('playwright'))}
const H='/home/user/youtube_auto_pipeline/tools/history_map/public';
const C=feature(JSON.parse(fs.readFileSync(process.env.COUNTRIES||'countries-50m.json')),'countries').features;
const b64=f=>fs.readFileSync(f).toString('base64');
const font=`<style>@font-face{font-family:D;src:url(data:font/ttf;base64,${b64(H+'/fonts/MapDisplay.ttf')})}text{font-family:D;font-weight:700}</style>`;
const su=`data:image/svg+xml;base64,${b64(H+'/flags/su.svg')}`;
const map=(center,scale,at)=>{const p=geoMercator().center(center).scale(scale).translate(at).clipExtent([[-20,-20],[1300,740]]);return {p,path:geoPath(p)}};
const by=id=>C.filter(f=>f.id===id);
const relief=(id,freq,seed,depth)=>`<filter id="${id}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="${freq}" numOctaves="6" seed="${seed}"/><feDiffuseLighting surfaceScale="${depth}" diffuseConstant="1.15" lighting-color="#fff"><feDistantLight azimuth="315" elevation="50"/></feDiffuseLighting></filter>`;
// land shaded like terrain: flat colour multiplied by a lit noise surface
const shaded=(d,fill,filt,clip,op=.85)=>`<clipPath id="${clip}"><path d="${d}"/></clipPath><g clip-path="url(#${clip})" style="isolation:isolate"><rect width="1280" height="720" fill="${fill}"/><rect width="1280" height="720" filter="url(#${filt})" opacity="${op}" style="mix-blend-mode:multiply"/></g>`;
const all=(path,fs_)=>fs_.map(f=>path(f)||'').join('');
const nuke=(x,y,r)=>`<g transform="translate(${x} ${y})"><circle r="${r*1.25}" fill="#000" opacity=".35" cy="6"/><circle r="${r}" fill="#FFD21F" stroke="#111" stroke-width="${r*.12}"/>${[0,120,240].map(a=>`<path transform="rotate(${a})" d="M ${-r*.34} ${-r*.59} A ${r*.68} ${r*.68} 0 0 1 ${r*.34} ${-r*.59} L ${r*.11} ${-r*.19} A ${r*.22} ${r*.22} 0 0 0 ${-r*.11} ${-r*.19} Z" fill="#111"/>`).join('')}<circle r="${r*.14}" fill="#111"/></g>`;
const svg=b=>`<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">${font}${b}</svg>`;

// A: terrain map, one red country, black title boxes, curved arrow
function A(){const {p,path}=map([30,50],1750,[800,390]);const [x,y]=p([30.1,51.39]);
 const land=all(path,C),ua=all(path,by('804'));
 return svg(`<defs>${relief('t','0.012',7,9)}${relief('u','0.016',3,7)}</defs><rect width="1280" height="720" fill="#4FA3A8"/>
 <path d="${land}" fill="none" stroke="#9FE0DC" stroke-width="16" opacity=".55"/>${shaded(land,'#D9CF8E','t','c1')}
 <path d="${land}" fill="none" stroke="#6b6a45" stroke-width="1.5"/>
 <path d="${ua}" fill="#000" opacity=".4" transform="translate(9 12)"/>${shaded(ua,'#E4212B','u','c2',.6)}<path d="${ua}" fill="none" stroke="#fff" stroke-width="6" stroke-linejoin="round"/>
 ${nuke(x,y,46)}
 <rect x="40" y="70" width="560" height="122" fill="#0d0d0f"/><text x="320" y="165" font-size="96" fill="#fff" text-anchor="middle" textLength="500" lengthAdjust="spacingAndGlyphs">CHERNÓBIL</text>
 <rect x="40" y="200" width="560" height="122" fill="#0d0d0f"/><text x="320" y="295" font-size="96" fill="#FF2D2D" text-anchor="middle" textLength="500" lengthAdjust="spacingAndGlyphs">¿QUÉ FALLÓ?</text>
 <path d="M250 345 C 270 520, 500 560, ${x-75} ${y+40}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="34" stroke-linecap="round" transform="translate(5 8)"/>
 <path d="M250 345 C 270 520, 500 560, ${x-75} ${y+40}" fill="none" stroke="#fff" stroke-width="26" stroke-linecap="round"/>
 <path d="M${x-48} ${y+18} L${x-126} ${y+22} L${x-82} ${y+92} Z" fill="#fff"/>`)}

// B: dark satellite map, gold region, flag, big white headline
function B(){const {p,path}=map([22,55],1000,[640,430]);const [x,y]=p([30.1,51.39]),[sx,sy]=p([18.17,60.4]);
 const land=all(path,C),g=all(path,[...by('804'),...by('112')]),se=all(path,by('752'));
 return svg(`<defs>${relief('t','0.014',11,8)}<radialGradient id="v"><stop offset="55%" stop-color="#000" stop-opacity="0"/><stop offset="100%" stop-color="#000" stop-opacity=".7"/></radialGradient></defs>
 <rect width="1280" height="720" fill="#0B2440"/><path d="${land}" fill="none" stroke="#2f6b93" stroke-width="12" opacity=".5"/>${shaded(land,'#47604A','t','c1')}<path d="${land}" fill="none" stroke="#8fa58c" stroke-width="1.2" opacity=".7"/>
 <path d="${g}" fill="#000" opacity=".5" transform="translate(8 11)"/>${shaded(g,'#FFC928','t','c2',.55)}<path d="${g}" fill="none" stroke="#FFF2B0" stroke-width="4"/>
 ${shaded(se,'#E4212B','t','c3',.5)}<path d="${se}" fill="none" stroke="#fff" stroke-width="3.5"/>
 <rect width="1280" height="720" fill="url(#v)"/>
 <path d="M${x} ${y-36} Q ${x+20} ${sy+10} ${sx+22} ${sy+6}" fill="none" stroke="#B6FF3B" stroke-width="13" stroke-dasharray="26 17" stroke-linecap="round"/>
 <path d="M${sx+2} ${sy} l46 -22 l-6 48 Z" fill="#B6FF3B"/>
 <rect x="${x+75}" y="${y-165}" width="10" height="170" fill="#e8e8e8"/><circle cx="${x+80}" cy="${y-167}" r="10" fill="#FFC928"/>
 <image href="${su}" x="${x+85}" y="${y-160}" width="190" height="112" preserveAspectRatio="none"/><rect x="${x+85}" y="${y-160}" width="190" height="112" fill="none" stroke="#fff" stroke-width="4"/>
 ${nuke(x,y,30)}
 <text x="640" y="140" font-size="118" fill="#fff" stroke="#000" stroke-width="16" paint-order="stroke" text-anchor="middle" textLength="1200" lengthAdjust="spacingAndGlyphs">LLEGÓ HASTA SUECIA</text>`)}

// C: countryball cartoon, orange headline, burst
function D(){const flagSU=(id)=>`<rect x="-135" y="-135" width="270" height="270" fill="#CC0000"/><image href="${su}" x="-138" y="-28" width="440" height="270" preserveAspectRatio="xMinYMin slice"/>`;
 const flagSE=()=>`<rect x="-135" y="-135" width="270" height="270" fill="#1565B0"/><rect x="-135" y="-10" width="270" height="52" fill="#FFD21F"/><rect x="-62" y="-135" width="52" height="270" fill="#FFD21F"/>`;
 const eyes=(k)=>`<g fill="#fff" stroke="#111" stroke-width="7" stroke-linejoin="round">${k==='angry'?'<path d="M-72 -40 L-12 -12 Q-30 26 -58 6 Z"/><path d="M72 -40 L12 -12 Q30 26 58 6 Z"/>':'<ellipse cx="-40" cy="-12" rx="27" ry="36"/><ellipse cx="40" cy="-12" rx="27" ry="36"/><path fill="none" d="M-72 -66 L-22 -82 M72 -66 L22 -82"/>'}</g>`;
 const ball=(x,y,r,flag,id,eye,extra='')=>`<g transform="translate(${x} ${y}) scale(${r/130})"><ellipse cy="138" rx="120" ry="22" fill="#000" opacity=".4"/><clipPath id="${id}"><circle r="130"/></clipPath><g clip-path="url(#${id})">${flag}<path d="M-130 20 Q0 190 130 20 L135 140 L-135 140 Z" fill="#000" opacity=".22"/></g><circle r="130" fill="none" stroke="#111" stroke-width="9"/>${eyes(eye)}${extra}</g>`;
 const burst=(cx,cy,R,r,n,f)=>`<polygon points="${Array.from({length:n*2},(_,i)=>{const a=i*Math.PI/n,q=i%2?r:R*(1-.25*((i*7)%5)/5);return `${cx+q*Math.cos(a)},${cy+q*Math.sin(a)}`}).join(' ')}" fill="${f}"/>`;
 const hat=`<g transform="translate(0 -24)" stroke="#111" stroke-width="7" stroke-linejoin="round"><path d="M-95 -92 Q-90 -185 0 -185 Q90 -185 95 -92 Z" fill="#e9eef2"/><path d="M-112 -92 H112 V-68 H-112 Z" fill="#c9d2da"/></g>`;
 return svg(`<defs>${relief('s','0.008',4,4)}<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c1a22"/><stop offset=".65" stop-color="#5a2a1c"/><stop offset="1" stop-color="#1a1210"/></linearGradient><linearGradient id="or" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE45A"/><stop offset="1" stop-color="#FF6A13"/></linearGradient></defs>
 <rect width="1280" height="720" fill="url(#bg)"/><rect width="1280" height="720" filter="url(#s)" opacity=".35" style="mix-blend-mode:multiply"/>
 ${burst(640,420,330,170,16,'#FF5A14')}${burst(640,420,235,120,13,'#FFB31F')}${burst(640,420,140,70,11,'#FFF3A6')}
 <g fill="#141014"><path d="M500 640 V430 H560 V360 H585 V250 H620 V360 H640 V300 L700 345 V430 H790 V640 Z"/><path d="M0 720 V610 Q220 570 450 640 Q660 590 880 645 Q1080 575 1280 615 V720 Z"/></g>
 ${[252,285,318].map(y=>`<rect x="585" y="${y}" width="35" height="15" fill="#d8392f"/>`).join('')}
 ${ball(285,510,165,flagSU(),'b1','worry',hat)}${ball(995,510,165,flagSE(),'b2','angry')}
 ${nuke(640,535,62)}
 <text x="640" y="170" font-size="170" fill="url(#or)" stroke="#111" stroke-width="24" stroke-linejoin="round" paint-order="stroke" text-anchor="middle" textLength="1180" lengthAdjust="spacingAndGlyphs">CHERNÓBIL 1986</text>`)}

const br=await chromium.launch();const pg=await br.newPage({viewport:{width:1280,height:720}});
for(const [n,f] of [['a_mapa',A],['b_nube',B],['c_balls',D]]){await pg.setContent(`<body style="margin:0">${f()}</body>`);await pg.evaluate(()=>document.fonts.ready);await pg.waitForTimeout(500);await pg.screenshot({path:`out/portada_${n}.jpg`,quality:92,type:'jpeg'});}
await br.close();
