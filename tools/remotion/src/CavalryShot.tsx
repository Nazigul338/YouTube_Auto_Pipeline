import React, {useMemo} from 'react';
import {AbsoluteFill, interpolate, random, useCurrentFrame, useVideoConfig, type CalculateMetadataFunction} from 'remotion';

// Procedural, fully ANIMATED Mongol cavalry (vector silhouettes — not stock footage, no AI image): galloping horses with
// articulated legs, riders in conical lamellar helmets, a horsetail standard (tug) and pennants waving, dust clouds kicked
// up behind the horses, three parallax depth layers (far ridges / mid horde / near riders), wind-blown grass streaks.
// Historical note: the silhouettes are stylised (no faces, no brand marks); clothing = deel + lamellar helmet.
export type CavalryProps = {
  readonly variant: 'sunset' | 'night' | 'dawn';
  readonly seconds: number;
  readonly seed: string;
  readonly heading: 'right' | 'left';
};
export const calculateCavalryMetadata: CalculateMetadataFunction<CavalryProps> = ({props}) => ({
  durationInFrames: Math.max(1, Math.round(props.seconds * 30)),
});

const SKY = {
  sunset: {top: '#1b1230', mid: '#a4452c', low: '#f0a04b', sun: '#ffe2a0', sunX: 0.68, ink: '#0a0a0e', rim: '#ffb870', fog: '255,170,110'},
  night: {top: '#05070f', mid: '#10182a', low: '#2a3550', sun: '#cfd8ff', sunX: 0.25, ink: '#04050a', rim: '#8fa4d8', fog: '120,140,190'},
  dawn: {top: '#243a5c', mid: '#c98a6a', low: '#f4d3a0', sun: '#fff1c8', sunX: 0.3, ink: '#0b0d12', rim: '#ffd9a0', fog: '240,200,160'},
} as const;

const ridge = (seed: string, y0: number, amp: number, step: number) => {
  const pts: string[] = [];
  const ph = [1, 2, 3].map((k) => random(`${seed}-rp${k}`) * 6.28);
  for (let x = -200; x <= 2200; x += step) {
    const y = y0 - amp * (0.55 * Math.sin(x / 260 + ph[0]) + 0.3 * Math.sin(x / 111 + ph[1]) + 0.15 * Math.sin(x / 47 + ph[2]));
    pts.push(`${x},${y.toFixed(1)}`);
  }
  return `M-200,1200 L${pts.join(' L')} L2200,1200 Z`;
};

