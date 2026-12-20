import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import type {CalculateMetadataFunction} from 'remotion';
import {GuideLayer} from './Guide';
import type {Pose} from './Guide';

// Original, data-driven explainer diagrams (no stock, no characters). Every video passes its own palette, labels
// and numbers, so the same template never produces the same picture twice.
export type DiagramPalette = {
  readonly paper: string; readonly ink: string; readonly accent: string; readonly accent2: string;
  readonly soil: string; readonly soil2: string; readonly water: string;
};
export type TimelineEvent = {readonly year: string; readonly label: string};
export type DiagramProps = {
  readonly template: 'cellar' | 'osmosis' | 'timeline';
  readonly seconds: number;
  readonly seed: string;
  readonly palette: DiagramPalette;
  readonly title: string;
  readonly labels: string[];        // template-specific short labels (cellar: 3, osmosis: 2)
  readonly numbers: string[];       // template-specific short values (cellar: ["3–5 ft","7–21 °C"], osmosis: [])
  readonly events: TimelineEvent[]; // timeline only
  readonly guide?: {readonly pose: Pose; readonly side: 'left' | 'right'} | null; // optional Keeper character
};

export const calculateDiagramMetadata: CalculateMetadataFunction<DiagramProps> = ({props}) => ({
  durationInFrames: Math.max(60, Math.round(props.seconds * 30)),
});

const FONT = 'DejaVu Sans, Arial, sans-serif';
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const rnd = (s: string, i: number) => {
  let h = 2166136261;
  for (const c of `${s}-${i}`) { h = Math.imul(h ^ c.charCodeAt(0), 16777619); }
  return ((h >>> 0) % 10000) / 10000;
};
const grow = (f: number, start: number, len: number) => interpolate(f, [start, start + len], [0, 1],
  {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});

const Paper: React.FC<{p: DiagramPalette; seed: string; children: React.ReactNode}> = ({p, seed, children}) => (
  <AbsoluteFill style={{background: p.paper, fontFamily: FONT}}>
    <svg width="0" height="0" style={{position: 'absolute'}}>
      <filter id="wob"><feTurbulence type="fractalNoise" baseFrequency="0.012" numOctaves="2" seed={Math.floor(rnd(seed, 1) * 99)} />
        <feDisplacementMap in="SourceGraphic" scale="5" /></filter>
      <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7" />
        <feColorMatrix type="saturate" values="0" /></filter>
    </svg>
    <div style={{position: 'absolute', inset: 0, filter: 'url(#wob)'}}>{children}</div>
    <div style={{position: 'absolute', inset: 0, opacity: 0.12, mixBlendMode: 'multiply'}}>
      <svg width="100%" height="100%"><rect width="100%" height="100%" filter="url(#grain)" /></svg>
    </div>
    <AbsoluteFill style={{boxShadow: 'inset 0 0 260px rgba(0,0,0,0.35)'}} />
  </AbsoluteFill>
);

const Label: React.FC<{x: number; y: number; text: string; p: DiagramPalette; t: number; size?: number; align?: 'start' | 'middle' | 'end'}> =
  ({x, y, text, p, t, size = 46, align = 'start'}) => (
    <text x={x} y={y - (1 - t) * 14} fill={p.ink} opacity={t} fontSize={size} fontWeight={700} textAnchor={align}
          style={{letterSpacing: 0.5}}>{text}</text>
  );

const Title: React.FC<{text: string; p: DiagramPalette; t: number}> = ({text, p, t}) => (
  <text x={960} y={118} textAnchor="middle" fill={p.ink} opacity={t} fontSize={64} fontWeight={800}>{text}</text>
);

