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
export type FilmProps = {scenes: SceneData[]; style?: number};

const FONT = '"DejaVu Sans", "Arial Black", Arial, sans-serif';

// ---------------------------------------------------------------- 6 montage styles: a video picks one, so videos do not look alike
type St = {
  accent: string; card: string; hi: string; sub: 'stroke' | 'box'; subSize: number; filter: string; vig: number;
  fx: 'coins' | 'dust' | 'square' | 'none'; badge: 'left' | 'right'; moveShift: number; trans: 'fade' | 'slide';
};
const STYLES: St[] = [
  {accent: '#F2B705', card: 'rgba(19,35,63,0.92)', hi: '#FFD83A', sub: 'stroke', subSize: 76, filter: 'none', vig: 0.55, fx: 'coins', badge: 'right', moveShift: 0, trans: 'fade'},
  {accent: '#2EE6A6', card: 'rgba(8,44,40,0.92)', hi: '#2EE6A6', sub: 'stroke', subSize: 72, filter: 'saturate(1.12) hue-rotate(-6deg)', vig: 0.4, fx: 'square', badge: 'left', moveShift: 3, trans: 'slide'},
  {accent: '#FF6B6B', card: 'rgba(58,28,43,0.92)', hi: '#FF8E8E', sub: 'box', subSize: 68, filter: 'contrast(1.05) saturate(1.1)', vig: 0.5, fx: 'none', badge: 'right', moveShift: 2, trans: 'fade'},
  {accent: '#FFFFFF', card: 'rgba(17,17,17,0.9)', hi: '#FFFFFF', sub: 'box', subSize: 64, filter: 'grayscale(0.35) contrast(1.08)', vig: 0.7, fx: 'dust', badge: 'left', moveShift: 5, trans: 'slide'},
  {accent: '#4DA3FF', card: 'rgba(11,29,51,0.92)', hi: '#7DBBFF', sub: 'stroke', subSize: 74, filter: 'saturate(1.05) hue-rotate(8deg)', vig: 0.45, fx: 'square', badge: 'right', moveShift: 1, trans: 'fade'},
  {accent: '#D9822B', card: 'rgba(59,42,23,0.92)', hi: '#FFB347', sub: 'box', subSize: 70, filter: 'sepia(0.28) saturate(1.05)', vig: 0.6, fx: 'dust', badge: 'left', moveShift: 4, trans: 'slide'},
];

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
const Particles: React.FC<{panel: number; seed: number; st: St}> = ({panel, seed, st}) => {
  const frame = useCurrentFrame();
  if (st.fx === 'none') return null;
  const coins = st.fx === 'coins' && panel >= 5;
  const square = st.fx === 'square';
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
              position: 'absolute', left: x, top: y, width: size * flip, height: size, borderRadius: square ? 4 : '50%',
              background: square ? st.accent : coins
                ? 'radial-gradient(circle at 35% 30%, #fff3b0, #f2b705 55%, #b07d00)'
                : 'rgba(255,255,255,0.8)',
              opacity: coins ? 0.62 : square ? 0.28 : 0.22,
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

const Subtitles: React.FC<{text: string; frames: number; offset: number; st: St}> = ({text, frames, offset, st}) => {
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
          fontFamily: FONT, fontWeight: 900, fontSize: st.subSize, textAlign: 'center', maxWidth: 1600,
          lineHeight: 1.1, letterSpacing: 1,
          ...(st.sub === 'box' ? {background: 'rgba(0,0,0,0.62)', borderRadius: 22, padding: '10px 30px'} : {}),
        }}
      >
        {chunk.words.map((w, i) => {
          const active = af >= chunk.wordStarts[i] && (i + 1 >= chunk.words.length || af < chunk.wordStarts[i + 1]);
          return (
            <span
              key={i}
              style={{
                color: active ? st.hi : '#FFFFFF', marginRight: 18, display: 'inline-block',
                ...(st.sub === 'stroke' ? {WebkitTextStroke: '9px #000', paintOrder: 'stroke fill'} : {}),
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
const StepBadge: React.FC<{step: number; total: number; offset: number; st: St}> = ({step, total, offset, st}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: frame - offset - 4, fps, config: {damping: 11, stiffness: 160}});
  return (
    <div style={{position: 'absolute', [st.badge]: 48, top: 36, transform: `translateY(${(1 - p) * -90}px) scale(${0.8 + 0.2 * p})`,
      background: st.card, border: `4px solid ${st.accent}`, borderRadius: 40, padding: '10px 28px',
      fontFamily: FONT, fontWeight: 900, fontSize: 40, color: '#fff', letterSpacing: 2}}>
      STEP <span style={{color: st.hi}}>{step}</span> / {total}
    </div>
  );
};

const KeyCard: React.FC<{text: string; offset: number; frames: number; st: St}> = ({text, offset, frames, st}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const af = frame - offset;
  const inP = spring({frame: af - 10, fps, config: {damping: 14, stiffness: 120}});
  const outP = interpolate(af, [frames - 16, frames - 4], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const line = interpolate(af, [22, 44], [0, 100], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  if (!text) return null;
  return (
    <div style={{position: 'absolute', [st.badge === 'right' ? 'left' : 'right']: 48, top: 36,
      transform: `translateX(${((1 - inP) * -700 - outP * 700) * (st.badge === 'right' ? 1 : -1)}px)`,
      background: st.card, borderRadius: 18, padding: '14px 34px 18px', boxShadow: '0 8px 24px rgba(0,0,0,0.4)'}}>
      <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 56, color: '#fff', letterSpacing: 1}}>{text}</div>
      <div style={{height: 7, width: `${line}%`, background: st.accent, borderRadius: 4, marginTop: 6}} />
    </div>
  );
};

const DebtCounter: React.FC<{from: number; to: number; offset: number; frames: number; st: St}> = ({from, to, offset, frames, st}) => {
  const frame = useCurrentFrame();
  const af = frame - offset;
  const v = Math.round(interpolate(af, [8, Math.max(20, frames * 0.7)], [from, to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  const free = v === 0;
  const shake = !free && from !== to ? Math.sin(af / 2) * 2 : 0;
  return (
    <div style={{position: 'absolute', [st.badge]: 48, top: 128, transform: `translateX(${shake}px)`, textAlign: 'center',
      background: free ? '#1c7c3a' : '#a21d1d', border: '4px solid #fff', borderRadius: 16, padding: '8px 26px',
      fontFamily: FONT, fontWeight: 900, color: '#fff'}}>
      <div style={{fontSize: 24, letterSpacing: 3}}>{free ? 'DEBT-FREE!' : 'DEBT'}</div>
      <div style={{fontSize: 54}}>${v.toLocaleString('en-US')}</div>
    </div>
  );
};

// ---------------------------------------------------------------- one scene
const Scene: React.FC<{sc: SceneData; index: number; st: St}> = ({sc, index, st}) => {
  const frame = useCurrentFrame();
  const t = Math.min(1, Math.max(0, (frame - sc.overlap) / Math.max(1, sc.frames)));
  const fade = index === 0 ? 1 : interpolate(frame, [0, Math.max(1, sc.overlap)], [0, 1], {extrapolateRight: 'clamp'});
  const pulse = 0.05 + 0.04 * Math.sin(frame / 20);
  return (
    <AbsoluteFill style={{opacity: fade, backgroundColor: '#000', overflow: 'hidden',
      transform: st.trans === 'slide' && index > 0 ? `translateX(${(1 - fade) * 90}px)` : undefined}}>
      <AbsoluteFill style={{...cameraStyle(sc.move + st.moveShift, t, frame), filter: st.filter}}>
        <Img src={staticFile(sc.img)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </AbsoluteFill>
      <AbsoluteFill style={{backgroundColor: `rgba(255,226,150,${pulse})`}} />
      <Particles panel={sc.panel} seed={index} st={st} />
      <AbsoluteFill style={{background: `radial-gradient(ellipse at center, rgba(0,0,0,0) 52%, rgba(0,0,0,${st.vig}) 100%)`}} />
      {sc.step ? <StepBadge step={sc.step} total={sc.stepTotal ?? 45} offset={sc.overlap} st={st} /> : null}
      {sc.key ? <KeyCard text={sc.key} offset={sc.overlap} frames={sc.frames} st={st} /> : null}
      {sc.debtTo !== undefined && sc.debtFrom !== undefined ? <DebtCounter from={sc.debtFrom} to={sc.debtTo} offset={sc.overlap} frames={sc.frames} st={st} /> : null}
      <Subtitles text={sc.text} frames={sc.frames} offset={sc.overlap} st={st} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- film
export const StickFilm: React.FC<FilmProps> = ({scenes, style}) => {
  const st = STYLES[(style ?? 0) % STYLES.length];
  const frame = useCurrentFrame();
  const total = scenes.reduce((a, s) => a + s.frames, 0) || 1;
  let start = 0;
  const items = scenes.map((sc, i) => {
    const from = Math.max(0, start - sc.overlap);
    const ov = start - from;                       // the real overlap (scene 0 has none)
    const el = (
      <Sequence key={i} from={from} durationInFrames={sc.frames + ov}>
        <Scene sc={{...sc, overlap: ov}} index={i} st={st} />
      </Sequence>
    );
    start += sc.frames;
    return el;
  });
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      {items}
      <div style={{position: 'absolute', left: 0, top: 0, height: 8, width: `${(frame / total) * 100}%`, background: st.accent}} />
    </AbsoluteFill>
  );
};
