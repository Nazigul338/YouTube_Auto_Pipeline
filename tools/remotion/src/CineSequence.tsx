import React, {useEffect, useState} from 'react';
import {Audio} from '@remotion/media';
import {linearTiming, TransitionSeries, type TransitionPresentation, type TransitionPresentationComponentProps} from '@remotion/transitions';
import {fade} from '@remotion/transitions/fade';
import {
  AbsoluteFill, continueRender, delayRender, Easing, Img, interpolate, random, staticFile, useCurrentFrame,
  useVideoConfig, type CalculateMetadataFunction,
} from 'remotion';
import cyr800 from '@fontsource/montserrat/files/montserrat-cyrillic-800-normal.woff2';
import lat800 from '@fontsource/montserrat/files/montserrat-latin-800-normal.woff2';

// A short film from stills. Unlike PhotoDrift (one pan/zoom per still + cross-fades), every shot here gets
// its own camera grammar aimed at the subject (focus point), a depth-of-field treatment (sharp subject area over
// a blurred copy, same transform — no ghosting), and story-driven transitions (dissolve / dip / light leak / zoom-through).
export type Camera = 'dolly-in' | 'dolly-out' | 'truck-left' | 'truck-right' | 'pedestal-up' | 'rack-focus' | 'parallax-orbit';
export type Shot = {
  readonly src: string;
  readonly camera: Camera;
  readonly focus: [number, number];   // subject centre, 0..1 (zoom aims here)
  readonly seconds: number;
};
export type CineProps = {
  readonly seed: string;
  readonly shots: Shot[];
  readonly transitions: string[];       // between shots: 'dissolve' | 'dip' | 'leak' | 'zoom'
  readonly transitionSeconds: number;
  readonly title: string;
  readonly subtitle: string;
  readonly endCard: string;
  readonly accent: string;
  readonly audio: string | null;
};

export const cineSeconds = (p: Pick<CineProps, 'shots' | 'transitionSeconds'>) =>
  p.shots.reduce((a, s) => a + s.seconds, 0) - Math.max(0, p.shots.length - 1) * p.transitionSeconds;

export const calculateCineMetadata: CalculateMetadataFunction<CineProps> = ({props}) => ({
  durationInFrames: Math.max(1, Math.round(cineSeconds(props) * 30)),
});

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const smooth = Easing.bezier(0.42, 0, 0.58, 1);

export const useFont = () => {
  const [h] = useState(() => delayRender('font'));
  useEffect(() => {
    const faces = [
      new FontFace('CineFont', `url(${cyr800}) format('woff2')`, {weight: '800', unicodeRange: 'U+0400-045F'}),
      new FontFace('CineFont', `url(${lat800}) format('woff2')`, {weight: '800', unicodeRange: 'U+0000-00FF, U+2000-206F'}),
    ];
    Promise.all(faces.map((f) => f.load())).then((l) => { l.forEach((f) => document.fonts.add(f)); continueRender(h); })
      .catch(() => continueRender(h));
  }, [h]);
};

// Camera grammar → per-frame transform for the foreground plate (bg moves at ~45% → depth).
const cameraAt = (cam: Camera, t: number, focus: [number, number]) => {
  const [fx, fy] = focus;
  const toward = (k: number) => ({x: (0.5 - fx) * 1920 * k, y: (0.5 - fy) * 1080 * k});   // pull subject toward centre
  switch (cam) {
    case 'dolly-in': { const s = 1.04 + 0.14 * t; const o = toward(0.10 * t); return {s, x: o.x, y: o.y, rot: 0, blur: 0}; }
    case 'dolly-out': { const s = 1.2 - 0.14 * t; const o = toward(0.10 * (1 - t)); return {s, x: o.x, y: o.y, rot: 0, blur: 0}; }
    case 'truck-left': return {s: 1.12, x: 70 - 140 * t, y: 0, rot: 0, blur: 0};
    case 'truck-right': return {s: 1.12, x: -70 + 140 * t, y: 0, rot: 0, blur: 0};
    case 'pedestal-up': return {s: 1.12 + 0.03 * t, x: 0, y: 45 - 90 * t, rot: 0, blur: 0};
    case 'rack-focus': { const o = toward(0.06); return {s: 1.08 + 0.04 * t, x: o.x, y: o.y, rot: 0, blur: 8 * (1 - Math.min(1, t * 1.8))}; }
    case 'parallax-orbit': return {s: 1.14, x: -50 + 100 * t, y: 0, rot: -2.2 + 4.4 * t, blur: 0};
  }
};