// 1) Cross-section: ground, frost line, a cellar below it, stable temperature.
const Cellar: React.FC<DiagramProps> = (props) => {
  const f = useCurrentFrame();
  const {palette: p} = props;
  const [l1 = 'Frost line', l2 = 'Root cellar', l3 = 'Stable cool'] = props.labels;
  const [n1 = '3–5 ft', n2 = '7–21 °C'] = props.numbers;
  const ground = grow(f, 0, 25), frost = grow(f, 22, 25), dig = grow(f, 45, 40), veg = grow(f, 85, 40), temp = grow(f, 115, 30);
  const top = 330;
  return (
    <Paper p={p} seed={props.seed}>
      <svg width="1920" height="1080" viewBox="0 0 1920 1080">
        <Title text={props.title} p={p} t={grow(f, 0, 20)} />
        <rect x={0} y={top} width={1920 * ground} height={750} fill={p.soil} />
        <rect x={0} y={top + 260} width={1920 * ground} height={490} fill={p.soil2} opacity={0.9} />
        {Array.from({length: 40}).map((_, i) => (
          <circle key={i} cx={rnd(props.seed, i) * 1920} cy={top + 30 + rnd(props.seed, i + 50) * 700}
                  r={4 + rnd(props.seed, i + 99) * 9} fill={p.ink} opacity={0.12 * ground} />))}
        <rect x={0} y={top - 10} width={1920} height={14} fill={p.accent2} opacity={ground} />
        {/* frost line */}
        <line x1={120} x2={120 + 1680 * frost} y1={top + 250} y2={top + 250} stroke={p.water} strokeWidth={7}
              strokeDasharray="26 16" />
        <Label x={140} y={top + 232} text={`${l1} — ${n1}`} p={p} t={frost} />
        <g opacity={frost}>
          <line x1={90} x2={90} y1={top} y2={top + 250} stroke={p.ink} strokeWidth={5} />
          <polygon points={`90,${top + 250} 76,${top + 220} 104,${top + 220}`} fill={p.ink} />
        </g>
        {/* cellar */}
        <g transform={`translate(0 ${(1 - dig) * 60})`} opacity={dig}>
          <rect x={620} y={top + 300} width={680} height={290} rx={18} fill={p.paper} stroke={p.ink} strokeWidth={8} />
          <rect x={660} y={top + 250} width={90} height={60} fill={p.paper} stroke={p.ink} strokeWidth={8} />
          <line x1={668} x2={742} y1={top + 262} y2={top + 262} stroke={p.accent2} strokeWidth={8} />
        </g>
        {/* vegetables */}
        {[0, 1, 2, 3, 4, 5].map((i) => {
          const s = grow(f, 85 + i * 6, 22);
          const cx = 700 + i * 105, base = top + 575;
          return i % 2 === 0
            ? <ellipse key={i} cx={cx} cy={base - 34 * s} rx={42 * s} ry={34 * s} fill={p.accent2} stroke={p.ink} strokeWidth={5} />
            : <polygon key={i} points={`${cx - 26 * s},${base - 70 * s} ${cx + 26 * s},${base - 70 * s} ${cx},${base}`}
                       fill={p.accent} stroke={p.ink} strokeWidth={5} />;
        })}
        <Label x={960} y={top + 365} text={l2} p={p} t={veg} align="middle" />
        {/* thermometer */}
        <g opacity={temp} transform={`translate(1330 ${top + 300})`}>
          <rect x={0} y={0} width={46} height={220} rx={23} fill={p.paper} stroke={p.ink} strokeWidth={7} />
          <rect x={10} y={220 - 150 * temp} width={26} height={150 * temp} rx={13} fill={p.accent} />
          <circle cx={23} cy={246} r={36} fill={p.accent} stroke={p.ink} strokeWidth={7} />
        </g>
        <Label x={1410} y={top + 395} text={n2} p={p} t={temp} size={64} />
        <Label x={1410} y={top + 450} text={l3} p={p} t={temp} size={40} />
      </svg>
    </Paper>
  );
};

