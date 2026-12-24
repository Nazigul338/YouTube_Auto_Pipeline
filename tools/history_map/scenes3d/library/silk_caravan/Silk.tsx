import React from "react";
import { AbsoluteFill, Easing, interpolate, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { PaintLayer } from "./PaintLayer";
import { CamState, geoToScreen, project, useGeo, W } from "./geo";
import { DISPLAY, SERIF } from "./fonts";
import caps from "./caps.json";

type LL = [number, number];
const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const io = Easing.inOut(Easing.cubic), out = Easing.out(Easing.cubic);
const GOLD = "#F6C453", INK = "#2A160B", RED = "#B3262E", CREAM = "#FBF0D6";
const useT = () => useCurrentFrame() / useVideoConfig().fps;
const cam = (ll: LL, z: number): CamState => { const [cx, cy] = project(ll); return { cx, cy, z, rot: 0 }; };
const mix = (a: CamState, b: CamState, u: number): CamState => ({ cx: a.cx + (b.cx - a.cx) * u, cy: a.cy + (b.cy - a.cy) * u, z: Math.exp(Math.log(a.z) + (Math.log(b.z) - Math.log(a.z)) * u), rot: 0 });

const CITY: [string, LL, number, number, string][] = [ // name, place, label offset
  ["CHANG'AN", [108.9, 34.3], -34, 48, "middle"], ["DUNHUANG", [94.7, 40.1], 0, -30, "middle"], ["KASGAR", [76, 39.5], 14, 48, "middle"],
  ["SAMARCANDA", [66.97, 39.65], 0, -30, "middle"], ["MERV", [61.8, 37.6], 0, 46, "middle"], ["CTESIFONTE", [44.6, 33.1], 0, 48, "middle"], ["ANTIOQUÍA", [36.2, 36.2], 26, -30, "middle"],
];
const ROUTE: LL[] = [[108.9, 34.3], [103.8, 36.1], [98.5, 39.4], [94.7, 40.1], [89.2, 42.6], [82.9, 41.7], [76, 39.5], [71.5, 40.4], [66.97, 39.65], [61.8, 37.6], [57.2, 36.3], [51.4, 35.6], [48.5, 34.8], [44.6, 33.1], [40.9, 34.8], [38.3, 34.6], [36.2, 36.2]];
const SIDE: LL[][] = [[[94.7, 40.1], [88, 39], [79.9, 37.1], [76, 39.5]], [[76, 39.5], [70.5, 37], [66.9, 36.8], [61.8, 37.6]], [[66.9, 36.8], [69.2, 34.5], [72.8, 33.7], [77.2, 28.6]], [[36.2, 36.2], [32.5, 38], [29, 41]], [[66.97, 39.65], [58, 43.5], [48, 46.3], [39, 47.2]], [[44.6, 33.1], [47.8, 30.5]]];
// smooth line through the points, dense enough to walk along
const dense = (p: LL[]) => { const o: LL[] = []; for (let i = 0; i < p.length - 1; i++) { const a = p[Math.max(0, i - 1)], b = p[i], c = p[i + 1], d = p[Math.min(p.length - 1, i + 2)]; for (let k = 0; k < 14; k++) { const t = k / 14, f = (j: 0 | 1) => 0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t); o.push([f(0), f(1)]); } } o.push(p[p.length - 1]); return o; };
const MAIN = dense(ROUTE), SIDES = SIDE.map(dense);
const at = (p: LL[], u: number): LL => { const q = Math.min(p.length - 1.0001, Math.max(0, u * (p.length - 1))), i = Math.floor(q), f = q - i; return [p[i][0] + (p[i + 1][0] - p[i][0]) * f, p[i][1] + (p[i + 1][1] - p[i][1]) * f]; };
const path = (c: CamState, p: LL[], a: number, b: number) => { const n = p.length - 1, pts: LL[] = [at(p, a)]; for (let i = Math.ceil(a * n + 0.001); i < b * n; i++) pts.push(p[i]); pts.push(at(p, b)); return pts.map((x, i) => { const s = geoToScreen(c, x); return `${i ? "L" : "M"}${s[0].toFixed(1)} ${s[1].toFixed(1)}`; }).join(""); };
const idx = (ll: LL) => { let b = 0, m = 1e9; MAIN.forEach((p, i) => { const d = Math.hypot(p[0] - ll[0], p[1] - ll[1]); if (d < m) { m = d; b = i; } }); return b / (MAIN.length - 1); };
const Label: React.FC<{ x: number; y: number; s: number; o: number; children: string; size?: number }> = ({ x, y, s, o, children, size = 38 }) => (
  <text x={x} y={y} textAnchor="middle" opacity={o} transform={`rotate(0) translate(${x * (1 - s)} ${y * (1 - s)}) scale(${s})`} style={{ fontFamily: SERIF, fontWeight: 800, fontSize: size, letterSpacing: 1.5, fill: CREAM, stroke: INK, strokeWidth: 9, paintOrder: "stroke", strokeLinejoin: "round" }}>{children}</text>);
