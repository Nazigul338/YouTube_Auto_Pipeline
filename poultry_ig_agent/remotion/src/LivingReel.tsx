import React from 'react';
import {
  AbsoluteFill, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';

// Poultry Instagram Reel — «living photos». Python (poultry_ig_agent/remotion_reel.py) depth-model'ден 3 катмар (bg/mid/near)
// даярдайт жана убакыттарды props менен берет; үн/музыка — FFmpeg (Python). Бул файл визуалды гана.
const W = 1080;
const H = 1920;
const PH = 1920;                 // сүрөт аймагынын бийиктиги
const BG = '#16110d';
const YEL = '#ffd600';
const RED = '#d62027';
const INK = '#14100c';
const FONT = '"DejaVu Sans", Arial, sans-serif';

export type Shot = {
  bg: string; mid: string; near: string;   // public/ ичиндеги файлдар
  imgH: number;                            // катмар бийиктиги (px, туурасы 1080)
  start: number; dur: number;              // секунд
  title: string; num: number | null;
  advice: string[]; wt: [number, number][]; // кеңеш сөздөрү жана аларды айтуу убактысы (абсолюттук секунд)
  seed: number; dir: 1 | -1; tilt: 'down' | 'up';
  bulb: [number, number, number] | null;    // [x, y, r] — сүрөттүн ичинде, px (жарык булагы)
  particles: [number, number, number, number, number][]; // [u, v, z, r, speed]
  accent: string;
};
export type LivingProps = {total: number; fps: number; shots: Shot[]};

export const calcMeta = ({props}: {props: LivingProps}) => ({
  durationInFrames: Math.max(1, Math.round(props.total * props.fps)),
  fps: props.fps,
  width: W,
  height: H,
});

const easeOut = (x: number) => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);

