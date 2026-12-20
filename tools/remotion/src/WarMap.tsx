import React from 'react';
import {AbsoluteFill, Easing, interpolate, random, useCurrentFrame, useVideoConfig, type CalculateMetadataFunction} from 'remotion';
import {useFont} from './CineSequence';

// Animated historical war map. Real Natural Earth coastlines (projected in Python → SVG paths), animated region growth
// (approximate frontiers), army routes drawn progressively with moving rider markers, city markers and a changing date.
export type XY = readonly [number, number];
export type MapRegion = {readonly label: string; readonly color: string; readonly pts: XY[]; readonly from: number; readonly to: number; readonly opacity?: number; readonly dy?: number};
export type MapRoute = {readonly pts: XY[]; readonly from: number; readonly to: number; readonly color: string; readonly dashed?: boolean; readonly label?: string; readonly width?: number};
export type MapCity = {readonly x: number; readonly y: number; readonly label: string; readonly at: number; readonly dx?: number; readonly dy?: number};
export type MapDate = {readonly text: string; readonly from: number; readonly to: number};
export type WarMapProps = {
  readonly seed: string; readonly seconds: number; readonly land: string[]; readonly lakes: string[];
  readonly regions: MapRegion[]; readonly routes: MapRoute[]; readonly cities: MapCity[]; readonly dates: MapDate[];
  readonly cam: {readonly z0: number; readonly z1: number; readonly x0: number; readonly y0: number; readonly x1: number; readonly y1: number};
  readonly title: string; readonly note: string;
};
export const calculateWarMapMetadata: CalculateMetadataFunction<WarMapProps> = ({props}) => ({
  durationInFrames: Math.max(1, Math.round(props.seconds * 30)),
});

