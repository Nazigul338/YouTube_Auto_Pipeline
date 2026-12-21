import React from 'react';
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import type {CalculateMetadataFunction} from 'remotion';

// Animated story scene: an original illustrated background (SVG, drawn here, no stock) + the channel hero as a
// sprite with a gentle bob/breath. Backgrounds and props come from the scene description; nothing is copied.
export type HeroSprite = 'chop' | 'fire' | 'run' | 'map' | 'stand' | 'back';
export type HeroBg = 'winter' | 'cellar' | 'cabin' | 'sea';
export type HeroShot = 'wide' | 'medium' | 'close' | 'insert' | 'silhouette';
export type HeroMove = 'push' | 'pull' | 'panl' | 'panr';
export type HeroCut = {
  readonly at: number;      // seconds from clip start
  readonly dur: number;
  readonly shot: HeroShot;
  readonly move: HeroMove;
  readonly sprite: HeroSprite;
  readonly side: 'left' | 'right' | 'center';
};
export type HeroProps = {
  readonly seconds: number;
  readonly bg: HeroBg;
  readonly sprite: HeroSprite;
  readonly side: 'left' | 'right' | 'center';
  readonly caption: string;
  readonly props: string[];    // small icons: jar, ice, barrel, lantern, cabbage
  readonly seed: string;
  readonly cuts?: HeroCut[];   // shot grammar: several 3–5 s shots inside one clip (absent → one legacy shot)
};
export const calculateHeroMetadata: CalculateMetadataFunction<HeroProps> = ({props}) => ({
  durationInFrames: Math.max(60, Math.round(props.seconds * 30)),
});

const FONT = 'DejaVu Sans, Arial, sans-serif';
const W = 1920, H = 1080;

const SKY: Record<HeroBg, [string, string, string]> = {
  winter: ['#9db6c9', '#dfe9f0', '#f4f7fa'], cellar: ['#2b2420', '#3b312a', '#1d1916'],
  cabin: ['#4a3626', '#5d4531', '#2f2218'], sea: ['#7aa3b8', '#bcd5df', '#e9f2f5'],
};

const Background: React.FC<{bg: HeroBg; t: number}> = ({bg, t}) => {
  const [a, b, c] = SKY[bg];
  const drift = Math.sin(t / 90) * 12;
  return (
    <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute', left: 0, top: 0}}>
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={a} /><stop offset="1" stopColor={b} /></linearGradient>
      </defs>
      <rect width={W} height={H} fill="url(#sky)" />
      {bg === 'winter' && <g>
        <circle cx={1500} cy={210} r={70} fill="#f7efd8" opacity={0.9} />
        <path d={`M0 640 Q 400 ${520 + drift} 800 620 T 1600 590 T 1920 640 V1080 H0 Z`} fill="#c9d8e3" />
        <path d={`M0 720 Q 500 ${640 - drift} 1000 720 T 1920 700 V1080 H0 Z`} fill={c} />
        {[0, 1, 2, 3, 4].map(i => <g key={i} transform={`translate(${160 + i * 380 + (i % 2) * 70} ${640 + (i % 3) * 20})`}>
          <rect x={-8} y={0} width={16} height={70} fill="#4a3626" /><path d="M0 -150 L55 0 H-55 Z" fill="#2f5b46" /><path d="M0 -90 L70 30 H-70 Z" fill="#37694f" />
          <path d="M0 -150 L22 -105 H-22 Z" fill="#eef3f6" /></g>)}
      </g>}
      {bg === 'cellar' && <g>
        {Array.from({length: 9}).map((_, r) => Array.from({length: 14}).map((__, k) =>
          <rect key={`${r}-${k}`} x={k * 150 - (r % 2) * 75} y={r * 80} width={146} height={76} rx={6} fill={(r + k) % 3 ? '#4a3d33' : '#41362d'} opacity={0.55} />))}
        <rect x={150} y={330} width={620} height={14} fill="#6f5236" /><rect x={150} y={520} width={620} height={14} fill="#6f5236" />
        <rect x={1130} y={330} width={620} height={14} fill="#6f5236" /><rect x={1130} y={520} width={620} height={14} fill="#6f5236" />
        <rect x={0} y={800} width={W} height={280} fill="#3a2f27" /><rect x={0} y={800} width={W} height={10} fill="#241c16" />
        <rect x={0} y={0} width={W} height={H} fill="#000" opacity={0.18} />
      </g>}
      {bg === 'cabin' && <g>
        {Array.from({length: 12}).map((_, i) => <rect key={i} x={0} y={i * 90} width={W} height={86} fill={i % 2 ? '#523a28' : '#5a4130'} />)}
        <rect x={1300} y={170} width={360} height={300} rx={10} fill="#a9c4d3" stroke="#2f2218" strokeWidth={14} />
        <path d="M1480 170 V470 M1300 320 H1660" stroke="#2f2218" strokeWidth={10} />
        <rect x={0} y={800} width={W} height={280} fill="#2f2218" />
      </g>}
      {bg === 'sea' && <g>
        <path d={`M0 620 Q 300 ${590 + drift} 600 620 T 1200 610 T 1920 620 V1080 H0 Z`} fill="#4f7f97" />
        <path d={`M0 720 Q 300 ${700 - drift} 700 725 T 1400 715 T 1920 730 V1080 H0 Z`} fill="#3d6a82" />
      </g>}
    </svg>
  );
};