// One galloping rider in local coords (horse ≈ 310 px long, ground y = 0), facing +x. phase = gait phase (rad).
const Rider: React.FC<{readonly phase: number; readonly ink: string; readonly rim: string; readonly flag: number; readonly standard: boolean; readonly t: number}> = ({
  phase, ink, rim, flag, standard, t,
}) => {
  const wave = (k: number) => Math.sin(t * 0.5 + k) * 8;
  // articulated leg: upper segment swings with the gait, lower segment folds back while the leg is moving forward
  const leg = (hx: number, hy: number, ph: number, front: boolean) => {
    const sw = Math.sin(phase + ph);
    const a = (front ? 0.95 : 0.8) * sw + (front ? 0.12 : -0.18);
    const fold = 0.35 + 0.95 * Math.max(0, Math.cos(phase + ph));
    const kx = hx + Math.sin(a) * 66, ky = hy + Math.cos(a) * 66;
    const b = a - fold * (front ? 1 : -0.5) * (front ? 1 : -1) * (front ? 1 : 1) + (front ? 0 : 0.0);
    const hxn = kx + Math.sin(b) * 64, hyn = ky + Math.cos(b) * 64;
    return (
      <g>
        <path d={`M${hx},${hy} L${kx.toFixed(1)},${ky.toFixed(1)}`} stroke={ink} strokeWidth={15} strokeLinecap="round" />
        <path d={`M${kx.toFixed(1)},${ky.toFixed(1)} L${hxn.toFixed(1)},${hyn.toFixed(1)}`} stroke={ink} strokeWidth={8} strokeLinecap="round" />
        <ellipse cx={hxn + 4} cy={hyn + 1} rx={9} ry={5} fill={ink} transform={`rotate(${(b * 180) / Math.PI} ${hxn} ${hyn})`} />
      </g>
    );
  };
  const bob = Math.sin(phase * 2) * 6;
  const lean = Math.sin(phase * 2 + 0.6) * 0.025;
  return (
    <g transform={`translate(0 ${bob}) rotate(${(lean * 180) / Math.PI} 0 -140)`}>
      {/* tail */}
      <path d={`M-104,-150 C-140,-146 ${-158 + wave(1)},-112 ${-176 + wave(2)},${-86 + wave(3) * 0.7}`} stroke={ink} strokeWidth={13} fill="none" strokeLinecap="round" />
      <path d={`M-104,-150 C-136,-132 ${-150 + wave(2)},-104 ${-164 + wave(3)},${-70 + wave(1) * 0.6}`} stroke={ink} strokeWidth={8} fill="none" strokeLinecap="round" />
      {/* far legs, body, near legs */}
      {leg(-78, -116, 0.9, false)}
      {leg(70, -112, 3.6, true)}
      <path d="M-108,-128 C-112,-150 -100,-170 -70,-174 C-30,-178 10,-172 40,-176 C60,-180 72,-186 84,-200 C100,-224 124,-244 142,-250 L144,-268 L156,-252 C170,-252 188,-230 202,-204 C206,-195 199,-189 190,-191 C176,-194 164,-197 150,-186 C136,-176 126,-160 118,-140 C108,-116 80,-98 40,-98 C-10,-96 -70,-100 -108,-128 Z" fill={ink} />
      {/* mane streaming back */}
      <path d={`M96,-208 C84,-226 ${70 + wave(4) * 0.4},-232 ${56 + wave(5) * 0.5},-218`} stroke={ink} strokeWidth={9} fill="none" strokeLinecap="round" />
      {leg(-60, -114, 3.9, false)}
      {leg(88, -110, 0.4, true)}
      {/* rider: forward-leaning torso, deel tails flying, conical lamellar helmet, raised bow */}
      <path d={`M-22,-172 C-24,-208 -6,-244 22,-258 C42,-264 52,-246 46,-226 C40,-204 26,-180 12,-170 Z`} fill={ink} />
      <path d={`M-18,-196 C${-48 + wave(6)},-206 ${-76 + wave(7)},-198 ${-98 + wave(8)},${-176 + wave(9) * 0.5} L-82,-170 C${-58 + wave(7) * 0.6},-184 -40,-182 -14,-172 Z`} fill={ink} />
      <circle cx={34} cy={-276} r={14} fill={ink} />
      <path d="M18,-282 L36,-322 L52,-282 Z" fill={ink} />
      <path d="M14,-280 L56,-280" stroke={ink} strokeWidth={5} strokeLinecap="round" />
      <path d="M44,-236 C62,-240 78,-246 92,-252" stroke={ink} strokeWidth={9} fill="none" strokeLinecap="round" />
      <path d="M86,-296 C106,-264 108,-232 90,-206" stroke={ink} strokeWidth={4.5} fill="none" strokeLinecap="round" />
      <path d="M86,-296 L90,-206" stroke={ink} strokeWidth={1.4} />
      <path d="M-8,-176 C14,-150 30,-136 44,-126" stroke={ink} strokeWidth={14} fill="none" strokeLinecap="round" />
      {/* rim light on back/neck (sun side) */}
      <path d="M-70,-175 C-30,-179 10,-173 40,-177 C60,-181 72,-187 84,-201 C100,-225 124,-245 142,-251" stroke={rim} strokeWidth={2.4} fill="none" opacity={0.8} />
      {standard ? (
        <g>
          <path d="M-30,-176 L-22,-470" stroke={ink} strokeWidth={5} />
          <path d="M-22,-470 L-32,-492 L-12,-492 Z" fill={ink} />
          <circle cx={-22} cy={-472} r={10} fill={ink} />
          {Array.from({length: 9}, (_, i) => (
            <path key={i} d={`M-22,${-452 + i * 2} C${-52 - i * 5 + wave(i)},${-440 + i * 6} ${-84 - i * 9 + wave(i + 3)},${-412 + i * 9} ${-118 - i * 8 + wave(i + 5)},${-380 + i * 15}`}
              stroke={ink} strokeWidth={4.5} fill="none" strokeLinecap="round" />
          ))}
        </g>
      ) : (
        <g>
          <path d="M-6,-170 L36,-408" stroke={ink} strokeWidth={4} />
          <path d={`M36,-408 L${36 - 92 + wave(flag)},${-394 + wave(flag + 2) * 0.6} L${36 - 78 + wave(flag + 1)},${-362} Z`} fill={ink} />
        </g>
      )}
    </g>
  );
};

