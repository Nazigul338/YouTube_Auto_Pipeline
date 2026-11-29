import React, {useEffect, useState} from 'react';
import {Audio} from '@remotion/media';
import {linearTiming, TransitionSeries, type TransitionPresentation} from '@remotion/transitions';
import {fade} from '@remotion/transitions/fade';
import {wipe} from '@remotion/transitions/wipe';
import {
  AbsoluteFill, continueRender, delayRender, Easing, Img, interpolate, random, staticFile, useCurrentFrame,
  useVideoConfig, type CalculateMetadataFunction,
} from 'remotion';
import cyr800 from '@fontsource/montserrat/files/montserrat-cyrillic-800-normal.woff2';
import lat800 from '@fontsource/montserrat/files/montserrat-latin-800-normal.woff2';

// Still images → slow documentary camera moves (pan + zoom), soft transitions, grain, a quiet title.
// Every move/transition is derived from props (seed), so another topic gets a different film.
export type Move = 'push-in' | 'pull-out' | 'pan-left' | 'pan-right' | 'rise' | 'descend';
export type DriftProps = {
  readonly seed: string;
  readonly images: string[];          // files in public/
  readonly moves: Move[];             // one per image ('' → chosen from seed)
  readonly sceneSeconds: number;
  readonly transitionSeconds: number;
  readonly transitions: string[];     // 'fade' | 'dip' | 'wipe-soft'
  readonly title: string;
  readonly subtitle: string;
  readonly accent: string;
  readonly audio: string | null;
  readonly grain: number;
};

export const driftSeconds = (p: Pick<DriftProps, 'images' | 'sceneSeconds' | 'transitionSeconds'>) =>
  p.images.length * p.sceneSeconds - Math.max(0, p.images.length - 1) * p.transitionSeconds;

export const calculateDriftMetadata: CalculateMetadataFunction<DriftProps> = ({props}) => ({
  durationInFrames: Math.max(1, Math.round(driftSeconds(props) * 30)),   // бош props (тизмелөө) — 0 болбосун
});

const MOVES: Move[] = ['push-in', 'pull-out', 'pan-left', 'pan-right', 'rise', 'descend'];

const useFont = () => {
  const [h] = useState(() => delayRender('font'));
  useEffect(() => {
    const faces = [
      new FontFace('DriftFont', `url(${cyr800}) format('woff2')`, {weight: '800', unicodeRange: 'U+0400-045F'}),
      new FontFace('DriftFont', `url(${lat800}) format('woff2')`, {weight: '800', unicodeRange: 'U+0000-00FF, U+2000-206F'}),
    ];
    Promise.all(faces.map((f) => f.load())).then((l) => { l.forEach((f) => document.fonts.add(f)); continueRender(h); })
      .catch(() => continueRender(h));
  }, [h]);
};

const Shot: React.FC<{readonly src: string; readonly move: Move}> = ({src, move}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  // smooth in-out so the camera never starts or stops abruptly
  const t = interpolate(frame, [0, durationInFrames], [0, 1], {easing: Easing.bezier(0.45, 0, 0.55, 1), extrapolateRight: 'clamp'});
  const z0 = move === 'pull-out' ? 1.16 : 1.06;
  const z1 = move === 'push-in' ? 1.16 : move === 'pull-out' ? 1.04 : 1.1;
  const scale = z0 + (z1 - z0) * t;
  const dx = move === 'pan-left' ? 40 - 80 * t : move === 'pan-right' ? -40 + 80 * t : 0;
  const dy = move === 'rise' ? 30 - 60 * t : move === 'descend' ? -30 + 60 * t : 0;
  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#000'}}>
      <Img src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'cover', scale: String(scale), translate: `${dx}px ${dy}px`}} />
    </AbsoluteFill>
  );
};

const Grain: React.FC<{readonly seed: string; readonly strength: number}> = ({seed, strength}) => {
  const frame = useCurrentFrame();
  const s = Math.floor(random(`${seed}-g-${frame}`) * 1000);
  return (
    <AbsoluteFill style={{opacity: 0.16 * strength, mixBlendMode: 'overlay', pointerEvents: 'none'}}>
      <svg width="100%" height="100%">
        <filter id={`d${s}`}><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves={2} seed={s} /><feColorMatrix type="saturate" values="0" /></filter>
        <rect width="100%" height="100%" filter={`url(#d${s})`} />
      </svg>
    </AbsoluteFill>
  );
};

const Title: React.FC<{readonly title: string; readonly subtitle: string; readonly accent: string}> = ({title, subtitle, accent}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const c = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
  const op = interpolate(frame, [0.6 * fps, 1.6 * fps, 4.4 * fps, 5.4 * fps], [0, 1, 1, 0], c);
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', padding: '0 140px 150px', fontFamily: "DriftFont, 'DejaVu Sans', sans-serif"}}>
      <div style={{opacity: op, translate: `0px ${interpolate(frame, [0.6 * fps, 1.8 * fps], [18, 0], {...c, easing: Easing.bezier(0.16, 1, 0.3, 1)})}px`}}>
        <div style={{width: interpolate(frame, [1 * fps, 2.2 * fps], [0, 160], c), height: 4, backgroundColor: accent, marginBottom: 22}} />
        <div style={{color: '#f4efe6', fontSize: 84, fontWeight: 800, letterSpacing: 2, textShadow: '0 4px 24px rgba(0,0,0,0.6)'}}>{title}</div>
        <div style={{color: '#f4efe6', opacity: 0.8, fontSize: 34, marginTop: 10, textShadow: '0 2px 12px rgba(0,0,0,0.7)'}}>{subtitle}</div>
      </div>
    </AbsoluteFill>
  );
};

// 'dip': through a dark frame; 'wipe-soft': a slow wipe; 'fade': cross-dissolve
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const pres = (name: string): TransitionPresentation<any> =>
  name === 'wipe-soft' ? wipe({direction: 'from-left'}) : fade();

export const PhotoDrift: React.FC<DriftProps> = (p) => {
  useFont();
  const {fps} = useVideoConfig();
  const sc = Math.round(p.sceneSeconds * fps);
  const tr = Math.round(p.transitionSeconds * fps);
  const moves = p.images.map((_, i) => p.moves[i] || MOVES[Math.floor(random(`${p.seed}-m${i}`) * MOVES.length)]);
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      <TransitionSeries>
        {p.images.flatMap((src, i) => {
          const seq = (
            <TransitionSeries.Sequence key={`s${i}`} name={`Shot ${i + 1}`} durationInFrames={sc}>
              <Shot src={src} move={moves[i]} />
            </TransitionSeries.Sequence>
          );
          if (i === p.images.length - 1) return [seq];
          return [seq, <TransitionSeries.Transition key={`t${i}`} presentation={pres(p.transitions[i] ?? 'fade')} timing={linearTiming({durationInFrames: tr})} />];
        })}
      </TransitionSeries>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,0.5) 100%)'}} />
      <Grain seed={p.seed} strength={p.grain} />
      <Title title={p.title} subtitle={p.subtitle} accent={p.accent} />
      {p.audio ? <Audio src={staticFile(p.audio)} /> : null}
    </AbsoluteFill>
  );
};