const Dot: React.FC<{ x: number; y: number; r: number; hot?: number }> = ({ x, y, r, hot = 0 }) => (<g>{hot > 0 && hot < 1 && <circle cx={x} cy={y} r={r + 60 * hot} fill="none" stroke={GOLD} strokeWidth={6 * (1 - hot)} />}<circle cx={x} cy={y} r={r} fill={RED} stroke={CREAM} strokeWidth={5} /></g>);
const Bale: React.FC<{ x: number; y: number; c: string }> = ({ x, y, c }) => (<g transform={`translate(${x} ${y - 46})`}><ellipse cx={0} cy={44} rx={30} ry={8} fill="rgba(20,10,0,.35)" /><rect x={-34} y={-24} width={68} height={50} rx={14} fill={c} stroke={INK} strokeWidth={5} /><path d="M-12 -24V26M12 -24V26" stroke={CREAM} strokeWidth={6} /></g>);
const SEG = ["#E9573F", "#F6C453", "#4FB286", "#5AA9E6", "#C77DDB", "#F28C38"];

const MapOne: React.FC = () => { // global 15.75 - 25.35
  const t = useT(), geo = useGeo("basemap/none.geojson"); if (!geo) return null;
  const u = interpolate(t, [0.35, 3.7], [0, 1], { ...cl, easing: Easing.inOut(Easing.sin) });
  const head = at(MAIN, u), wide = cam([72.5, 36.5], 2.24 + 0.018 * Math.max(0, t - 5)), foll = cam([interpolate(u, [0, 1], [104, 44]), interpolate(u, [0, 0.4, 1], [35.6, 39.5, 36])], interpolate(t, [0, 3.7], [6.4, 5.4], cl));
  const c = mix(foll, wide, interpolate(t, [3.0, 4.9], [0, 1], { ...cl, easing: io }));
  const sideU = interpolate(t, [1.1, 5.0], [0, 1], cl);
  const relay0 = 7.05 - 0.0, stops = CITY.map((k) => idx(k[1])); // "La carga cambiaba de manos..."
  const rt = interpolate(t, [relay0, relay0 + 2.35], [0, stops.length - 1], cl), ri = Math.min(stops.length - 2, Math.floor(rt)), rf = io(Math.min(1, (rt - ri) * 1.25));
  const bale = geoToScreen(c, at(MAIN, stops[ri] + (stops[ri + 1] - stops[ri]) * rf)), hop = Math.sin(Math.PI * rf) * 26;
  const hs = geoToScreen(c, head), km = Math.round(interpolate(t, [2.4, 4.2], [0, 6000], { ...cl, easing: out }) / 50) * 50;
  return (<AbsoluteFill><PaintLayer geo={geo} cam={c} lit={[]} />
    <svg width={1080} height={1920} style={{ position: "absolute", willChange: "transform" }}>
      {SIDES.map((p, i) => { const v = interpolate(sideU, [0.1 + i * 0.12, 0.42 + i * 0.12], [0, 1], cl); return v > 0 ? <path key={i} d={path(c, p, 0, v)} fill="none" stroke={CREAM} strokeOpacity={0.85} strokeWidth={6} strokeDasharray="3 15" strokeLinecap="round" /> : null; })}
      <path d={path(c, MAIN, 0, Math.max(0.002, u))} fill="none" stroke={INK} strokeOpacity={0.55} strokeWidth={19} strokeLinecap="round" strokeLinejoin="round" />
      <path d={path(c, MAIN, 0, Math.max(0.002, u))} fill="none" stroke={GOLD} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" />
      {t > relay0 && stops.slice(0, -1).map((s, i) => (i <= ri ? <path key={i} d={path(c, MAIN, s, i < ri ? stops[i + 1] : s + (stops[i + 1] - s) * Math.max(0.01, rf))} fill="none" stroke={SEG[i]} strokeWidth={13} strokeLinecap="round" /> : null))}
      {CITY.map(([n, ll, dx, dy], i) => { const on = stops[i], a = interpolate(u, [on - 0.045, on - 0.004], [0, 1], cl); if (a <= 0) return null; const s = geoToScreen(c, ll), hot = t > relay0 ? interpolate(rt, [i, i + 0.7], [0, 1], cl) : interpolate(u, [on, on + 0.12], [0, 1], cl); return <g key={n}><Dot x={s[0]} y={s[1]} r={13 * a} hot={hot} /><Label x={s[0] + dx} y={s[1] + dy} s={0.7 + 0.3 * a} o={a} size={interpolate(c.z, [2.4, 5], [31, 42], cl)}>{n}</Label></g>; })}
      {u > 0 && u < 1 && <circle cx={hs[0]} cy={hs[1]} r={17} fill={CREAM} stroke={RED} strokeWidth={8} />}
      {t > relay0 && <Bale x={bale[0]} y={bale[1] - hop} c={SEG[ri]} />}
    </svg>
    <div style={{ position: "absolute", top: 330, width: "100%", textAlign: "center", opacity: interpolate(t, [2.35, 2.7, 6.3, 6.7], [0, 1, 1, 0], cl) }}><span style={big(120)}>+{km >= 1000 ? `${Math.floor(km / 1000)} ${String(km % 1000).padStart(3, "0")}` : km}<span style={{ fontSize: 66 }}> km</span></span></div>
  </AbsoluteFill>);
};
const PERS: LL[] = dense([[52.9, 31.5], [48.5, 34.2], [43.5, 36.4], [38.5, 38.2], [33, 39.8], [28.98, 41.02]]);
const MapTwo: React.FC = () => { // global 39.0 - 41.0
  const t = useT(), geo = useGeo("basemap/none.geojson"); if (!geo) return null;
  const u = interpolate(t, [0.05, 1.15], [0, 1], { ...cl, easing: Easing.inOut(Easing.quad) }), c = mix(cam([40.6, 37], 6.1), cam([31.4, 40.2], 12), interpolate(t, [0.1, 2.0], [0, 1], { ...cl, easing: io }));
  const h = geoToScreen(c, at(PERS, u)), k = geoToScreen(c, [28.98, 41.02]), a = interpolate(t, [0.75, 1.05], [0, 1], { ...cl, easing: Easing.out(Easing.back(1.6)) }), p = geoToScreen(c, [52.9, 31.5]);
  return (<AbsoluteFill><PaintLayer geo={geo} cam={c} lit={[]} /><svg width={1080} height={1920} style={{ position: "absolute", willChange: "transform" }}>
    <path d={path(c, PERS, 0, Math.max(0.01, u))} fill="none" stroke={INK} strokeOpacity={0.5} strokeWidth={20} strokeLinecap="round" /><path d={path(c, PERS, 0, Math.max(0.01, u))} fill="none" stroke={GOLD} strokeWidth={10} strokeDasharray="26 17" strokeLinecap="round" />
    <Label x={p[0] - 30} y={p[1] + 56} s={1} o={1} size={54}>PERSIA</Label>
    {u < 1 && <circle cx={h[0]} cy={h[1]} r={18} fill={CREAM} stroke={RED} strokeWidth={8} />}
    {a > 0 && <><Dot x={k[0]} y={k[1]} r={20 * a} hot={interpolate(t, [0.9, 1.7], [0, 1], cl)} /><Label x={k[0] + 60} y={k[1] - 58} s={Math.max(0.01, a)} o={1} size={64}>CONSTANTINOPLA</Label></>}
  </svg></AbsoluteFill>);
};