type Dust = {x: number; y: number; r: number; born: number; vx: number};

export const CavalryShot: React.FC<CavalryProps> = ({variant, seconds, seed, heading}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const S = SKY[variant];
  const dir = heading === 'right' ? 1 : -1;
  const t = frame;
  const prog = frame / Math.max(1, durationInFrames - 1);

  const ridges = useMemo(() => [ridge(`${seed}-1`, 700, 120, 40), ridge(`${seed}-2`, 790, 90, 36), ridge(`${seed}-3`, 880, 60, 30)], [seed]);
  const clouds = useMemo(() => Array.from({length: 7}, (_, i) => ({x: random(`${seed}-cx${i}`) * 2400 - 200, y: 60 + random(`${seed}-cy${i}`) * 380,
    w: 380 + random(`${seed}-cw${i}`) * 520, v: 0.2 + random(`${seed}-cv${i}`) * 0.5})), [seed]);
  const horde = useMemo(() => Array.from({length: 26}, (_, i) => ({x: random(`${seed}-hx${i}`) * 2300 - 200, row: random(`${seed}-hr${i}`),
    ph: random(`${seed}-hp${i}`) * 6.28, sp: 0.95 + random(`${seed}-hs${i}`) * 0.25})), [seed]);
  const near = useMemo(() => [
    {x: 380, y: 930, s: 1.35, ph: 0.0, sp: 1.0, standard: true, v: 1.0},
    {x: 1020, y: 985, s: 1.6, ph: 1.9, sp: 1.07, standard: false, v: 1.25},
    {x: 1520, y: 925, s: 1.3, ph: 3.7, sp: 0.97, standard: false, v: 0.9},
    {x: 80, y: 1010, s: 1.75, ph: 5.0, sp: 1.04, standard: false, v: 1.4},
  ], []);
  const dust = useMemo(() => {
    const d: Dust[] = [];
    for (let i = 0; i < 90; i++) d.push({x: random(`${seed}-dx${i}`) * 2300 - 200, y: 760 + random(`${seed}-dy${i}`) * 230, r: 40 + random(`${seed}-dr${i}`) * 90,
      born: random(`${seed}-db${i}`) * 60, vx: 0.8 + random(`${seed}-dv${i}`) * 1.6});
    return d;
  }, [seed]);

  const camX = interpolate(prog, [0, 1], [0, -260 * dir]);       // world drifts opposite to the heading (tracking shot)
  const zoom = interpolate(prog, [0, 1], [1.0, 1.08]);
  const wrap = (v: number, span: number) => ((v % span) + span) % span - 200;

  return (
    <AbsoluteFill style={{backgroundColor: S.ink, overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `scale(${zoom})`, transformOrigin: '55% 70%'}}>
        <svg width={1920} height={1080} viewBox="0 0 1920 1080">
          <defs>
            <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor={S.top} /><stop offset="0.55" stopColor={S.mid} /><stop offset="1" stopColor={S.low} />
            </linearGradient>
            <radialGradient id="sun"><stop offset="0" stopColor={S.sun} stopOpacity={0.95} /><stop offset="1" stopColor={S.sun} stopOpacity={0} /></radialGradient>
            <filter id="b3"><feGaussianBlur stdDeviation="3" /></filter>
            <filter id="b30"><feGaussianBlur stdDeviation="30" /></filter>
            <filter id="b12"><feGaussianBlur stdDeviation="12" /></filter>
          </defs>
          <rect width={1920} height={1080} fill="url(#sky)" />
          <circle cx={S.sunX * 1920 + camX * 0.03} cy={variant === 'night' ? 230 : 560} r={variant === 'night' ? 70 : 260} fill="url(#sun)" />
          {clouds.map((c, i) => (
            <ellipse key={i} cx={wrap(c.x + frame * c.v * dir * 0.6 + camX * 0.05, 2400)} cy={c.y} rx={c.w / 2} ry={c.w / 11}
              fill={`rgba(${S.fog},${variant === 'night' ? 0.12 : 0.22})`} filter="url(#b30)" />
          ))}
          {/* far ridges (slow parallax) */}
          <g transform={`translate(${camX * 0.12} 0)`}><path d={ridges[0]} fill={S.mid} opacity={0.55} filter="url(#b3)" /></g>
          <g transform={`translate(${camX * 0.25} 0)`}><path d={ridges[1]} fill={S.ink} opacity={0.62} /></g>
          <rect y={700} width={1920} height={200} fill={`rgba(${S.fog},0.18)`} filter="url(#b30)" />
          {/* distant horde, small, behind dust */}
          <g transform={`translate(${camX * 0.5} 0)`}>
            {horde.map((h, i) => {
              const x = wrap(h.x + frame * 3.2 * h.sp * dir, 2300);
              const y = 835 + h.row * 55;
              const sc = 0.2 + h.row * 0.12;
              return (
                <g key={i} transform={`translate(${x} ${y}) scale(${sc * dir} ${sc})`} opacity={0.92}>
                  <Rider phase={h.ph + frame * 0.42 * h.sp} ink={S.ink} rim={S.rim} flag={i} standard={false} t={frame} />
                </g>
              );
            })}
          </g>
          {/* dust kicked up (rises, expands, fades) */}
          <g>
            {dust.map((d, i) => {
              const age = ((frame + d.born * 3) % 84) / 84;
              const x = wrap(d.x + frame * d.vx * dir * 0.5 + camX * 0.6, 2300) - dir * age * 120;
              return <circle key={i} cx={x} cy={d.y - age * 90} r={d.r * (0.6 + age * 1.1)} fill={`rgba(${S.fog},${(0.30 * (1 - age) * (variant === 'night' ? 0.7 : 1)).toFixed(3)})`} filter="url(#b12)" />;
            })}
          </g>
          {/* near riders (fast parallax, big) */}
          <g transform={`translate(${camX * 1.1} 0)`}>
            {near.map((r, i) => {
              const x = wrap(r.x + frame * 5.2 * r.v * dir, 2400) + 40;
              return (
                <g key={i} transform={`translate(${x} ${r.y}) scale(${r.s * dir} ${r.s})`}>
                  <Rider phase={r.ph + frame * 0.46 * r.sp} ink={S.ink} rim={S.rim} flag={i * 2} standard={r.standard} t={frame} />
                </g>
              );
            })}
          </g>
          {/* ground + foreground grass streaks */}
          <rect y={960} width={1920} height={130} fill={S.ink} />
          {Array.from({length: 60}, (_, i) => {
            const x = wrap(random(`${seed}-gx${i}`) * 2400 + frame * (14 + (i % 5) * 4) * -dir, 2400) + 60;
            const h = 40 + random(`${seed}-gh${i}`) * 90;
            return <path key={i} d={`M${x},1100 C${x + 6 * dir},${1100 - h * 0.6} ${x + 22 * dir},${1100 - h * 0.9} ${x + 34 * dir + Math.sin(frame / 7 + i) * 7},${1100 - h}`}
              stroke={S.ink} strokeWidth={3 + (i % 3)} fill="none" filter="url(#b3)" />;
          })}
        </svg>
      </AbsoluteFill>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,0.55) 100%)'}} />
    </AbsoluteFill>
  );
};