// 2) Osmosis: salt outside pulls water out of the bacterium.
const Osmosis: React.FC<DiagramProps> = (props) => {
  const f = useCurrentFrame();
  const {palette: p} = props;
  const [l1 = 'Salt', l2 = 'Bacteria cannot drink'] = props.labels;
  const intro = grow(f, 0, 25), salt = grow(f, 20, 30), drain = grow(f, 55, 120);
  const r = 190 - 70 * drain;                      // the cell shrinks as water leaves
  return (
    <Paper p={p} seed={props.seed}>
      <svg width="1920" height="1080" viewBox="0 0 1920 1080">
        <Title text={props.title} p={p} t={intro} />
        {Array.from({length: 46}).map((_, i) => {
          const a = rnd(props.seed, i) * Math.PI * 2, d = 330 + rnd(props.seed, i + 40) * 320;
          const x = 960 + Math.cos(a) * d * 1.25, y = 590 + Math.sin(a) * d * 0.62;
          return <rect key={i} x={x} y={y} width={18} height={18} fill={p.ink} opacity={0.9 * salt}
                       transform={`rotate(${rnd(props.seed, i + 7) * 90} ${x + 9} ${y + 9})`} />;
        })}
        <circle cx={960} cy={590} r={r + 14} fill={p.accent2} opacity={0.35 * intro} />
        <circle cx={960} cy={590} r={r} fill={p.accent} stroke={p.ink} strokeWidth={9} opacity={intro} />
        <ellipse cx={960} cy={590} rx={r * 0.38} ry={r * 0.3} fill={p.accent2} opacity={0.8 * intro} />
        {Array.from({length: 16}).map((_, i) => {
          const a = (i / 16) * Math.PI * 2, t = ((f - 55 - i * 5) % 70 + 70) % 70 / 70;
          const on = drain > 0 && f > 55 + i * 5 && t < 1;
          const d = r * 0.4 + t * (r * 1.7);
          return on ? <ellipse key={i} cx={960 + Math.cos(a) * d * 1.1} cy={590 + Math.sin(a) * d * 0.85}
                               rx={9} ry={14} fill={p.water} opacity={1 - t * 0.6} /> : null;
        })}
        <Label x={300} y={880} text={l1} p={p} t={salt} />
        <Label x={960} y={960} text={l2} p={p} t={grow(f, 120, 25)} align="middle" size={58} />
      </svg>
    </Paper>
  );
};

// 3) Timeline of real, sourced dates.
const Timeline: React.FC<DiagramProps> = (props) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {palette: p, events} = props;
  const n = Math.max(1, events.length);
  const line = grow(f, 8, 40);
  return (
    <Paper p={p} seed={props.seed}>
      <svg width="1920" height="1080" viewBox="0 0 1920 1080">
        <Title text={props.title} p={p} t={grow(f, 0, 20)} />
        <line x1={160} x2={160 + 1600 * line} y1={560} y2={560} stroke={p.ink} strokeWidth={10} strokeLinecap="round" />
        {events.map((e, i) => {
          const x = n === 1 ? 960 : 220 + (1480 * i) / (n - 1);
          const t = spring({frame: f - (30 + i * 28), fps, config: {damping: 14, stiffness: 120}});
          const up = i % 2 === 0;
          return (
            <g key={i} opacity={Math.min(1, Math.max(0, t))}>
              <circle cx={x} cy={560} r={26 * t} fill={p.accent} stroke={p.ink} strokeWidth={8} />
              <line x1={x} x2={x} y1={560} y2={up ? 430 : 690} stroke={p.ink} strokeWidth={5} />
              <text x={x} y={up ? 380 : 760} textAnchor="middle" fill={p.accent} fontSize={86} fontWeight={800}
                    stroke={p.ink} strokeWidth={2.5} paintOrder="stroke">{e.year}</text>
              <text x={x} y={up ? 285 : 830} textAnchor="middle" fill={p.ink} fontSize={40} fontWeight={700}>{e.label}</text>
            </g>
          );
        })}
      </svg>
    </Paper>
  );
};

export const Diagram: React.FC<DiagramProps> = (props) => {
  const body = props.template === 'osmosis' ? <Osmosis {...props} /> :
    props.template === 'timeline' ? <Timeline {...props} /> : <Cellar {...props} />;
  const f = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const fade = interpolate(f, [0, 8, durationInFrames - 10, durationInFrames], [0, 1, 1, 0],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{opacity: fade, background: '#000'}}>
      {body}
      {props.guide ? (props.template === 'cellar'
        ? <GuideLayer pose={props.guide.pose} side="left" palette={props.palette} feetY={326} scale={0.7} />
        : <GuideLayer pose={props.guide.pose} side={props.guide.side} palette={props.palette} feetY={860} scale={0.8} />) : null}
    </AbsoluteFill>
  );
};