const big = (size: number, color = CREAM): React.CSSProperties => ({ fontFamily: DISPLAY, fontWeight: 700, fontSize: size, color, letterSpacing: 1, WebkitTextStroke: `${Math.round(size * 0.1)}px ${INK}`, paintOrder: "stroke fill", textShadow: "0 8px 22px rgba(30,12,0,.45)", fontVariantNumeric: "tabular-nums" } as React.CSSProperties);
const Tag: React.FC<{ from: number; to: number; top: number; children: React.ReactNode }> = ({ from, to, top, children }) => { // a parchment strip that unrolls
  const t = useT(); if (t < from || t > to) return null; const a = interpolate(t, [from, from + 0.3], [0, 1], { ...cl, easing: out }), o = interpolate(t, [to - 0.18, to], [1, 0], cl);
  return <div style={{ position: "absolute", top, width: "100%", display: "flex", justifyContent: "center", opacity: o }}><div style={{ clipPath: `inset(-20px ${50 - 50 * a}% -20px ${50 - 50 * a}%)`, background: "linear-gradient(#F7E8C6,#EBD3A0)", borderTop: `5px solid ${RED}`, borderBottom: `5px solid ${RED}`, padding: "16px 44px 20px", zoom: 1.18, textAlign: "center", color: INK, fontFamily: SERIF, fontWeight: 800, boxShadow: "0 12px 34px rgba(40,18,0,.4)" }}>{children}</div></div>; };
