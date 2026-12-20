import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import type {DiagramPalette} from './Diagram';

// "The Keeper": an original vector guide (round head, hair bun, rust scarf, cream apron). Drawn in code, so it is
// ours, license-free and always in the same style as the diagrams. One character, seven poses.
export type Pose = 'idle' | 'point' | 'think' | 'surprise' | 'worry' | 'cheer' | 'walk';
export const POSES: Pose[] = ['idle', 'point', 'think', 'surprise', 'worry', 'cheer', 'walk'];

type Pt = [number, number];
const SH_L: Pt = [-44, -150], SH_R: Pt = [44, -150];
// Arm = control point + hand (the arm always starts at the shoulder; local coords: ground y=0, ~300 tall)
const ARMS: Record<Pose, {l: [Pt, Pt]; r: [Pt, Pt]}> = {
  idle: {l: [[-66, -120], [-60, -90]], r: [[66, -120], [60, -90]]},
  point: {l: [[-66, -120], [-60, -90]], r: [[104, -184], [196, -214]]},
  think: {l: [[-52, -104], [12, -112]], r: [[70, -118], [22, -164]]},
  surprise: {l: [[-100, -170], [-98, -246]], r: [[100, -170], [98, -246]]},
  worry: {l: [[-62, -118], [-10, -140]], r: [[62, -118], [10, -140]]},
  cheer: {l: [[-108, -196], [-92, -272]], r: [[108, -196], [92, -272]]},
  walk: {l: [[-66, -120], [-62, -94]], r: [[66, -120], [62, -94]]},
};

const Face: React.FC<{pose: Pose; ink: string; blink: boolean}> = ({pose, ink, blink}) => {
  const eyeY = -212;
  const wide = pose === 'surprise';
  const brows: Record<Pose, [number, number]> = {idle: [0, 0], point: [-2, -2], think: [-3, 4], surprise: [-10, -10],
    worry: [-7, -7], cheer: [-1, -1], walk: [0, 0]};   // negative = inner end raised
  const [bl, br] = brows[pose];
  const mouth = pose === 'surprise' ? <ellipse cx={0} cy={-176} rx={9} ry={12} fill={ink} />
    : pose === 'worry' ? <path d="M -14 -172 q 7 -8 14 0 q 7 8 14 0" fill="none" stroke={ink} strokeWidth={5} strokeLinecap="round" />
    : pose === 'think' ? <path d="M -10 -174 h 20" stroke={ink} strokeWidth={5} strokeLinecap="round" />
    : <path d={pose === 'cheer' ? 'M -20 -180 q 20 28 40 0 z' : 'M -16 -178 q 16 16 32 0'} fill={pose === 'cheer' ? ink : 'none'}
            stroke={ink} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />;
  return (
    <g>
      {[-1, 1].map((s) => blink
        ? <path key={s} d={`M ${s * 24 - 9} ${eyeY} h 18`} stroke={ink} strokeWidth={5} strokeLinecap="round" />
        : <circle key={s} cx={s * 24} cy={eyeY} r={wide ? 8.5 : 6} fill={ink} />)}
      <path d={`M -38 ${eyeY - 20 - bl} l 26 ${2 * bl}`} stroke={ink} strokeWidth={5} strokeLinecap="round" />
      <path d={`M 12 ${eyeY - 20 + br} l 26 ${-2 * br}`} stroke={ink} strokeWidth={5} strokeLinecap="round" />
      {mouth}
      <circle cx={-44} cy={-190} r={8} fill="#d97a5a" opacity={0.35} />
      <circle cx={44} cy={-190} r={8} fill="#d97a5a" opacity={0.35} />
    </g>
  );
};