const ShotView: React.FC<{s: Shot}> = ({s}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const p = Math.min(t / Math.max(s.dur, 0.01), 1);
  const phase = s.seed * 1.7;
  const ox = 4 * Math.sin(2 * Math.PI * (p * 0.5) + phase);          // параллакс (px)
  const zoom = 1.06 + 0.07 * p;                                        // дольи
  const over = s.imgH - PH;
  const ty = -(s.tilt === 'down' ? over * (0.55 - 0.4 * p) : over * (0.15 + 0.4 * p));   // тилт
  const breathe = 7 * Math.sin((2 * Math.PI * t) / 3.2 + phase);       // дем алуу (px)
  const breatheScale = 1 + 0.008 * Math.sin((2 * Math.PI * t) / 3.2 + phase);

  const layer = (src: string, d: number, extra?: React.CSSProperties) => (
    <Img
      src={staticFile(src)}
      style={{
        position: 'absolute', left: 0, top: 0, width: W, height: s.imgH,
        transform: `translate(${ox * (d - 0.45)}px, ${ty}px) scale(${zoom})`,
        transformOrigin: `50% ${PH / 2 - ty}px`,
        ...extra,
      }}
    />
  );

  // жарык тилкеси (диагональ)
  const bandX = (p * 1.9 - 0.45) * W * 1.2 - 0.55 * 300;
  // лампочка glow
  const pulse = 0.55 + 0.45 * Math.sin((2 * Math.PI * t) / 1.4) * (0.8 + 0.2 * Math.sin(t * 13));

  // кирүү: кыска ачылыш
  const fadeIn = interpolate(frame, [0, 6], [0.25, 1], {extrapolateRight: 'clamp'});

  // типографика
  const titleIn = spring({frame, fps, config: {damping: 16, stiffness: 140}, durationInFrames: 14});
  const badgeIn = spring({frame: frame - 4, fps, config: {damping: 9, stiffness: 160}});
  const cardIn = spring({frame: frame - 6, fps, config: {damping: 18, stiffness: 120}});

  const sticker = s.title ? (
    <div style={{
      position: 'absolute', top: 150, left: 0, width: W, display: 'flex', justifyContent: 'center',
      transform: `translateX(${(1 - titleIn) * s.dir * W * 0.9}px)`,
    }}>
      <div style={{
        background: YEL, color: INK, fontFamily: FONT, fontWeight: 800, fontSize: 62, lineHeight: 1.18,
        padding: '18px 34px', borderRadius: 40, maxWidth: 740, textAlign: 'center',
        boxShadow: '8px 12px 0 rgba(0,0,0,0.32)',
      }}>{s.title}</div>
    </div>
  ) : null;

  const badge = s.num ? (
    <div style={{
      position: 'absolute', left: 40, top: 100, width: 118, height: 118, borderRadius: 59, background: RED,
      border: '7px solid #fff', color: '#fff', fontFamily: FONT, fontWeight: 800, fontSize: 74,
      display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${Math.max(badgeIn, 0)})`,
      boxShadow: '6px 9px 0 rgba(0,0,0,0.35)',
    }}>{s.num}</div>
  ) : null;

  // кеңеш картасы + сөз-сөз белгилөө
  const now = s.start + t;
  let active = -1;
  s.wt.forEach(([a], i) => { if (now >= a) active = i; });
  const card = s.advice.length ? (
    <div style={{
      position: 'absolute', left: 60, width: W - 120, top: 1290, transform: `translateY(${(1 - cardIn) * 420}px)`,
      background: '#fff', borderRadius: 36, padding: '26px 34px 26px 120px', boxShadow: '10px 14px 0 rgba(0,0,0,0.38)',
      fontFamily: FONT, fontWeight: 800, fontSize: 54, lineHeight: 1.3, color: INK, textAlign: 'center',
    }}>
      <div style={{
        position: 'absolute', left: 26, top: 22, width: 66, height: 66, borderRadius: 33, background: '#2ea043',
        color: '#fff', fontSize: 44, lineHeight: '66px',
      }}>✓</div>
      {s.advice.map((w, i) => (
        <span key={i} style={{
          background: i === active ? YEL : 'transparent', borderRadius: 14, padding: '0 8px', margin: '0 2px',
          display: 'inline-block',
        }}>{w}</span>
      ))}
    </div>
  ) : null;

  return (
    <AbsoluteFill style={{background: BG, opacity: fadeIn}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: W, height: PH, overflow: 'hidden', background: '#000', filter: 'saturate(1.08) contrast(1.05)'}}>
        {/* фон: ошол эле сүрөт, бүдөмүк (толук экран) */}
        <Img src={staticFile(s.bg)} style={{position: 'absolute', left: -120, top: -120, width: W + 240, height: PH + 240, objectFit: 'cover', filter: 'blur(46px) brightness(0.72) saturate(1.25)'}} />
        {/* алдыңкы сүрөт: кесилбейт, табигый өлчөмдө, жумшак дольи */}
        <Img src={staticFile(s.bg)} style={{
          position: 'absolute', left: 0, top: Math.max(230, (1290 - s.imgH) / 2 + 80), width: W, height: s.imgH,
          transform: `scale(${1 + 0.035 * p}) translateY(${-breathe * 0.4}px)`, borderRadius: 26,
          boxShadow: '0 20px 60px rgba(0,0,0,0.5)',
        }} />
        {/* жылуу нур */}
        <div style={{
          position: 'absolute', left: 0, top: 0, height: PH, mixBlendMode: 'soft-light', opacity: 0.45,
          background: 'linear-gradient(105deg, rgba(255,200,120,0) 0%, rgba(255,226,170,0.65) 50%, rgba(255,200,120,0) 100%)',
          transform: `translateX(${bandX}px)`, width: 560,
        }} />
        {s.bulb ? (
          <div style={{
            position: 'absolute', left: s.bulb[0] * zoom - s.bulb[2] * 3 + (W / 2) * (1 - zoom) + ox * 0.45,
            top: (s.bulb[1] + ty) * zoom - s.bulb[2] * 3 + (PH / 2) * (1 - zoom) + (PH / 2 - ty) * (1 - zoom) * 0,
            width: s.bulb[2] * 6, height: s.bulb[2] * 6, borderRadius: '50%', mixBlendMode: 'screen', opacity: 0.85 * pulse,
            background: 'radial-gradient(circle, rgba(255,230,160,0.95) 0%, rgba(255,190,90,0.5) 35%, rgba(255,160,60,0) 70%)',
          }} />
        ) : null}
        {/* чаң/саман бөлүкчөлөрү */}
        {s.particles.map(([u, v, z, r, sp], i) => {
          const x = (((u * W + t * sp * 18 * (0.4 + z) + ox * (z - 0.45) * 1.6) % W) + W) % W;
          const y = (((v * PH - t * sp * 26 * (0.4 + z)) % PH) + PH) % PH;
          const rr = r * (0.7 + z);
          return <div key={i} style={{
            position: 'absolute', left: x - rr, top: y - rr, width: rr * 2, height: rr * 2, borderRadius: '50%',
            background: 'rgba(255,245,225,0.9)', opacity: 0.35 + 0.4 * z, filter: 'blur(1.2px)',
          }} />;
        })}
        {/* виньетка + ылдый караңгылоо */}
        <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.14) 100%)'}} />
        <div style={{position: 'absolute', left: 0, bottom: 0, width: W, height: 800, background: 'linear-gradient(to bottom, rgba(0,0,0,0), rgba(0,0,0,0.5))'}} />
      </div>
      {sticker}
      {badge}
      {card}
    </AbsoluteFill>
  );
};

export const LivingReel: React.FC<LivingProps> = ({shots, fps}) => (
  <AbsoluteFill style={{background: BG}}>
    {shots.map((s, i) => (
      <Sequence key={i} from={Math.round(s.start * fps)} durationInFrames={Math.max(1, Math.round(s.dur * fps))}>
        <ShotView s={s} />
      </Sequence>
    ))}
  </AbsoluteFill>
);
