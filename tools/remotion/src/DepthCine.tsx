import React, {useMemo} from 'react';
import {Audio} from '@remotion/media';
import {linearTiming, TransitionSeries} from '@remotion/transitions';
import {AbsoluteFill, Easing, Img, interpolate, random, staticFile, useCurrentFrame, useVideoConfig, type CalculateMetadataFunction} from 'remotion';
import {Grade, pres, Titles, useFont} from './CineSequence';

// Multi-layer 2.5D cinematography from ONE still per shot: background / mid / near plates (depth-split in
// Python, holes inpainted) move by different amounts → real parallax; each shot has its own camera path
// (bezier, eased, optional handheld micro-motion) and its own atmosphere (rain, fog, dust, light beam, flicker,
// bokeh) drawn BETWEEN the depth layers. The people in the stills do NOT move — only the camera and the air.
export type Path3 = 'push-depth' | 'pull-reveal' | 'truck-parallax' | 'crane-up' | 'crane-down' | 'arc-left' | 'arc-right' | 'drift-handheld';
export type Atmo = 'rain' | 'fog' | 'dust' | 'beam' | 'flicker' | 'bokeh' | 'haze';
export type DShot = {
  readonly bg: string; readonly mid: string; readonly near: string;
  readonly path: Path3; readonly atmo: Atmo[]; readonly focus: [number, number];
  readonly seconds: number; readonly seed: string;
};
export type DepthProps = {
  readonly seed: string; readonly shots: DShot[]; readonly transitions: string[]; readonly transitionSeconds: number;
  readonly title: string; readonly subtitle: string; readonly endCard: string; readonly accent: string; readonly audio: string | null;
};

export const depthSeconds = (p: Pick<DepthProps, 'shots' | 'transitionSeconds'>) =>
  p.shots.reduce((a, s) => a + s.seconds, 0) - Math.max(0, p.shots.length - 1) * p.transitionSeconds;
export const calculateDepthMetadata: CalculateMetadataFunction<DepthProps> = ({props}) => ({
  durationInFrames: Math.max(1, Math.round(depthSeconds(props) * 30)),
});

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
// cubic bezier point (camera travels on a curve, not a straight line)
const bez = (t: number, a: number, b: number, c: number, d: number) =>
  (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d;

type Cam = {x: number; y: number; z: number; r: number};   // px, px, zoom, roll(deg)
const camera = (path: Path3, t: number, seed: string, frame: number): Cam => {
  const hx = (k: number) => Math.sin(frame / (11 + k) + random(`${seed}-h${k}`) * 6.28);
  const hand = {x: 2.2 * hx(1) + 1.1 * hx(3), y: 1.6 * hx(2) + 0.8 * hx(5), r: 0.12 * hx(4)};   // micro handheld
  switch (path) {
    case 'push-depth': return {x: bez(t, 0, 8, 14, 18), y: bez(t, 0, -4, -8, -10), z: bez(t, 1.0, 1.05, 1.12, 1.18), r: 0};
    case 'pull-reveal': return {x: bez(t, -12, -8, -2, 0), y: bez(t, 6, 4, 2, 0), z: bez(t, 1.2, 1.12, 1.05, 1.0), r: 0};
    case 'truck-parallax': return {x: bez(t, 60, 25, -25, -60), y: 0, z: 1.06, r: 0};
    case 'crane-up': return {x: 0, y: bez(t, 45, 20, -10, -40), z: bez(t, 1.08, 1.06, 1.05, 1.04), r: 0};
    case 'crane-down': return {x: 0, y: bez(t, -40, -15, 15, 35), z: bez(t, 1.04, 1.06, 1.08, 1.1), r: 0};
    case 'arc-left': return {x: bez(t, 50, 20, -20, -45), y: bez(t, 0, -10, -10, 0), z: bez(t, 1.05, 1.1, 1.1, 1.08), r: bez(t, 0.8, 0.3, -0.3, -0.8)};
    case 'arc-right': return {x: bez(t, -45, -20, 20, 50), y: bez(t, 0, -8, -8, 0), z: bez(t, 1.08, 1.12, 1.12, 1.1), r: bez(t, -0.8, -0.3, 0.3, 0.8)};
    case 'drift-handheld': return {x: bez(t, -10, 0, 6, 12) + hand.x * 2, y: hand.y * 2, z: bez(t, 1.06, 1.08, 1.09, 1.1), r: hand.r * 2};
  }
};
// how strongly each depth plate follows the camera (near moves most) → parallax
const DEPTH = {bg: 0.45, mid: 0.75, near: 1.0} as const;   // whole-object plates; smaller gap = less inpainted area revealed
const OVERSCAN = 1.1;   // plates are larger than the frame so edges never show

const Plate: React.FC<{readonly src: string; readonly cam: Cam; readonly k: number; readonly focus: [number, number]; readonly blur?: number}> = ({src, cam, k, focus, blur}) => (
  <AbsoluteFill style={{
    transformOrigin: `${focus[0] * 100}% ${focus[1] * 100}%`,
    scale: String(OVERSCAN * (1 + (cam.z - 1) * k)),
    translate: `${cam.x * k}px ${cam.y * k}px`,
    rotate: `${cam.r * k}deg`,
  }}>
    <Img src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: blur ? `blur(${blur}px)` : undefined}} />
  </AbsoluteFill>
);