export const Keeper: React.FC<{pose: Pose; palette: DiagramPalette; frame: number}> = ({pose, palette: p, frame}) => {
  const ink = p.ink, skin = '#e9bf97', hair = '#4a3322';
  const bob = pose === 'walk' ? Math.sin(frame / 4) * 6 : Math.sin(frame / 14) * 3;
  const blink = frame % 96 > 90;
  const a = ARMS[pose];
  const swing = pose === 'walk' ? Math.sin(frame / 4) * 22 : 0;
  const arm = (sh: Pt, l: [Pt, Pt], dy: number) => (
    <g>
      <path d={`M ${sh[0]} ${sh[1]} Q ${l[0][0]} ${l[0][1] + dy / 2} ${l[1][0]} ${l[1][1] + dy}`} fill="none" stroke={ink} strokeWidth={34} />
      <path d={`M ${sh[0]} ${sh[1]} Q ${l[0][0]} ${l[0][1] + dy / 2} ${l[1][0]} ${l[1][1] + dy}`} fill="none" stroke={p.accent} strokeWidth={22} />
      <circle cx={l[1][0]} cy={l[1][1] + dy} r={14} fill={skin} stroke={ink} strokeWidth={5} />
    </g>
  );
  return (
    <g strokeLinejoin="round" strokeLinecap="round">
      <ellipse cx={0} cy={4} rx={86} ry={11} fill={ink} opacity={0.18} />
      <g transform={`translate(0 ${-Math.abs(bob)})`}>
        {/* legs */}
        <path d={`M -20 -92 L ${-24 - swing / 2} -10`} stroke={ink} strokeWidth={24} />
        <path d={`M 20 -92 L ${24 + swing / 2} -10`} stroke={ink} strokeWidth={24} />
        <ellipse cx={-26 - swing / 2} cy={-6} rx={25} ry={12} fill="#5a3b26" stroke={ink} strokeWidth={5} />
        <ellipse cx={26 + swing / 2} cy={-6} rx={25} ry={12} fill="#5a3b26" stroke={ink} strokeWidth={5} />
        {/* arms behind body */}
        {/* coat + apron */}
        <path d="M -50 -156 Q -62 -96 -56 -80 H 56 Q 62 -96 50 -156 Q 0 -172 -50 -156 Z" fill={p.accent} stroke={ink} strokeWidth={6} />
        <path d="M -30 -140 H 30 L 38 -80 H -38 Z" fill={p.paper} stroke={ink} strokeWidth={5} />
        <path d="M -12 -122 h 24 v 22 h -24 z" fill="none" stroke={ink} strokeWidth={3} opacity={0.5} />
        {arm(SH_L, a.l, swing)}
        {arm(SH_R, a.r, -swing)}
        {/* scarf */}
        <path d="M -42 -160 Q 0 -140 42 -160 L 38 -142 Q 0 -122 -38 -142 Z" fill={p.accent2} stroke={ink} strokeWidth={5} />
        <path d="M 22 -148 l 12 40 l 14 -6 l -8 -38 Z" fill={p.accent2} stroke={ink} strokeWidth={5} />
        {/* head */}
        <circle cx={0} cy={-212} r={62} fill={skin} stroke={ink} strokeWidth={6} />
        <path d="M -62 -214 Q -64 -282 0 -280 Q 64 -282 62 -214 Q 40 -250 0 -248 Q -40 -250 -62 -214 Z" fill={hair} stroke={ink} strokeWidth={6} />
        <circle cx={0} cy={-292} r={20} fill={hair} stroke={ink} strokeWidth={6} />
        <Face pose={pose} ink={ink} blink={blink} />
      </g>
    </g>
  );
};

// Placed on top of a diagram: slides in, stays, slides out.
export const GuideLayer: React.FC<{pose: Pose; side: 'left' | 'right'; palette: DiagramPalette; feetY?: number; scale?: number}> =
  ({pose, side, palette, feetY = 860, scale = 0.8}) => {
  const f = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const inn = spring({frame: f - 10, fps, config: {damping: 15, stiffness: 110}});
  const out = interpolate(f, [durationInFrames - 22, durationInFrames - 6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const off = (1 - inn + out) * 420;
  const x = side === 'right' ? 1740 + off : 180 - off;
  const flip = side === 'right' ? -1 : 1;     // character looks toward the picture
  return (
    <AbsoluteFill>
      <svg width="1920" height="1080" viewBox="0 0 1920 1080">
        <g transform={`translate(${x} ${feetY}) scale(${scale * flip} ${scale})`}>
          <Keeper pose={pose} palette={palette} frame={f} />
        </g>
      </svg>
    </AbsoluteFill>
  );
};

// Preview sheet: all poses in a row (for design review; not used in videos).
export const GuideSheet: React.FC<{palette: DiagramPalette}> = ({palette}) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{background: palette.paper, fontFamily: 'DejaVu Sans, Arial, sans-serif'}}>
      <svg width="1920" height="1080" viewBox="0 0 1920 1080">
        {POSES.map((pz, i) => (
          <g key={pz} transform={`translate(${160 + (i % 4) * 540} ${i < 4 ? 500 : 960}) scale(0.9 0.9)`}>
            <Keeper pose={pz} palette={palette} frame={f} />
            <text x={0} y={46} textAnchor="middle" fontSize={36} fontWeight={700} fill={palette.ink}>{pz}</text>
          </g>
        ))}
      </svg>
    </AbsoluteFill>
  );
};