const ICONS: Record<string, React.ReactNode> = {
  jar: <g><rect x={-30} y={-80} width={60} height={80} rx={10} fill="#d9a441" stroke="#2b2118" strokeWidth={5} /><rect x={-34} y={-96} width={68} height={20} rx={5} fill="#8a6a46" stroke="#2b2118" strokeWidth={5} /></g>,
  ice: <g><path d="M-50 0 L-40 -70 L40 -70 L50 0 Z" fill="#cfeaf6" stroke="#2b2118" strokeWidth={5} /><path d="M-25 -55 L-15 -20" stroke="#fff" strokeWidth={6} /></g>,
  barrel: <g><rect x={-45} y={-100} width={90} height={100} rx={22} fill="#8a6a46" stroke="#2b2118" strokeWidth={5} /><path d="M-45 -66 H45 M-45 -34 H45" stroke="#2b2118" strokeWidth={5} /></g>,
  lantern: <g><rect x={-24} y={-90} width={48} height={70} rx={8} fill="#f3c34a" stroke="#2b2118" strokeWidth={5} /><path d="M-18 -90 V-110 H18 V-90" stroke="#2b2118" strokeWidth={5} fill="none" /></g>,
  cabbage: <g><circle cx={0} cy={-45} r={42} fill="#8dbd6b" stroke="#2b2118" strokeWidth={5} /><path d="M-20 -60 Q0 -20 20 -60" stroke="#2b2118" strokeWidth={4} fill="none" /></g>,
};