const ShotView: React.FC<{readonly shot: Shot}> = ({shot}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  // the shot's OWN length (useVideoConfig().durationInFrames inside a TransitionSeries.Sequence returned the whole
  // composition's 900 frames → camera moved only ~1/8 of its path and rack-focus never resolved; found in local QC)
  const len = Math.round(shot.seconds * fps);
  const t = interpolate(frame, [0, len - 1], [0, 1], {...clamp, easing: smooth});
  const c = cameraAt(shot.camera, t, shot.focus);
  const origin = `${(shot.focus[0] * 100).toFixed(1)}% ${(shot.focus[1] * 100).toFixed(1)}%`;
  const src = staticFile(shot.src);
  // depth WITHOUT ghosting (local test: a background plate moving at a different speed doubled the subject's
  // outline — one still has no real depth map). Both plates share ONE transform; depth comes from focus fall-off:
  // the background plate is blurred, the subject area (soft mask) stays sharp; parallax feel = whole-frame 3D turn.
  const mask = `radial-gradient(ellipse 44% 60% at ${origin}, #000 50%, transparent 100%)`;
  const tf = {transformOrigin: origin, scale: String(c.s), translate: `${c.x}px ${c.y}px`, rotate: `0 1 0 ${c.rot}deg`};
  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#05070a', perspective: 1400}}>
      <AbsoluteFill style={tf}>
        <Img src={src} style={{width: '100%', height: '100%', objectFit: 'cover', filter: `blur(${1.6 + c.blur}px)`}} />
      </AbsoluteFill>
      <AbsoluteFill style={{...tf, WebkitMaskImage: mask, maskImage: mask}}>
        <Img src={src} style={{width: '100%', height: '100%', objectFit: 'cover', filter: c.blur > 0.05 ? `blur(${c.blur}px)` : undefined}} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ── transitions ───────────────────────────────────────────────────────────
type P = TransitionPresentationComponentProps<Record<string, never>>;
const Dip: React.FC<P> = ({children, presentationDirection, presentationProgress: p}) => {
  // out: fade to near-black in the first half; in: fade up in the second half
  // dip to deep shadow (never pure black: the brief stays readable and no "black screen" frame appears)
  const o = presentationDirection === 'exiting' ? interpolate(p, [0, 0.5, 1], [1, 0.25, 0], clamp)
    : interpolate(p, [0, 0.5, 1], [0, 0.25, 1], clamp);
  // no backgroundColor here: Remotion keeps this wrapper around the shot for its whole life, so a black fill
  // covered the PREVIOUS shot during the preceding dissolve (local QC: frames 392–393 black). Black = root bg.
  return <AbsoluteFill style={{opacity: o}}>{children}</AbsoluteFill>;
};
const Leak: React.FC<P> = ({children, presentationDirection, presentationProgress: p}) => {
  const o = presentationDirection === 'exiting' ? 1 : p;
  const glow = Math.sin(Math.PI * p);
  return (
    <AbsoluteFill style={{opacity: o}}>
      {children}
      {presentationDirection === 'entering' ? (
        <AbsoluteFill style={{mixBlendMode: 'screen', opacity: 0.55 * glow,
          background: 'radial-gradient(ellipse 60% 80% at 80% 30%, rgba(255,180,90,0.95), rgba(255,120,40,0.35) 45%, transparent 75%)'}} />
      ) : null}
    </AbsoluteFill>
  );
};
const Zoom: React.FC<P> = ({children, presentationDirection, presentationProgress: p}) => {
  const out = presentationDirection === 'exiting';
  // entering starts LARGER (1.12 → 1): a smaller entering frame showed its edges like a picture-in-picture
  const s = out ? 1 + 0.25 * p : 1.12 - 0.12 * p;
  const b = out ? 10 * p : 10 * (1 - p);
  return <AbsoluteFill style={{opacity: out ? 1 : p, scale: String(s), filter: `blur(${b}px)`}}>{children}</AbsoluteFill>;
};
const mk = (C: React.FC<P>): TransitionPresentation<Record<string, never>> => ({component: C, props: {}});
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const pres = (n: string): TransitionPresentation<any> =>
  n === 'dip' ? mk(Dip) : n === 'leak' ? mk(Leak) : n === 'zoom' ? mk(Zoom) : fade();

// ── unified look ──────────────────────────────────────────────────────────
export const Grade: React.FC<{readonly seed: string}> = ({seed}) => {
  const frame = useCurrentFrame();
  const s = Math.floor(random(`${seed}-${frame}`) * 1000);
  return (
    <>
      {/* teal shadows / warm highlights, gentle halation, vignette, grain — the same on every shot */}
      <AbsoluteFill style={{mixBlendMode: 'soft-light', background: 'linear-gradient(180deg, rgba(20,60,80,0.45), rgba(255,170,90,0.25))'}} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 52%, rgba(0,0,0,0.55) 100%)'}} />
      <AbsoluteFill style={{opacity: 0.12, mixBlendMode: 'overlay'}}>
        <svg width="100%" height="100%"><filter id={`c${s}`}><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={s} /><feColorMatrix type="saturate" values="0" /></filter>
          <rect width="100%" height="100%" filter={`url(#c${s})`} /></svg>
      </AbsoluteFill>
    </>
  );
};

