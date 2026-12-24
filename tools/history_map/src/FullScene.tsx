import React from "react";
import { Img, interpolate, staticFile, Easing } from "remotion";
import { H, W } from "./geo";
import type { Story } from "./types";

// FULL-SCREEN archive scenes (history-map standard, 2026-12-23): the picture takes over the whole 1080x1920 frame (map, chibi, pins and big text are
// covered); only captions + frame UI stay on top. Picture = HD crop, main band (height from aspect ratio) over a blurred sepia extension of itself.
// Motion: kenburns | pan | parallax (original bg + cut-out that grows/breathes, no holes) + optional smoke / dust overlays.
export type FullSceneDef = {
  src: string; t0: number; t1: number; ratio: number; motion?: "kenburns" | "pan" | "parallax";
  layers?: { near?: string }; fit?: "contain"; dir?: 1 | -1; amp?: number; sway?: number; smoke?: boolean; dust?: boolean; pos?: string; fade?: number;
  card?: { side: "left" | "right"; title: string; sub?: string; color?: string }; // near-square pictures: picture fills one side, painted title panel on the other
};
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = Easing.inOut(Easing.cubic);

const Blob: React.FC<{ x: number; y: number; r: number; p: number; vx: number; vy: number; a: number; c: string }> = ({ x, y, r, p, vx, vy, a, c }) => (
  <div style={{ position: "absolute", left: `${(x + vx * p) * 100}%`, top: `${(y + vy * p) * 100}%`, width: r, height: r, marginLeft: -r / 2, marginTop: -r / 2, borderRadius: "50%",
    background: `radial-gradient(circle, ${c} 0%, rgba(0,0,0,0) 68%)`, opacity: a * Math.sin(Math.PI * Math.min(1, Math.max(0, p))), filter: "blur(14px)" }} />
);

