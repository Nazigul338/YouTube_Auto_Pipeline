import React from "react";
import { Img, interpolate, staticFile, Easing } from "remotion";
import { H, W } from "./geo";
import type { Story, Insert } from "./types";

// Archive-photo cards over the map. Legacy behaviour (no `mode`): fade + one slow zoom.
// Motion v2 (`mode`): kenburns | pan | parallax (depth layers bg/near, different speeds) | emerge (card grows out of a map point).
// Smoke / dust overlays give objects their own motion. Renders nothing when story.inserts is absent.
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = Easing.inOut(Easing.cubic);

const Blob: React.FC<{ x: number; y: number; r: number; p: number; vx: number; vy: number; a: number; c: string }> = ({ x, y, r, p, vx, vy, a, c }) => (
  <div style={{ position: "absolute", left: `${(x + vx * p) * 100}%`, top: `${(y + vy * p) * 100}%`, width: r, height: r, marginLeft: -r / 2, marginTop: -r / 2, borderRadius: "50%",
    background: `radial-gradient(circle, ${c} 0%, rgba(0,0,0,0) 68%)`, opacity: a * Math.sin(Math.PI * Math.min(1, Math.max(0, p))) , filter: "blur(10px)" }} />
);

const Card: React.FC<{ ins: Insert; t: number }> = ({ ins, t }) => {
  const len = ins.t1 - ins.t0;
  const p = Math.min(1, Math.max(0, (t - ins.t0) / len));
  const e = interpolate(p, [0, 1], [0, 1], { ...clamp, easing: ease });
  const f = Math.min(0.45, len / 4);
  let op = interpolate(t, [ins.t0, ins.t0 + f, ins.t1 - f, ins.t1], [0, 1, 1, 0], clamp);
  const w = (ins.w ?? 0.76) * W, h = (ins.h ?? 0.40) * H;
  let cx = W / 2, cy = (ins.y ?? 0.58) * H, sc = 1, rot = 0;
  const mode = ins.mode;
  if (mode === "emerge") {
    const q = interpolate(t, [ins.t0, ins.t0 + 0.9], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
    cx = interpolate(q, [0, 1], [(ins.fx ?? 0.5) * W, W / 2]); cy = interpolate(q, [0, 1], [(ins.fy ?? 0.35) * H, (ins.y ?? 0.58) * H]);
    sc = interpolate(q, [0, 1], [0.12, 1]); rot = interpolate(q, [0, 1], [-6, 0]);
    op = interpolate(t, [ins.t0, ins.t0 + 0.25, ins.t1 - f, ins.t1], [0, 1, 1, 0], clamp);
  }
  const amp = ins.amp ?? 1, dir = ins.dir ?? 1, pos = ins.pos ?? "50% 50%";
  // layer transforms
  let bgT = "", nearT = "", imgT = "";
  if (mode === "kenburns") imgT = `scale(${interpolate(e, [0, 1], [ins.z0 ?? 1.0, ins.zoom ?? 1.2])})`;
  else if (mode === "pan") imgT = `scale(${ins.zoom ?? 1.22}) translateX(${interpolate(e, [0, 1], [-4 * amp * dir, 4 * amp * dir])}%)`;
  else if (mode === "parallax") {
    // Background = the ORIGINAL picture (no inpainted holes). Foreground cut-out only grows/breathes around its own spot and never slides away,
    // so it always covers its own silhouette: depth feel without a grey hole.
    const s0 = ins.z0 ?? 1.04, s1 = ins.zoom ?? 1.12, bs = interpolate(e, [0, 1], [s0, s1]);
    const dx = interpolate(e, [0, 1], [0.6 * amp * dir, -0.6 * amp * dir]);
    bgT = `scale(${bs}) translateX(${dx}%)`;
    const grow = 1 + 0.045 * amp * e + (ins.sway ?? 0) * 0.008 * (1 + Math.sin(t * 3.0));
    nearT = `scale(${bs * grow}) translateX(${dx}%)`;
  } else if (mode === "emerge") imgT = `scale(${interpolate(e, [0, 1], [ins.z0 ?? 1.0, ins.zoom ?? 1.12])})`;
  else imgT = `scale(${interpolate(e, [0, 1], [ins.z0 ?? 1.25, ins.zoom ?? 1.42])})`;
  const imgStyle = (tr: string): React.CSSProperties => ({ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", objectPosition: pos, transform: tr, transformOrigin: pos,
    filter: "brightness(1.18) contrast(1.06) saturate(1.05)" });
  return (
    <div style={{ position: "absolute", left: cx - w / 2, top: cy - h / 2, width: w, height: h, opacity: op, transform: `scale(${sc}) rotate(${rot}deg)`,
      overflow: "hidden", borderRadius: 14, border: "10px solid #efe2bf", boxShadow: "0 18px 50px rgba(0,0,0,0.55)", background: "#efe2bf" }}>
      {mode === "parallax" && ins.layers ? (
        <>
          <Img src={staticFile(ins.src)} style={imgStyle(bgT)} />
          {ins.layers.near && <Img src={staticFile(ins.layers.near)} style={imgStyle(nearT)} />}
        </>
      ) : (
        <Img src={staticFile(ins.src)} style={imgStyle(imgT)} />
      )}
      {ins.smoke && (<>
        <Blob x={0.14} y={0.30} r={220} p={p} vx={0.10} vy={-0.18} a={0.55} c="rgba(25,25,25,0.85)" />
        <Blob x={0.26} y={0.22} r={260} p={Math.min(1, p * 1.1 + 0.1)} vx={0.14} vy={-0.2} a={0.5} c="rgba(35,35,35,0.8)" />
        <Blob x={0.06} y={0.40} r={190} p={Math.max(0, p - 0.1)} vx={0.08} vy={-0.15} a={0.45} c="rgba(20,20,20,0.8)" />
      </>)}
      {ins.dust && (<>
        <Blob x={0.85} y={0.78} r={260} p={p} vx={-0.45} vy={-0.03} a={0.5} c="rgba(214,196,160,0.85)" />
        <Blob x={0.95} y={0.66} r={200} p={Math.min(1, p * 1.2)} vx={-0.55} vy={-0.04} a={0.45} c="rgba(226,208,170,0.8)" />
        <Blob x={0.7} y={0.88} r={230} p={Math.max(0, p - 0.15)} vx={-0.4} vy={-0.02} a={0.4} c="rgba(205,188,150,0.8)" />
      </>)}
    </div>
  );
};

export const InsertImages: React.FC<{ story: Story; t: number }> = ({ story, t }) => {
  const list = story.inserts ?? [];
  return <>{list.map((ins, i) => (t < ins.t0 || t > ins.t1 ? null : <Card key={"ins" + i} ins={ins} t={t} />))}</>;
};
