import React from "react";
import { Img, interpolate, staticFile } from "remotion";
import { H, W } from "./geo";
import type { Story } from "./types";

// Optional AI illustration "cards" (Cloudflare FLUX, see pipeline/hm_images*.py). Renders nothing when story.inserts is absent,
// so videos without it are byte-for-byte unchanged. The card sits over the map, below captions.
export const InsertImages: React.FC<{ story: Story; t: number }> = ({ story, t }) => {
  const list = story.inserts ?? [];
  return (
    <>
      {list.map((ins, i) => {
        if (t < ins.t0 || t > ins.t1) return null;
        const len = ins.t1 - ins.t0;
        const f = Math.min(0.4, len / 4);
        const op = interpolate(t, [ins.t0, ins.t0 + f, ins.t1 - f, ins.t1], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        const k = interpolate(t, [ins.t0, ins.t1], [ins.z0 ?? 1.25, ins.zoom ?? 1.42], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        const w = (ins.w ?? 0.76) * W, h = (ins.h ?? 0.40) * H;
        return (
          <div key={"ins" + i} style={{ position: "absolute", left: W / 2 - w / 2, top: (ins.y ?? 0.58) * H - h / 2, width: w, height: h, opacity: op,
            overflow: "hidden", borderRadius: 14, border: "10px solid #efe2bf", boxShadow: "0 18px 50px rgba(0,0,0,0.55)" }}>
            <Img src={staticFile(ins.src)} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: ins.pos ?? "50% 68%", transform: `scale(${k})`, transformOrigin: ins.pos ?? "50% 68%", filter: "brightness(1.18) contrast(1.06) saturate(1.05)" }} />
          </div>
        );
      })}
    </>
  );
};