const Scene: React.FC<{ s: FullSceneDef; t: number }> = ({ s, t }) => {
  const len = s.t1 - s.t0, p = Math.min(1, Math.max(0, (t - s.t0) / len)), e = interpolate(p, [0, 1], [0, 1], { ...clamp, easing: ease });
  const f = s.fade ?? 0.7;
  const op = interpolate(t, [s.t0, s.t0 + f, s.t1 - f, s.t1], [0, 1, 1, 0], clamp);
  const amp = s.amp ?? 1, dir = s.dir ?? 1, pos = s.pos ?? "50% 50%";
  const land = W > H;
  const bandH = land ? H : s.fit === "contain" ? Math.round((W * 0.97) / s.ratio) : Math.round(Math.min(1500, Math.max(900, (W * 1.25) / s.ratio)));
  const mode = s.motion ?? "kenburns";
  let zoom = interpolate(e, [0, 1], [1.0, 1.16]), tx = 0, nearGrow = 1;
  if (mode === "pan") { zoom = 1.14; tx = interpolate(e, [0, 1], [-4.5 * amp * dir, 4.5 * amp * dir]); }
  if (mode === "kenburns") tx = s.fit === "contain" ? 0 : interpolate(e, [0, 1], [1.2 * dir, -1.2 * dir]);
  if (s.fit === "contain") zoom = interpolate(e, [0, 1], [1.0, 1.05]);
  if (mode === "parallax") { zoom = interpolate(e, [0, 1], [1.04, 1.15]); tx = interpolate(e, [0, 1], [1.6 * amp * dir, -1.6 * amp * dir]);
    nearGrow = 1 + 0.05 * amp * e + (s.sway ?? 0) * 0.008 * (1 + Math.sin(t * 3.0)); }
  const img = (src: string, k: number): React.CSSProperties => ({ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", objectFit: land && s.ratio < 1.45 ? "contain" : "cover", objectPosition: pos,
    transform: `translateX(${tx}%) scale(${zoom * k})`, transformOrigin: pos, filter: "contrast(1.05) saturate(1.05)" });
  if (s.card) {
    const w = Math.round(H * s.ratio * 1.0), left = s.card.side === "left", c = s.card.color ?? "#E9B44C";
    const inn = interpolate(t, [s.t0 + 0.5, s.t0 + 1.1], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
    const line = interpolate(t, [s.t0 + 0.9, s.t0 + 1.6], [0, 1], clamp);
    const m = `linear-gradient(to ${left ? "left" : "right"}, transparent 0%, #000 ${s.fit === "contain" ? 4 : 12}%)`;
    const pic: React.CSSProperties = { position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", transform: `translateX(${tx * 0.6}%) scale(${zoom * 1.02})` };
    return (
      <div style={{ position: "absolute", inset: 0, opacity: op, overflow: "hidden", background: "#0F3D4A" }}>
        <Img src={staticFile(s.src)} style={{ position: "absolute", left: "-12%", top: "-6%", width: "124%", height: "112%", objectFit: "cover", filter: "blur(46px) brightness(0.62) saturate(1.25)", transform: `scale(${1.05 + 0.04 * e})` }} />
        <div style={{ position: "absolute", top: 0, height: H, width: w, [left ? "left" : "right"]: 0, overflow: "hidden", WebkitMaskImage: m, maskImage: m }}>
          <Img src={staticFile(s.src)} style={pic} />
          {s.layers?.near && <Img src={staticFile(s.layers.near)} style={{ ...pic, transform: `translateX(${tx * 0.6}%) scale(${zoom * 1.02 * (1 + 0.04 * e)})` }} />}
        </div>
        <div style={{ position: "absolute", top: H * 0.27, [left ? "right" : "left"]: 90, width: W - w - 130, opacity: inn, transform: `translateX(${(1 - inn) * (left ? 60 : -60)}px)`, color: "#FFF8E6", fontFamily: "MapSerif, serif", textAlign: "left" }}>
          <div style={{ fontSize: W - w < 680 ? 72 : 84, fontWeight: 900, lineHeight: 1.06, WebkitTextStroke: "10px #0B2A33", paintOrder: "stroke fill" }}>{s.card.title}</div>
          <div style={{ height: 8, width: `${line * 60}%`, background: c, margin: "26px 0", borderRadius: 4 }} />
          {s.card.sub && <div style={{ fontSize: 46, lineHeight: 1.25, color: "#FFE9B8", WebkitTextStroke: "7px #0B2A33", paintOrder: "stroke fill" }}>{s.card.sub}</div>}
        </div>
      </div>
    );
  }
  const mask = land ? "none" : "linear-gradient(to bottom, transparent 0%, #000 14%, #000 86%, transparent 100%)";
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: W, height: H, opacity: op, overflow: "hidden", background: "#1b140c" }}>
      <Img src={staticFile(s.src)} style={{ position: "absolute", left: "-12%", top: "-6%", width: "124%", height: "112%", objectFit: "cover", filter: "blur(34px) brightness(0.55) saturate(1.1)", transform: `scale(${1.05 + 0.03 * e})` }} />
      <div style={{ position: "absolute", left: 0, top: (H - bandH) / 2, width: W, height: bandH, overflow: "hidden", WebkitMaskImage: mask, maskImage: mask }}>
        <Img src={staticFile(s.src)} style={img(s.src, 1)} />
        {mode === "parallax" && s.layers?.near && <Img src={staticFile(s.layers.near)} style={img(s.layers.near, nearGrow)} />}
        {s.smoke && (<>
          <Blob x={0.2} y={0.35} r={520} p={p} vx={0.12} vy={-0.2} a={0.5} c="rgba(25,25,25,0.85)" />
          <Blob x={0.55} y={0.3} r={620} p={Math.min(1, p * 1.1 + 0.1)} vx={0.1} vy={-0.22} a={0.45} c="rgba(35,35,35,0.8)" />
          <Blob x={0.85} y={0.45} r={480} p={Math.max(0, p - 0.1)} vx={0.08} vy={-0.18} a={0.4} c="rgba(20,20,20,0.8)" />
        </>)}
        {s.dust && (<>
          <Blob x={0.9} y={0.8} r={600} p={p} vx={-0.8} vy={-0.03} a={0.45} c="rgba(214,196,160,0.85)" />
          <Blob x={1.0} y={0.65} r={480} p={Math.min(1, p * 1.2)} vx={-0.9} vy={-0.04} a={0.4} c="rgba(226,208,170,0.8)" />
        </>)}
      </div>
      <div style={{ position: "absolute", inset: 0, boxShadow: "inset 0 0 220px 40px rgba(0,0,0,0.55)", pointerEvents: "none" }} />
    </div>
  );
};

export const FullScenes: React.FC<{ story: Story; t: number }> = ({ story, t }) => {
  const list = ((story as any).scenes ?? []) as FullSceneDef[];
  return <>{list.map((s, i) => (t < s.t0 || t > s.t1 ? null : <Scene key={"fs" + i} s={s} t={t} />))}</>;
};