export const HeroScene: React.FC<HeroProps> = ({bg, sprite, side, caption, props, cuts}) => {
  const f = useCurrentFrame();
  const {durationInFrames, fps} = useVideoConfig();
  const fade = interpolate(f, [0, 10, durationInFrames - 10, durationInFrames], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const list: HeroCut[] = cuts && cuts.length ? cuts : [{at: 0, dur: durationInFrames / fps, shot: 'medium', move: 'push', sprite, side}];
  const sec = f / fps;
  let ci = 0;
  list.forEach((c, k) => { if (sec >= c.at - 1e-6) ci = k; });
  const cut = list[ci];
  const lf = f - Math.round(cut.at * fps);                       // frame inside the current shot
  const p = Math.min(1, Math.max(0, lf / Math.max(1, cut.dur * fps)));
  const cutIn = interpolate(lf, [0, 5], [0, 1], {extrapolateRight: 'clamp'});   // quick dip so a hard cut is not a flash
  const enter = interpolate(lf, [0, 20], [50, 0], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const bob = Math.sin(f / 14) * 6;
  const breath = 1 + Math.sin(f / 18) * 0.012;
  const cx = cut.side === 'left' ? 640 : cut.side === 'right' ? 1280 : 960;
  const walk = (cut.side === 'left' ? 1 : -1) * (p - 0.5) * 110;   // the hero keeps moving inside the shot
  // sprite files are 2x upscaled crops; target on-screen heights keep the feet above the subtitle band
  const H_PX: Record<HeroSprite, number> = {chop: 584, fire: 544, run: 616, map: 612, stand: 780, back: 776};
  const TARGET: Record<HeroSprite, number> = {chop: 560, fire: 520, run: 560, map: 560, stand: 620, back: 620};
  const kShot = cut.shot === 'wide' ? 0.62 : cut.shot === 'silhouette' ? 0.42 : 1;
  const sc = (TARGET[cut.sprite] / H_PX[cut.sprite]) * kShot;
  const feet = cut.shot === 'silhouette' ? 400 : cut.shot === 'wide' ? 330 : 280;
  // camera: base zoom per shot type, then the move
  const z0 = cut.shot === 'close' ? 1.55 : cut.shot === 'insert' ? 2.7 : 1.0;
  const zk = cut.move === 'push' ? interpolate(p, [0, 1], [1, 1.1]) : cut.move === 'pull' ? interpolate(p, [0, 1], [1.1, 1]) : 1.06;
  const tx = cut.move === 'panl' ? interpolate(p, [0, 1], [30, -60]) : cut.move === 'panr' ? interpolate(p, [0, 1], [-30, 60]) : 0;
  const propX = (i: number) => (cut.side === 'left' ? 1180 + i * 150 : 260 + i * 150);
  const propY = bg === 'cellar' ? 520 : 800;
  const ox = cut.shot === 'insert' ? propX(0) : cx;
  const oy = cut.shot === 'close' ? 430 : cut.shot === 'insert' ? propY - 50 : 700;
  const showHero = cut.shot !== 'insert';
  const wob = cut.shot === 'insert' ? Math.sin(f / 10) * 4 : 0;
  return (
    <AbsoluteFill style={{background: '#111', opacity: fade}}>
      <AbsoluteFill style={{opacity: cutIn, transform: `translateX(${tx}px) scale(${z0 * zk})`, transformOrigin: `${ox}px ${oy}px`}}>
        <Background bg={bg} t={f} />
        <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
          {props.slice(0, 4).map((pp, i) => (
            <g key={i} transform={`translate(${propX(i)} ${propY + (i === 0 ? wob : 0)})`}>{ICONS[pp] ?? ICONS.jar}</g>))}
          {showHero && <ellipse cx={cx + walk} cy={1080 - feet + 20} rx={210 * kShot} ry={26 * kShot} fill="#000" opacity={0.25} />}
        </svg>
        {showHero && <Img src={staticFile(`hero/${cut.sprite}.png`)}
             style={{position: 'absolute', left: cx + walk, bottom: feet - bob + enter, transform: `translateX(-50%) scale(${sc * breath})`, transformOrigin: '50% 100%',
                     filter: cut.shot === 'silhouette' ? 'brightness(0.12) contrast(1.1)' : 'drop-shadow(0 8px 10px rgba(0,0,0,.35))',
                     opacity: cut.shot === 'silhouette' ? 0.9 : 1}} />}
      </AbsoluteFill>
      <div style={{position: 'absolute', left: 0, right: 0, top: 60, textAlign: 'center', fontFamily: FONT, fontSize: 56, fontWeight: 700,
                   color: '#fff', textShadow: '0 3px 10px rgba(0,0,0,.7)', padding: '0 160px'}}>{caption}</div>
    </AbsoluteFill>
  );
};
