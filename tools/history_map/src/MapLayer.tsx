import React from "react";
import { interpolate, staticFile } from "remotion";
import { camTransform, CamState, Geo, H, project, toScreen, W, WORLD } from "./geo";
import type { Highlight } from "./types";
import { SERIF } from "./fonts";
import { THEME } from "./theme";
import { PaintLayer } from "./PaintLayer";

const OCEAN = () => THEME.ocean;
const OCEAN_DEEP = () => THEME.oceanDeep;
const SHALLOW = () => THEME.shallow;
const LAND = () => THEME.land;
const BORDER = () => THEME.border;

type Props = { geo: Geo; cam: CamState; highlights: { h: Highlight; t: number }[]; fps: number; sat?: string };

const regionMatches = (r: Geo["regions"][number], h: Highlight) => {
  const key = h.by ?? "NAME";
  const v = key === "SUBJECTO" ? r.subj : key === "PARTOF" ? r.partof : r.name;
  return h.match.some((m) => m.toLowerCase() === v.toLowerCase());
};

export const MapLayer: React.FC<Props> = ({ geo, cam, highlights, sat }) => {
  if (sat === "paint") {
    const litP = highlights.map(({ h, t }) => ({
      fill: h.fill, pulse: h.pulse, t, regs: geo.regions.filter((r) => regionMatches(r, h)),
      appear: interpolate(t, [0, 0.45], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
    }));
    return <PaintLayer geo={geo} cam={cam} lit={litP} />;
  }
  if (sat) return <SatLayer geo={geo} cam={cam} highlights={highlights} sat={sat} fps={0} />;
  // visible window in map space (filter regions are clamped to it to keep rendering fast)
  const vx = cam.cx - W / 2 / cam.z;
  const vy = cam.cy - (H * 0.5) / cam.z;
  const vw = W / cam.z;
  const vh = H / cam.z;
  const reliefFreq = 0.16; // map-space noise -> moves and scales with the map, never "boils"

  const lit = highlights.map(({ h, t }) => {
    const regs = geo.regions.filter((r) => regionMatches(r, h));
    const appear = interpolate(t, [0, 0.45], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    return { h, regs, appear, t };
  });

  return (
    <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
      <defs>
        <radialGradient id="ocean" cx="50%" cy="42%" r="75%">
          <stop offset="0%" stopColor={THEME.oceanLight} />
          <stop offset="70%" stopColor={OCEAN()} />
          <stop offset="100%" stopColor={OCEAN_DEEP()} />
        </radialGradient>
        <clipPath id="landClip" clipPathUnits="userSpaceOnUse">
          <path d={geo.landD} />
        </clipPath>
        {/* raised-relief hillshade: fractal noise lit from the north-west */}
        <filter id="relief" filterUnits="userSpaceOnUse" x={vx} y={vy} width={vw} height={vh} colorInterpolationFilters="sRGB">
          <feTurbulence type="fractalNoise" baseFrequency={reliefFreq} numOctaves={4} seed={7} result="n" />
          <feDiffuseLighting in="n" surfaceScale={1.4 / Math.sqrt(cam.z)} lightingColor="#fff" diffuseConstant={1.0} result="light0">
            <feDistantLight azimuth={225} elevation={48} />
          </feDiffuseLighting>
          {/* compress the lighting so it reads as gentle terrain, not crumpled paper */}
          <feComponentTransfer in="light0" result="light">
            <feFuncR type="linear" slope={0.3} intercept={0.74} />
            <feFuncG type="linear" slope={0.3} intercept={0.74} />
            <feFuncB type="linear" slope={0.3} intercept={0.74} />
          </feComponentTransfer>
          <feComposite in="light" in2="SourceGraphic" operator="in" result="lightIn" />
          <feBlend in="SourceGraphic" in2="lightIn" mode="multiply" />
        </filter>
        {/* screen-space shadow + shallow-water halo so land looks raised above the sea */}
        <filter id="coast" x="-5%" y="-5%" width="110%" height="110%" colorInterpolationFilters="sRGB">
          <feGaussianBlur in="SourceAlpha" stdDeviation={4} result="d" />
          <feGaussianBlur in="d" stdDeviation={10} result="db" />
          <feFlood floodColor={SHALLOW()} floodOpacity={0.55} />
          <feComposite in2="db" operator="in" result="halo" />
          <feGaussianBlur in="SourceAlpha" stdDeviation={5} result="sb" />
          <feOffset in="sb" dx={5} dy={8} result="so" />
          <feFlood floodColor="#0d1f26" floodOpacity={0.55} />
          <feComposite in2="so" operator="in" result="shadow" />
          <feMerge>
            <feMergeNode in="halo" />
            <feMergeNode in="shadow" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
        <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation={7} />
        </filter>
        <radialGradient id="vignette" cx="50%" cy="45%" r="70%">
          <stop offset="60%" stopColor="#000" stopOpacity={0} />
          <stop offset="100%" stopColor="#000" stopOpacity={0.38} />
        </radialGradient>
      </defs>

      <rect width={W} height={H} fill="url(#ocean)" />

      <g filter="url(#coast)">
        <g transform={camTransform(cam)}>
          <path d={geo.landD} fill={LAND()} filter={THEME.relief ? "url(#relief)" : undefined} />
        </g>
      </g>

      <g transform={camTransform(cam)}>
        {/* territory fills, clipped to the real coastline */}
        <g clipPath="url(#landClip)">
          {lit.map(({ h, regs, appear }, i) => (
            <g key={i} opacity={appear} filter="url(#relief)">
              {regs.map((r, j) => (
                <path key={j} d={r.d} fill={h.fill} />
              ))}
            </g>
          ))}
        </g>
        {/* all borders of the era, thin */}
        <g fill="none" stroke={BORDER()} strokeOpacity={0.7} strokeWidth={THEME.borderW} vectorEffect="non-scaling-stroke" clipPath="url(#landClip)">
          {geo.regions.map((r, i) => (
            <path key={i} d={r.d} vectorEffect="non-scaling-stroke" />
          ))}
        </g>
        {/* coastline */}
        <path d={geo.landD} fill="none" stroke={THEME.coast} strokeWidth={2.2} vectorEffect="non-scaling-stroke" />
        {/* highlighted territories: bold black outline + a brief white flash on arrival */}
        {lit.map(({ h, regs, appear, t }, i) => {
          const flash = h.pulse === false ? 0 : interpolate(t, [0.1, 0.35, 0.9], [0, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return (
            <g key={i} clipPath="url(#landClip)" opacity={appear}>
              {flash > 0 &&
                regs.map((r, j) => (
                  <path key={"f" + j} d={r.d} fill="none" stroke="#FFF6C8" strokeOpacity={flash} strokeWidth={14} vectorEffect="non-scaling-stroke" filter="url(#glow)" />
                ))}
              {regs.map((r, j) => (
                <path key={j} d={r.d} fill="none" stroke="#141414" strokeWidth={3.6} vectorEffect="non-scaling-stroke" />
              ))}
            </g>
          );
        })}
      </g>

      <rect width={W} height={H} fill="url(#vignette)" pointerEvents="none" />
    </svg>
  );
};

/** Satellite look: NASA Blue Marble texture in map space, translucent fills with glowing outlines. */
const SatLayer: React.FC<Props & { sat: string }> = ({ geo, cam, highlights, sat }) => {
  const lit = highlights.map(({ h, t }) => {
    const regs = geo.regions.filter((r) => regionMatches(r, h));
    const appear = interpolate(t, [0, 0.45], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    return { h, regs, appear, t };
  });
  return (
    <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
      <defs>
        <clipPath id="landClipS" clipPathUnits="userSpaceOnUse"><path d={geo.landD} /></clipPath>
        <filter id="satGlow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation={6} /></filter>
        <radialGradient id="vignetteS" cx="50%" cy="45%" r="72%">
          <stop offset="55%" stopColor="#000" stopOpacity={0} />
          <stop offset="100%" stopColor="#000" stopOpacity={0.5} />
        </radialGradient>
      </defs>
      <rect width={W} height={H} fill={THEME.satBg} />
      <g transform={camTransform(cam)}>
        <image href={staticFile(sat)} x={-WORLD / 2} y={-WORLD / 2} width={WORLD} height={WORLD} preserveAspectRatio="none" style={{ filter: THEME.satFilter }} />
        <g fill="none" stroke="#ffffff" strokeOpacity={0.28} strokeWidth={1} vectorEffect="non-scaling-stroke" clipPath="url(#landClipS)">
          {geo.regions.map((r, i) => (<path key={i} d={r.d} vectorEffect="non-scaling-stroke" />))}
        </g>
        {lit.map(({ h, regs, appear, t }, i) => {
          const flash = h.pulse === false ? 0 : interpolate(t, [0.1, 0.35, 0.9], [0, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return (
            <g key={i} opacity={appear}>
              <g clipPath="url(#landClipS)">
                {regs.map((r, j) => (<path key={"f" + j} d={r.d} fill={h.fill} fillOpacity={0.6 + 0.2 * flash} />))}
              </g>
              <g clipPath="url(#landClipS)">
                {regs.map((r, j) => (<path key={"g" + j} d={r.d} fill="none" stroke={h.fill} strokeWidth={12} strokeOpacity={0.8} vectorEffect="non-scaling-stroke" filter="url(#satGlow)" />))}
                {regs.map((r, j) => (<path key={"o" + j} d={r.d} fill="none" stroke="#ffffff" strokeOpacity={0.9} strokeWidth={2.6} vectorEffect="non-scaling-stroke" />))}
              </g>
            </g>
          );
        })}
      </g>
      <rect width={W} height={H} fill="url(#vignetteS)" pointerEvents="none" />
    </svg>
  );
};

/** Country labels + flags, drawn ABOVE characters and props so they are never hidden. */
export const MapLabels: React.FC<Props> = ({ geo, cam, highlights }) => {
  const lit = highlights.map(({ h, t }) => {
    const regs = geo.regions.filter((r) => regionMatches(r, h));
    const appear = interpolate(t, [0, 0.45], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    return { h, regs, appear, t };
  });
  return (
    <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
      {/* labels + flags in screen space so they stay crisp and readable at any zoom */}
      {lit.map(({ h, regs, appear, t }, i) => {
        if (!h.label || regs.length === 0) return null;
        let p: [number, number];
        if (h.labelAt) {
          p = toScreen(cam, project(h.labelAt));
        } else {
          // centroid of the biggest matching piece
          const big = regs.reduce((a, b) => (b.d.length > a.d.length ? b : a));
          p = toScreen(cam, big.centroid);
        }
        const s = interpolate(t, [0.15, 0.4, 0.55], [0.6, 1.08, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        const size = h.labelSize ?? 58;
        const flagW = size * 1.15;
        // a label whose anchor is off-screen (or when zoomed in past maxZoom) is hidden rather than
        // pinned to the frame edge; one whose anchor is on-screen is nudged fully inside the frame
        if (p[0] < -10 || p[0] > W + 10 || p[1] < -10 || p[1] > H * 0.72) return null;
        const zFade = h.maxZoom ? interpolate(cam.z, [h.maxZoom, h.maxZoom * 1.15], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;
        if (zFade <= 0) return null;
        const estW = h.label.length * size * 0.56;
        const px = Math.min(W - 24 - estW / 2, Math.max(24 + estW / 2, p[0]));
        const py = Math.min(H - 40, Math.max(size + (h.flag ? size * 2 : 0) + 20, p[1]));
        return (
          <g key={i} transform={`translate(${px} ${py}) scale(${s})`} opacity={appear * zFade}>
            {h.flag && (
              <g transform={`translate(${-flagW / 2} ${-size * 1.95})`}>
                <rect x={-4} y={-4} width={flagW + 8} height={flagW * 0.75 + 8} rx={6} fill="#fff" stroke="#141414" strokeWidth={3} />
                <image href={staticFile(`flags/${h.flag}.svg`)} width={flagW} height={flagW * 0.75} preserveAspectRatio="none" />
              </g>
            )}
            <text textAnchor="middle" fontFamily={SERIF} fontWeight={800} fontSize={size} fill="#fff" stroke="#141414" strokeWidth={size * 0.16} paintOrder="stroke" strokeLinejoin="round">
              {h.label}
            </text>
          </g>
        );
      })}

    </svg>
  );
};