const GOLD = '#e6b85c';
const polyLen = (pts: readonly XY[]) => pts.slice(1).reduce((a, p, i) => a + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);
const pointAt = (pts: readonly XY[], d: number): {x: number; y: number; a: number} => {
  let rest = d;
  for (let i = 1; i < pts.length; i++) {
    const seg = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    if (rest <= seg || i === pts.length - 1) {
      const k = Math.min(1, rest / Math.max(1e-6, seg));
      return {x: pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * k, y: pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * k,
        a: Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])};
    }
    rest -= seg;
  }
  return {x: pts[0][0], y: pts[0][1], a: 0};
};
const partial = (pts: readonly XY[], k: number): string => {
  const total = polyLen(pts) * k;
  let acc = 0;
  const out: string[] = [`M${pts[0][0]},${pts[0][1]}`];
  for (let i = 1; i < pts.length; i++) {
    const seg = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    if (acc + seg >= total) {
      const f = (total - acc) / Math.max(1e-6, seg);
      out.push(`L${pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f},${pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f}`);
      return out.join(' ');
    }
    acc += seg;
    out.push(`L${pts[i][0]},${pts[i][1]}`);
  }
  return out.join(' ');
};
const clampE = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const WarMap: React.FC<WarMapProps> = (p) => {
  useFont();
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const sec = frame / fps;
  const kcam = interpolate(sec, [0, p.seconds], [0, 1], {...clampE, easing: Easing.bezier(0.4, 0, 0.3, 1)});
  const z = p.cam.z0 + (p.cam.z1 - p.cam.z0) * kcam;
  const cx = p.cam.x0 + (p.cam.x1 - p.cam.x0) * kcam;
  const cy = p.cam.y0 + (p.cam.y1 - p.cam.y0) * kcam;
  const appear = (from: number, dur = 0.7) => interpolate(sec, [from, from + dur], [0, 1], {...clampE, easing: Easing.out(Easing.cubic)});

  return (
    <AbsoluteFill style={{backgroundColor: '#06101c', overflow: 'hidden'}}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{fontFamily: 'Montserrat, DejaVu Sans, Arial, sans-serif'}}>
        <defs>
          <radialGradient id="sea" cx="50%" cy="45%" r="75%"><stop offset="0" stopColor="#14304a" /><stop offset="1" stopColor="#050c16" /></radialGradient>
          <linearGradient id="landg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#5b4a33" /><stop offset="0.5" stopColor="#7a6444" /><stop offset="1" stopColor="#4a3b29" /></linearGradient>
          <filter id="paper" x="0" y="0" width="100%" height="100%">
            <feTurbulence type="fractalNoise" baseFrequency="0.012 0.02" numOctaves="4" seed={7} result="n" />
            <feColorMatrix in="n" type="matrix" values="0 0 0 0 0.12  0 0 0 0 0.09  0 0 0 0 0.05  0 0 0 0.9 -0.18" result="m" />
            <feComposite in="m" in2="SourceGraphic" operator="in" />
          </filter>
          <filter id="glow"><feGaussianBlur stdDeviation="5" result="g" /><feMerge><feMergeNode in="g" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
          <filter id="soft"><feGaussianBlur stdDeviation="2" /></filter>
        </defs>
        <rect width={1920} height={1080} fill="url(#sea)" />
        <g transform={`translate(960 540) scale(${z}) translate(${-cx} ${-cy})`}>
          {/* graticule */}
          <g stroke="rgba(160,190,220,0.07)" strokeWidth={1}>
            {Array.from({length: 24}, (_, i) => <line key={`v${i}`} x1={i * 160 - 400} y1={-400} x2={i * 160 - 400} y2={1500} />)}
            {Array.from({length: 16}, (_, i) => <line key={`h${i}`} x1={-400} y1={i * 120 - 300} x2={2400} y2={i * 120 - 300} />)}
          </g>
          {p.land.map((d, i) => <path key={`l${i}`} d={d} fill="url(#landg)" stroke="#d9c08a" strokeWidth={1.4 / z} strokeOpacity={0.55} />)}
          {p.land.map((d, i) => <path key={`t${i}`} d={d} fill="#3b2c1a" filter="url(#paper)" opacity={0.55} />)}
          {p.lakes.map((d, i) => <path key={`k${i}`} d={d} fill="#14304a" stroke="#9fb7cc" strokeWidth={1 / z} strokeOpacity={0.6} />)}
          {/* regions grow from their centroid */}
          {p.regions.map((r, i) => {
            const a = appear(r.from, 1.3) * (1 - appear(r.to, 0.8) * 0.0);
            const mx = r.pts.reduce((s, q) => s + q[0], 0) / r.pts.length, my = r.pts.reduce((s, q) => s + q[1], 0) / r.pts.length;
            const pts = r.pts.map((q) => `${mx + (q[0] - mx) * a},${my + (q[1] - my) * a}`).join(' ');
            const fade = 1 - interpolate(sec, [r.to, r.to + 0.8], [0, 1], clampE);
            return (
              <g key={i} opacity={fade}>
                <polygon points={pts} fill={r.color} fillOpacity={(r.opacity ?? 0.34) * a} stroke={r.color} strokeWidth={2.5 / z} strokeOpacity={0.95 * a} strokeLinejoin="round" />
                <text x={mx} y={my + (r.dy ?? 0) / z} textAnchor="middle" fontSize={22 / z * 1.6} fontWeight={700} letterSpacing={3 / z} fill="#f6ead0" opacity={a * 0.92}
                  style={{paintOrder: 'stroke'}} stroke="#0a0a0a" strokeWidth={4 / z}>{r.label}</text>
              </g>
            );
          })}
          {/* routes: progressive line + moving rider markers */}
          {p.routes.map((r, i) => {
            const k = interpolate(sec, [r.from, r.to], [0, 1], {...clampE, easing: Easing.inOut(Easing.quad)});
            if (k <= 0) return null;
            const tip = pointAt(r.pts, polyLen(r.pts) * k);
            const lp = pointAt(r.pts, polyLen(r.pts) * (r.dashed ? 0.55 : 0.5));
            const lab = {x: lp.x + 14 / z, y: lp.y - 22 / z};
            const riders = r.dashed ? [] : [0, 1, 2, 3, 4].map((j) => {
              const d = Math.max(0, polyLen(r.pts) * k - j * 26 / z);
              return pointAt(r.pts, d);
            });
            return (
              <g key={i}>
                <path d={partial(r.pts, k)} fill="none" stroke={r.color} strokeWidth={(r.width ?? 7) / z} strokeLinecap="round" strokeLinejoin="round"
                  strokeDasharray={r.dashed ? `${14 / z} ${12 / z}` : undefined} opacity={r.dashed ? 0.85 : 0.95} filter="url(#glow)" />
                {!r.dashed ? riders.map((q, j) => <circle key={j} cx={q.x} cy={q.y + Math.sin(frame / 3 + j) * 1.5} r={(5.5 - j * 0.6) / z} fill="#fff4d6" opacity={1 - j * 0.16} />) : null}
                {!r.dashed && k < 1 ? (
                  <polygon points={`0,${-13 / z} ${24 / z},0 0,${13 / z}`} fill={r.color} transform={`translate(${tip.x} ${tip.y}) rotate(${(tip.a * 180) / Math.PI})`} filter="url(#glow)" />
                ) : null}
                {r.label ? <text x={lab.x} y={lab.y} fontSize={19 / z * 1.6} fontWeight={700} fill="#fff4d6" opacity={appear(r.from, 0.6)} stroke="#0a0a0a" strokeWidth={4 / z} style={{paintOrder: 'stroke'}}>{r.label}</text> : null}
              </g>
            );
          })}
          {/* cities */}
          {p.cities.map((c, i) => {
            const a = appear(c.at, 0.6);
            const pulse = 1 + 0.4 * Math.sin(frame / 5 + i) * a;
            return (
              <g key={i} opacity={a}>
                <circle cx={c.x} cy={c.y} r={22 / z * pulse} fill="none" stroke={GOLD} strokeWidth={2 / z} opacity={0.7} />
                <circle cx={c.x} cy={c.y} r={7 / z} fill={GOLD} stroke="#0a0a0a" strokeWidth={2 / z} />
                <text x={c.x + (c.dx ?? 16) / z} y={c.y + (c.dy ?? -14) / z} fontSize={26 / z} fontWeight={700} fill="#fff4d6" stroke="#0a0a0a" strokeWidth={5 / z} style={{paintOrder: 'stroke'}}>{c.label}</text>
              </g>
            );
          })}
        </g>
        {/* HUD: date, title, note (screen space) */}
        <rect width={1920} height={1080} fill="none" stroke="rgba(230,184,92,0.35)" strokeWidth={2} x={36} y={36} />
        {p.dates.map((d, i) => {
          const a = interpolate(sec, [d.from, d.from + 0.35, d.to - 0.3, d.to], [0, 1, 1, 0], clampE);
          const slide = interpolate(sec, [d.from, d.from + 0.5], [26, 0], {...clampE, easing: Easing.out(Easing.cubic)});
          return <text key={i} x={84} y={222 + slide} fontSize={104} fontWeight={800} fill={GOLD} opacity={a} stroke="#0a0a0a" strokeWidth={6} style={{paintOrder: 'stroke'}}>{d.text}</text>;
        })}
        <text x={86} y={96} fontSize={28} fontWeight={700} letterSpacing={6} fill="#d8e4f0" opacity={0.9}>{p.title}</text>
        <text x={86} y={1030} fontSize={20} fill="#b9c8d8" opacity={0.75}>{p.note}</text>
        {/* film dust */}
        {Array.from({length: 18}, (_, i) => <circle key={i} cx={random(`${p.seed}-fx${i}`) * 1920 + Math.sin(frame / 40 + i) * 20} cy={(random(`${p.seed}-fy${i}`) * 1080 + frame * (0.3 + (i % 4) * 0.2)) % 1080}
          r={1 + (i % 3)} fill="#fff4d6" opacity={0.18} />)}
      </svg>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,0.6) 100%)'}} />
    </AbsoluteFill>
  );
};