// ── atmosphere (procedural, seeded; drawn between depth layers) ────────────
const Rain: React.FC<{readonly seed: string; readonly n: number; readonly far: boolean}> = ({seed, n, far}) => {
  const frame = useCurrentFrame();
  const drops = useMemo(() => Array.from({length: n}, (_, i) => ({
    x: random(`${seed}-rx${i}`) * 2100 - 90, y0: random(`${seed}-ry${i}`) * 1300,
    v: (far ? 22 : 38) + random(`${seed}-rv${i}`) * (far ? 10 : 18), l: far ? 18 + random(`${seed}-rl${i}`) * 14 : 40 + random(`${seed}-rl${i}`) * 40,
  })), [seed, n, far]);
  return (
    <AbsoluteFill style={{opacity: far ? 0.28 : 0.42, filter: far ? 'blur(0.6px)' : 'blur(1.2px)'}}>
      <svg width={1920} height={1080}>
        {drops.map((d, i) => {
          const y = ((d.y0 + d.v * frame) % 1300) - 120;
          return <line key={i} x1={d.x} y1={y} x2={d.x - d.l * 0.18} y2={y + d.l} stroke="#dfe8f0" strokeWidth={far ? 1 : 1.8} strokeLinecap="round" />;
        })}
      </svg>
    </AbsoluteFill>
  );
};
const Fog: React.FC<{readonly seed: string; readonly strength: number; readonly low?: boolean}> = ({seed, strength, low}) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{mixBlendMode: 'screen', opacity: strength}}>
      {[0, 1, 2].map((i) => {
        const x = interpolate(frame, [0, 600], [0, (i % 2 ? -1 : 1) * (60 + 30 * i)]) + random(`${seed}-f${i}`) * 400 - 200;
        const y = low ? 560 + i * 120 : 250 + i * 220;
        return <div key={i} style={{position: 'absolute', left: x - 300, top: y - 260, width: 2500, height: 520 + 80 * i,
          background: 'radial-gradient(ellipse at center, rgba(200,210,220,0.55) 0%, rgba(200,210,220,0.18) 45%, transparent 70%)',
          filter: 'blur(40px)'}} />;
      })}
    </AbsoluteFill>
  );
};
const Dust: React.FC<{readonly seed: string; readonly n: number; readonly warm?: boolean}> = ({seed, n, warm}) => {
  const frame = useCurrentFrame();
  const ps = useMemo(() => Array.from({length: n}, (_, i) => ({
    x: random(`${seed}-dx${i}`) * 1920, y: random(`${seed}-dy${i}`) * 1080, r: 1 + random(`${seed}-dr${i}`) * 2.6,
    vx: (random(`${seed}-dvx${i}`) - 0.5) * 0.5, vy: -0.15 - random(`${seed}-dvy${i}`) * 0.35, ph: random(`${seed}-dp${i}`) * 6.28,
  })), [seed, n]);
  return (
    <AbsoluteFill style={{mixBlendMode: 'screen'}}>
      <svg width={1920} height={1080}>
        {ps.map((p, i) => (
          <circle key={i} cx={(p.x + p.vx * frame + 1920) % 1920} cy={(p.y + p.vy * frame + 1080) % 1080} r={p.r}
            fill={warm ? '#ffd9a0' : '#e8eef5'} opacity={0.25 + 0.35 * (0.5 + 0.5 * Math.sin(frame / 9 + p.ph))} />
        ))}
      </svg>
    </AbsoluteFill>
  );
};
const Beam: React.FC<{readonly seed: string; readonly x: number}> = ({seed, x}) => {
  const frame = useCurrentFrame();
  const sway = 6 * Math.sin(frame / 45 + random(`${seed}-b`) * 6);
  return (
    <AbsoluteFill style={{mixBlendMode: 'screen', opacity: 0.32}}>   {/* documentary: subtle, not a stage effect */}
      <div style={{position: 'absolute', left: x * 1920 - 380, top: -120, width: 760, height: 1400,
        background: 'linear-gradient(180deg, rgba(255,236,200,0.65), rgba(255,220,170,0.12) 70%, transparent)',
        clipPath: 'polygon(42% 0, 58% 0, 100% 100%, 0 100%)', filter: 'blur(26px)', rotate: `${sway}deg`, transformOrigin: '50% 0'}} />
    </AbsoluteFill>
  );
};
const Flicker: React.FC<{readonly seed: string}> = ({seed}) => {
  const frame = useCurrentFrame();
  const n = 0.5 + 0.5 * Math.sin(frame / 3.1 + random(seed) * 6) * Math.sin(frame / 7.3);
  return <AbsoluteFill style={{mixBlendMode: 'soft-light', opacity: 0.08 + 0.07 * n, background: 'radial-gradient(ellipse at 30% 30%, #ffb46a, transparent 70%)'}} />;
};
const Bokeh: React.FC<{readonly seed: string}> = ({seed}) => {
  const frame = useCurrentFrame();
  const bs = useMemo(() => Array.from({length: 9}, (_, i) => ({x: random(`${seed}-kx${i}`) * 1920, y: random(`${seed}-ky${i}`) * 1080,
    r: 30 + random(`${seed}-kr${i}`) * 60})), [seed]);
  return (
    <AbsoluteFill style={{mixBlendMode: 'screen', opacity: 0.22}}>
      {bs.map((b, i) => <div key={i} style={{position: 'absolute', left: b.x - b.r + 0.3 * frame * (i % 2 ? 1 : -1), top: b.y - b.r, width: b.r * 2, height: b.r * 2,
        borderRadius: '50%', background: 'radial-gradient(circle, rgba(255,210,160,0.9), rgba(255,210,160,0.2) 60%, transparent 72%)', filter: 'blur(6px)'}} />)}
    </AbsoluteFill>
  );
};