const Overlays: React.FC = () => { const t = useT();
  const yr = Math.round(interpolate(t, [10.55, 14.05], [100, 1877], { ...cl, easing: Easing.inOut(Easing.quad) }));
  const chip = (s: number, txt: string, y: number, col: string) => { const a = interpolate(t, [s, s + 0.22], [0, 1], { ...cl, easing: Easing.out(Easing.back(1.8)) }); return a > 0 && t < 30.95 ? <div key={txt} style={{ position: "absolute", top: y, width: "100%", textAlign: "center", transform: `scale(${a})` }}><span style={big(txt.length > 5 ? 118 : 96, col)}>{txt}</span></div> : null; };
  const stamp = interpolate(t, [35.55, 35.75], [0, 1], { ...cl, easing: Easing.in(Easing.quad) });
  return (<AbsoluteFill>
    {t > 10.4 && t < 15.75 && <div style={{ position: "absolute", top: 300, width: "100%", textAlign: "center", opacity: interpolate(t, [10.4, 10.7], [0, 1], cl), transform: `scale(${1 + 0.12 * interpolate(t, [14.05, 14.15, 14.45], [0, 1, 0], cl)})` }}><span style={big(190, t >= 14.05 ? GOLD : CREAM)}>{yr}</span></div>}
    <Tag from={12.55} to={15.72} top={560}><div style={{ fontSize: 66, fontStyle: "italic" }}>«Seidenstraße»</div><div style={{ fontSize: 36, marginTop: 4 }}>Ferdinand von Richthofen</div></Tag>
    {t > 27.7 && [chip(28.0, "FRÍO", 270, "#BFE3FF"), chip(28.66, "SED", 385, "#FFD79A"), chip(29.75, "+150 KG", 500, GOLD)]}
    <Tag from={33.98} to={36.32} top={300}><div style={{ fontSize: 54 }}>Plinio el Viejo</div><div style={{ fontSize: 36, marginTop: 2 }}>Roma, siglo I</div></Tag>
    {stamp > 0 && t < 36.35 && <div style={{ position: "absolute", top: 505, width: "100%", textAlign: "center", opacity: stamp, transform: `rotate(-9deg) scale(${2.1 - 1.1 * stamp})` }}><span style={{ fontFamily: DISPLAY, fontWeight: 700, fontSize: 110, color: RED, border: `11px solid ${RED}`, borderRadius: 18, padding: "0 34px 8px", background: "rgba(251,240,214,.88)", letterSpacing: 6 }}>FALSO</span></div>}
    <Tag from={36.9} to={38.95} top={300}><div style={{ fontSize: 60 }}>Siglo VI</div></Tag>
    <Tag from={41.6} to={44.65} top={300}><div style={{ fontSize: 34 }}>según el cronista</div><div style={{ fontSize: 54 }}>Teófanes de Bizancio</div></Tag>
  </AbsoluteFill>); };
