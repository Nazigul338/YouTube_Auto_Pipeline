import React, { useEffect, useMemo, useState } from "react";
import { cancelRender, continueRender, delayRender, interpolate, staticFile } from "remotion";
import { camTransform, CamState, Geo, H, W } from "./geo";

type Lit = { fill: string; pulse?: boolean; regs: Geo["regions"]; appear: number; t: number };

/** Hand-painted look: vector coast (always sharp) + painted land texture + glowing shore + level-of-detail trees. */
export const PaintLayer: React.FC<{ geo: Geo; cam: CamState; lit: Lit[] }> = ({ geo, cam, lit }) => {
  const [trees, setTrees] = useState<[number, number][] | null>(null);
  const [handle] = useState(() => delayRender("Loading trees"));
  useEffect(() => {
    fetch(staticFile("sat/trees.json")).then((r) => r.json()).then((d) => { setTrees(d); continueRender(handle); }).catch(cancelRender);
  }, [handle]);
  const z = cam.z;
  // the array order is random, so "the first N" is an even thinning: constant on-screen density at every zoom
  const n = 1500 * z * z;
  const s = Math.min(1.9, 0.75 + 0.16 * Math.log2(Math.max(1, z)) + (z > 6 ? (z - 6) * 0.03 : 0));
  const paths = useMemo(() => {
    let shadow = "", dark = "", lightP = "";
    if (!trees) return { shadow, dark, lightP };
    const N = Math.min(trees.length, Math.ceil(n));
    for (let i = 0; i < N; i++) {
      const x = (trees[i][0] - cam.cx) * z + W / 2, y = (trees[i][1] - cam.cy) * z + H / 2;
      if (x < -20 || x > W + 20 || y < -20 || y > H + 20) continue;
      const k = s * (0.8 + ((i * 37) % 10) / 22) * Math.min(1, (n - i) / (0.15 * n)); // newest trees grow in, never pop
      const w = 4.2 * k, h = 11 * k;
      shadow += `M${x} ${y}l${w * 2.6} ${-h * 0.22}l${-w * 0.6} ${h * 0.42}z`;
      dark += `M${x - w} ${y}Q${x - w * 0.9} ${y - h * 0.6} ${x} ${y - h}Q${x + w * 0.9} ${y - h * 0.6} ${x + w} ${y}Q${x} ${y + h * 0.18} ${x - w} ${y}z`;
      lightP += `M${x - w * 0.75} ${y - h * 0.12}Q${x - w * 0.7} ${y - h * 0.55} ${x} ${y - h * 0.92}Q${x - w * 0.05} ${y - h * 0.4} ${x - w * 0.75} ${y - h * 0.12}z`;
    }
    return { shadow, dark, lightP };
  }, [trees, cam.cx, cam.cy, z, n, s]);
  const vx = cam.cx - W / 2 / z, vy = cam.cy - H / 2 / z;
  return (
    <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
      <defs>
        <clipPath id="landP" clipPathUnits="userSpaceOnUse"><path d={geo.landD} /></clipPath>
        <filter id="shoreBlur" filterUnits="userSpaceOnUse" x={vx} y={vy} width={W / z} height={H / z}><feGaussianBlur stdDeviation={9 / z} /></filter>
        <filter id="glowP" filterUnits="userSpaceOnUse" x={vx} y={vy} width={W / z} height={H / z}><feGaussianBlur stdDeviation={5 / z} /></filter>
        <filter id="waves" x="0" y="0" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency="0.012 0.03" numOctaves={4} seed={4} />
          <feColorMatrix values="0 0 0 0 0.75  0 0 0 0 0.88  0 0 0 0 1  0 0.9 0 0 -0.36" />
        </filter>
        <radialGradient id="seaP" cx="50%" cy="45%" r="78%">
          <stop offset="0%" stopColor="#2F6E9E" /><stop offset="65%" stopColor="#275F8C" /><stop offset="100%" stopColor="#1C4669" />
        </radialGradient>
        <radialGradient id="vigP" cx="50%" cy="48%" r="75%">
          <stop offset="65%" stopColor="#000" stopOpacity={0} /><stop offset="100%" stopColor="#000" stopOpacity={0.28} />
        </radialGradient>
      </defs>
      <rect width={W} height={H} fill="url(#seaP)" />
      <rect width={W} height={H} filter="url(#waves)" opacity={0.35} />
      <g transform={camTransform(cam)}>
        <path d={geo.landD} fill="none" stroke="#6FB9D6" strokeWidth={30 / z} strokeLinejoin="round" opacity={0.75} filter="url(#shoreBlur)" />
        <path d={geo.landD} fill="none" stroke="#BFE6EE" strokeWidth={8 / z} strokeLinejoin="round" opacity={0.75} filter="url(#glowP)" />
        <g clipPath="url(#landP)">
          <image href={staticFile("sat/paint_land.jpg")} x={-W / 2} y={-W / 2} width={W} height={W} preserveAspectRatio="none" />
          {geo.regions.map((r, i) => (
            <path key={i} d={r.d} fill="none" stroke="#6B4A22" strokeOpacity={0.6} strokeWidth={1.8} strokeDasharray="8 5" vectorEffect="non-scaling-stroke" />
          ))}
        </g>
        <path d={geo.landD} fill="none" stroke="#F0E6C4" strokeWidth={2.2} strokeOpacity={0.9} strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
      </g>
      <path d={paths.shadow} fill="#1E240C" opacity={0.3} />
      <path d={paths.dark} fill="#3C5222" />
      <path d={paths.lightP} fill="#6F8A35" />
      <g transform={camTransform(cam)}>
        {lit.map(({ fill, pulse, regs, appear, t }, i) => {
          const flash = pulse === false ? 0 : interpolate(t, [0.1, 0.35, 0.9], [0, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return (
            <g key={i} opacity={appear}>
              <g clipPath="url(#landP)">
                {regs.map((r, j) => (<path key={j} d={r.d} fill={fill} fillOpacity={0.62 + 0.2 * flash} />))}
              </g>
              {regs.map((r, j) => (<path key={"o" + j} d={r.d} fill="none" stroke="#FFF6DC" strokeOpacity={0.95} strokeWidth={2.8} vectorEffect="non-scaling-stroke" />))}
            </g>
          );
        })}
      </g>
      <rect width={W} height={H} fill="url(#vigP)" />
    </svg>
  );
};
