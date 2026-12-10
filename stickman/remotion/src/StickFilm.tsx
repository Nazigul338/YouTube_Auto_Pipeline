import React from 'react';
import {AbsoluteFill, Img, Sequence, interpolate, random, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

export type SceneData = {
  img: string;      // file in public/
  frames: number;   // length of the scene (= its narration + a short tail)
  text: string;     // narration (for animated subtitles)
  panel: number;    // which of the user's pictures (1..9) - picks the particles
  move: number;     // camera move 0..5
  overlap: number;  // frames the scene fades in BEFORE its narration starts
  key?: string;     // short keyword card
  step?: number;    // "STEP n / total" badge
  stepTotal?: number;
  debtFrom?: number; // animated debt counter
  debtTo?: number;
};
export type FilmProps = {scenes: SceneData[]};

const FONT = '"DejaVu Sans", "Arial Black", Arial, sans-serif';

// ---------------------------------------------------------------- camera
const cameraStyle = (move: number, t: number, frame: number): React.CSSProperties => {
  let s = 1.1, x = 0, y = 0;
  switch (move % 6) {
    case 0: s = 1.04 + 0.12 * t; break;                                   // push in
    case 1: s = 1.16 - 0.12 * t; break;                                   // pull out
    case 2: s = 1.12; x = interpolate(t, [0, 1], [-60, 60]); break;       // pan right
    case 3: s = 1.12; x = interpolate(t, [0, 1], [60, -60]); break;       // pan left
    case 4: s = 1.12; y = interpolate(t, [0, 1], [40, -40]); break;       // tilt up
    default: s = 1.06 + 0.08 * t; x = -50 + 100 * t; y = -30 + 60 * t;    // diagonal push
  }
  x += Math.sin(frame / 37) * 14;   // slow sway: the picture "breathes"
  y += Math.cos(frame / 29) * 10;
  return {transform: `translate(${x}px, ${y}px) scale(${s})`};
};

// ---------------------------------------------------------------- particles (coins for money panels, dust otherwise)
const Particles: React.FC<{panel: number; seed: number}> = ({panel, seed}) => {
  const frame = useCurrentFrame();
  const coins = panel >= 5;
  const n = coins ? 16 : 26;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {Array.from({length: n}).map((_, k) => {
        const r = (a: string) => random(`${seed}-${k}-${a}`);
        const size = coins ? 16 + r('s') * 20 : 4 + r('s') * 7;
        const speed = (coins ? 1.4 : 0.5) + r('v') * (coins ? 1.6 : 0.8);
        const y = 1120 - ((frame * speed + r('o') * 1200) % 1180);
        const x = r('x') * 1920 + Math.sin(frame / 22 + r('p') * 6) * (coins ? 26 : 14);
        const flip = coins ? Math.abs(Math.cos(frame / 14 + r('f') * 6)) : 1;
        return (
          <div
            key={k}
            style={{
              position: 'absolute', left: x, top: y, width: size * flip, height: size, borderRadius: '50%',
              background: coins
                ? 'radial-gradient(circle at 35% 30%, #fff3b0, #f2b705 55%, #b07d00)'
                : 'rgba(255,255,255,0.8)',
              opacity: coins ? 0.62 : 0.22,
              boxShadow: coins ? '0 0 12px rgba(255,200,40,0.55)' : 'none',
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- subtitles: 3-4 word chunks, current word highlighted
type Chunk = {words: string[]; from: number; to: number; wordStarts: number[]};
const buildChunks = (text: string, frames: number): Chunk[] => {
  const words = text.replace(/[{}]/g, '').split(/\s+/).filter(Boolean);
  const weights = words.map((w) => w.length + 2);
  const total = weights.reduce((a, b) => a + b, 0) || 1;
  const starts: number[] = [];
  let acc = 0;
  weights.forEach((w) => { starts.push((acc / total) * frames); acc += w; });
  const chunks: Chunk[] = [];
  let cur: number[] = [];
  const flush = () => {
    if (!cur.length) return;
    const first = cur[0], last = cur[cur.length - 1];
    chunks.push({
      words: cur.map((i) => words[i]),
      from: starts[first],
      to: last + 1 < words.length ? starts[last + 1] : frames,
      wordStarts: cur.map((i) => starts[i]),
    });
    cur = [];
  };
  words.forEach((w, i) => {
    cur.push(i);
    if (cur.length >= 4 || (/[.,?!:;]$/.test(w) && cur.length >= 2)) flush();
  });
  flush();
  return chunks;
};

const Subtitles: React.FC<{text: string; frames: number; offset: number}> = ({text, frames, offset}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const chunks = React.useMemo(() => buildChunks(text, frames), [text, frames]);
  const af = frame - offset;
  const chunk = chunks.find((c) => af >= c.from && af < c.to);
  if (!chunk) return null;
  const pop = spring({frame: af - chunk.from, fps, config: {damping: 12, stiffness: 220}, durationInFrames: 14});
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 70}}>
      <div
        style={{
          transform: `scale(${0.82 + 0.18 * pop})`, opacity: Math.min(1, pop * 1.5),
          fontFamily: FONT, fontWeight: 900, fontSize: 76, textAlign: 'center', maxWidth: 1600,
          lineHeight: 1.1, letterSpacing: 1,
        }}
      >
        {chunk.words.map((w, i) => {
          const active = af >= chunk.wordStarts[i] && (i + 1 >= chunk.words.length || af < chunk.wordStarts[i + 1]);
          return (
            <span
              key={i}
              style={{
                color: active ? '#FFD83A' : '#FFFFFF', marginRight: 18, display: 'inline-block',
                WebkitTextStroke: '9px #000', paintOrder: 'stroke fill',
                transform: active ? 'scale(1.08)' : 'scale(1)',
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- 2D motion graphics: step badge, keyword card, debt counter
const StepBadge: React.FC<{step: number; total: number; offset: number}> = ({step, total, offset}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: frame - offset - 4, fps, config: {damping: 11, stiffness: 160}});
  return (
    <div style={{position: 'absolute', right: 48, top: 36, transform: `translateY(${(1 - p) * -90}px) scale(${0.8 + 0.2 * p})`,
      background: '#13233f', border: '4px solid #F2B705', borderRadius: 40, padding: '10px 28px',
      fontFamily: FONT, fontWeight: 900, fontSize: 40, color: '#fff', letterSpacing: 2}}>
      STEP <span style={{color: '#FFD83A'}}>{step}</span> / {total}
    </div>
  );
};

const KeyCard: React.FC<{text: string; offset: number; frames: number}> = ({text, offset, frames}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const af = frame - offset;
  const inP = spring({frame: af - 10, fps, config: {damping: 14, stiffness: 120}});
  const outP = interpolate(af, [frames - 16, frames - 4], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const line = interpolate(af, [22, 44], [0, 100], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  if (!text) return null;
  return (
    <div style={{position: 'absolute', left: 48, top: 36, transform: `translateX(${(1 - inP) * -700 - outP * 700}px)`,
      background: 'rgba(19,35,63,0.92)', borderRadius: 18, padding: '14px 34px 18px', boxShadow: '0 8px 24px rgba(0,0,0,0.4)'}}>
      <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 56, color: '#fff', letterSpacing: 1}}>{text}</div>
      <div style={{height: 7, width: `${line}%`, background: '#F2B705', borderRadius: 4, marginTop: 6}} />
    </div>
  );
};

const DebtCounter: React.FC<{from: number; to: number; offset: number; frames: number}> = ({from, to, offset, frames}) => {
  const frame = useCurrentFrame();
  const af = frame - offset;
  const v = Math.round(interpolate(af, [8, Math.max(20, frames * 0.7)], [from, to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  const free = v === 0;
  const shake = !free && from !== to ? Math.sin(af / 2) * 2 : 0;
  return (
    <div style={{position: 'absolute', right: 48, top: 128, transform: `translateX(${shake}px)`, textAlign: 'center',
      background: free ? '#1c7c3a' : '#a21d1d', border: '4px solid #fff', borderRadius: 16, padding: '8px 26px',
      fontFamily: FONT, fontWeight: 900, color: '#fff'}}>
      <div style={{fontSize: 24, letterSpacing: 3}}>{free ? 'DEBT-FREE!' : 'DEBT'}</div>
      <div style={{fontSize: 54}}>${v.toLocaleString('en-US')}</div>
    </div>
  );
};

// ---------------------------------------------------------------- one scene
const Scene: React.FC<{sc: SceneData; index: number}> = ({sc, index}) => {
  const frame = useCurrentFrame();
  const t = Math.min(1, Math.max(0, (frame - sc.overlap) / Math.max(1, sc.frames)));
  const fade = index === 0 ? 1 : interpolate(frame, [0, Math.max(1, sc.overlap)], [0, 1], {extrapolateRight: 'clamp'});
  const pulse = 0.05 + 0.04 * Math.sin(frame / 20);
  return (
    <AbsoluteFill style={{opacity: fade, backgroundColor: '#000', overflow: 'hidden'}}>
      <AbsoluteFill style={cameraStyle(sc.move, t, frame)}>
        <Img src={staticFile(sc.img)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </AbsoluteFill>
      <AbsoluteFill style={{backgroundColor: `rgba(255,226,150,${pulse})`}} />
      <Particles panel={sc.panel} seed={index} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 52%, rgba(0,0,0,0.55) 100%)'}} />
      {sc.step ? <StepBadge step={sc.step} total={sc.stepTotal ?? 45} offset={sc.overlap} /> : null}
      {sc.key ? <KeyCard text={sc.key} offset={sc.overlap} frames={sc.frames} /> : null}
      {sc.debtTo !== undefined && sc.debtFrom !== undefined ? <DebtCounter from={sc.debtFrom} to={sc.debtTo} offset={sc.overlap} frames={sc.frames} /> : null}
      <Subtitles text={sc.text} frames={sc.frames} offset={sc.overlap} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- film
export const StickFilm: React.FC<FilmProps> = ({scenes}) => {
  const frame = useCurrentFrame();
  const total = scenes.reduce((a, s) => a + s.frames, 0) || 1;
  let start = 0;
  const items = scenes.map((sc, i) => {
    const from = Math.max(0, start - sc.overlap);
    const ov = start - from;                       // the real overlap (scene 0 has none)
    const el = (
      <Sequence key={i} from={from} durationInFrames={sc.frames + ov}>
        <Scene sc={{...sc, overlap: ov}} index={i} />
      </Sequence>
    );
    start += sc.frames;
    return el;
  });
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      {items}
      <div style={{position: 'absolute', left: 0, top: 0, height: 8, width: `${(frame / total) * 100}%`, background: '#F2B705'}} />
    </AbsoluteFill>
  );
};