export const Scene: React.FC<{readonly s: DShot}> = ({s}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const len = Math.round(s.seconds * fps);                      // the shot's own length (see CineSequence fix)
  const t = interpolate(frame, [0, len - 1], [0, 1], {...clamp, easing: Easing.bezier(0.37, 0, 0.63, 1)});
  const cam = camera(s.path, t, s.seed, frame);
  const has = (a: Atmo) => s.atmo.includes(a);
  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#04060a'}}>
      <Plate src={s.bg} cam={cam} k={DEPTH.bg} focus={s.focus} blur={1.2} />
      {has('fog') ? <Fog seed={s.seed} strength={0.35} /> : null}
      {has('rain') ? <Rain seed={`${s.seed}-far`} n={160} far /> : null}
      {has('beam') ? <Beam seed={s.seed} x={s.focus[0]} /> : null}
      <Plate src={s.mid} cam={cam} k={DEPTH.mid} focus={s.focus} />
      {has('haze') ? <Fog seed={`${s.seed}-h`} strength={0.22} low /> : null}
      {has('dust') ? <Dust seed={s.seed} n={70} warm={has('beam') || has('flicker')} /> : null}
      <Plate src={s.near} cam={cam} k={DEPTH.near} focus={s.focus} />
      {has('rain') ? <Rain seed={`${s.seed}-near`} n={70} far={false} /> : null}
      {has('bokeh') ? <Bokeh seed={s.seed} /> : null}
      {has('flicker') ? <Flicker seed={s.seed} /> : null}
    </AbsoluteFill>
  );
};

export const DepthCine: React.FC<DepthProps> = (p) => {
  useFont();                                  // Montserrat (cloud run #46171002309 fell back to DejaVu)
  const {fps} = useVideoConfig();
  const tr = Math.round(p.transitionSeconds * fps);
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      <AbsoluteFill style={{filter: 'contrast(1.05) saturate(0.93)'}}>
        <TransitionSeries>
          {p.shots.flatMap((s, i) => {
            const seq = (
              <TransitionSeries.Sequence key={`s${i}`} name={`Shot ${i + 1} · ${s.path} · ${s.atmo.join('+')}`} durationInFrames={Math.round(s.seconds * fps)}>
                <Scene s={s} />
              </TransitionSeries.Sequence>
            );
            return i === p.shots.length - 1 ? [seq]
              : [seq, <TransitionSeries.Transition key={`t${i}`} presentation={pres(p.transitions[i] ?? 'dissolve')} timing={linearTiming({durationInFrames: tr})} />];
          })}
        </TransitionSeries>
      </AbsoluteFill>
      <Grade seed={p.seed} />
      <Titles title={p.title} subtitle={p.subtitle} endCard={p.endCard} accent={p.accent} endLow />   {/* not over a face */}
      {p.audio ? <Audio src={staticFile(p.audio)} /> : null}
    </AbsoluteFill>
  );
};

// ONE shot for the FFmpeg pipeline (s8): no titles, grade or audio — FFmpeg grades/cuts/mixes the whole video, so the
// look stays uniform with the stock footage. Length = the shot's own seconds (incl. transition extension).
export type DepthShotProps = {readonly shot: DShot};
export const calculateDepthShotMetadata: CalculateMetadataFunction<DepthShotProps> = ({props}) => ({
  durationInFrames: Math.max(1, Math.round(props.shot.seconds * 30)),
});
export const DepthShot: React.FC<DepthShotProps> = ({shot}) => (
  <AbsoluteFill style={{backgroundColor: '#000'}}>
    <Scene s={shot} />
  </AbsoluteFill>
);