export const Titles: React.FC<{readonly title: string; readonly subtitle: string; readonly endCard: string; readonly accent: string; readonly endLow?: boolean}> = (p) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const a = interpolate(frame, [0.5 * fps, 1.3 * fps, 3.0 * fps, 3.6 * fps], [0, 1, 1, 0], clamp);
  const e = interpolate(frame, [durationInFrames - 3.2 * fps, durationInFrames - 2.4 * fps, durationInFrames - 0.6 * fps, durationInFrames], [0, 1, 1, 0], clamp);
  const font = "CineFont, 'DejaVu Sans', sans-serif";
  return (
    <>
      {(p.title || p.subtitle) ? <AbsoluteFill style={{justifyContent: 'flex-end', padding: '0 150px 140px', fontFamily: font, opacity: a}}>
        <div style={{width: interpolate(frame, [0.8 * fps, 1.8 * fps], [0, 140], clamp), height: 3, backgroundColor: p.accent, marginBottom: 20}} />
        <div style={{color: '#f3ede3', fontSize: 78, fontWeight: 800, letterSpacing: 3, textShadow: '0 4px 26px rgba(0,0,0,0.65)'}}>{p.title}</div>
        <div style={{color: '#f3ede3', opacity: 0.82, fontSize: 32, marginTop: 8, textShadow: '0 2px 12px rgba(0,0,0,0.7)'}}>{p.subtitle}</div>
      </AbsoluteFill> : null}
      {p.endCard ? <AbsoluteFill style={{justifyContent: p.endLow ? 'flex-end' : 'center', alignItems: 'center', paddingBottom: p.endLow ? 120 : 0, fontFamily: font, opacity: e}}>
        <div style={{color: '#f3ede3', fontSize: 54, fontWeight: 800, letterSpacing: 6, textShadow: '0 4px 30px rgba(0,0,0,0.8)'}}>{p.endCard}</div>
      </AbsoluteFill> : null}
    </>
  );
};

export const CineSequence: React.FC<CineProps> = (p) => {
  useFont();
  const {fps} = useVideoConfig();
  const tr = Math.round(p.transitionSeconds * fps);
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      <AbsoluteFill style={{filter: 'contrast(1.06) saturate(0.92)'}}>
        <TransitionSeries>
          {p.shots.flatMap((s, i) => {
            const seq = (
              <TransitionSeries.Sequence key={`s${i}`} name={`Shot ${i + 1} · ${s.camera}`} durationInFrames={Math.round(s.seconds * fps)}>
                <ShotView shot={s} />
              </TransitionSeries.Sequence>
            );
            return i === p.shots.length - 1 ? [seq]
              : [seq, <TransitionSeries.Transition key={`t${i}`} presentation={pres(p.transitions[i] ?? 'dissolve')} timing={linearTiming({durationInFrames: tr})} />];
          })}
        </TransitionSeries>
      </AbsoluteFill>
      <Grade seed={p.seed} />
      <Titles title={p.title} subtitle={p.subtitle} endCard={p.endCard} accent={p.accent} />
      {p.audio ? <Audio src={staticFile(p.audio)} /> : null}
    </AbsoluteFill>
  );
};