const Captions: React.FC = () => { const t = useT(), G = caps.groups; const i = G.findIndex((g, k) => t >= g[0].start - 0.06 && t < (k + 1 < G.length ? Math.min(G[k + 1][0].start - 0.06, g[g.length - 1].end + 0.7) : g[g.length - 1].end + 0.5)); if (i < 0) return null;
  const g = G[i], q = g[g.length - 1].w.endsWith("?"), a = interpolate(t, [g[0].start - 0.06, g[0].start + 0.1], [0, 1], { ...cl, easing: out });
  return <div style={{ position: "absolute", top: 1235, left: 90, right: 90, height: 230, display: "flex", alignItems: "center", justifyContent: "center", transform: `translateY(${(1 - a) * 22}px) scale(${q ? 1.18 : 1})`, opacity: a }}><div style={{ textAlign: "center", textWrap: "balance", fontFamily: SERIF, fontWeight: 800, fontSize: 68, lineHeight: 1.2 } as React.CSSProperties}>{g.map((w, k) => <React.Fragment key={k}><span style={{ color: t >= w.start - 0.03 && (k + 1 === g.length || t < g[k + 1].start - 0.03) ? GOLD : "#FFFDF5", WebkitTextStroke: `11px ${INK}`, paintOrder: "stroke fill", textShadow: "0 5px 16px rgba(20,8,0,.55)" } as React.CSSProperties}>{w.w}</span>{k + 1 < g.length ? " " : ""}</React.Fragment>)}</div></div>; };

// clip, start, end (seconds)
export const CUTS: [string, number, number][] = [["a", 0, 3.95], ["b", 3.95, 6.95], ["c", 6.95, 10.2], ["d", 10.2, 15.75], ["f", 25.35, 27.7], ["f2", 27.7, 31], ["g", 31, 33.9], ["h", 33.9, 36.35], ["i", 36.35, 39], ["j", 41, 44.75], ["k", 44.75, 47], ["l", 47, 52.2]];
const F = (s: number) => Math.round(s * 30);
const Punch: React.FC<{ children: React.ReactNode }> = ({ children }) => { const f = useCurrentFrame(); return <AbsoluteFill style={f < 7 ? { transform: `scale(${interpolate(f, [0, 7], [1.045, 1], { ...cl, easing: out })})` } : undefined}>{children}{f < 4 && <AbsoluteFill style={{ background: "#FFE9BF", opacity: interpolate(f, [0, 4], [0.28, 0], cl) }} />}</AbsoluteFill>; };
export const Silk: React.FC = () => (<AbsoluteFill style={{ background: "#000" }}>
  {CUTS.map(([n, a, b], i) => <Sequence key={n} from={F(a)} durationInFrames={F(b) - F(a)}>{i ? <Punch><OffthreadVideo muted src={staticFile(`clips/sh_${n}.mp4`)} /></Punch> : <OffthreadVideo muted src={staticFile(`clips/sh_${n}.mp4`)} />}</Sequence>)}
  <Sequence from={F(15.75)} durationInFrames={F(25.35) - F(15.75)}><Punch><MapOne /></Punch></Sequence>
  <Sequence from={F(39)} durationInFrames={F(41) - F(39)}><Punch><MapTwo /></Punch></Sequence>
  <Overlays /><Captions />
</AbsoluteFill>);
