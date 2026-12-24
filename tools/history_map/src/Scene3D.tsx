import React from "react";
import { AbsoluteFill, interpolate, OffthreadVideo, Sequence, staticFile, useVideoConfig } from "remotion";
import type { CamState } from "./geo";
import { H, project, W, WORLD } from "./geo";
import type { Scene3DDef, Story } from "./types";

/* Selected 3D scenes (rule 2026-12-24): the map stays the main picture; a 3D scene is a separate FULL-SCREEN shot
 * of 3–8 s that starts and ends on the map. The map camera dives into the place (`at`), the shot dissolves in,
 * and afterwards the camera rises from the same place. Clips are made by scenes3d/render.mjs with HANDLE seconds of
 * extra footage on both sides, so the picture is already moving while it dissolves. */
export const HANDLE = 0.4;
const DIVE = 0.75, RISE = 1.0, K = 6;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
export const scenes3d = (story: Story): Scene3DDef[] => story.scenes3d ?? [];

/** Map camera while it dives into / rises from the place of a 3D scene. */
export const diveCam = (cam: CamState, story: Story, t: number): CamState => {
  for (const s of scenes3d(story)) {
    const a = t < (s.t0 + s.t1) / 2 ? interpolate(t, [s.t0 - DIVE, s.t0 + 0.15], [0, 1], clamp) : interpolate(t, [s.t1 - 0.15, s.t1 + RISE], [1, 0], clamp);
    if (a <= 0) continue;
    const k = Math.exp(Math.log(K) * a * a);
    const [x, y] = project(s.at);
    const w = (1 - 1 / k) / (1 - 1 / K); // the place slides to the centre exactly as fast as the zoom needs
    // the place may be drawn on another copy of the world: take the copy nearest to the camera
    const X = x + Math.round((cam.cx - x) / WORLD) * WORLD;
    return { ...cam, z: cam.z * k, cx: cam.cx + (X - cam.cx) * w, cy: cam.cy + (y - cam.cy) * w };
  }
  return cam;
};
/** 1 when the map is completely hidden by a 3D scene (no need to paint it). */
export const coveredBy3D = (story: Story, t: number) => scenes3d(story).some((s) => t > s.t0 + 0.2 && t < s.t1 - 0.2);
/** Overlays drawn on the map (titles, labels) step aside while the camera dives. */
export const mapInkOpacity = (story: Story, t: number) =>
  scenes3d(story).reduce((o, s) => Math.min(o, t < (s.t0 + s.t1) / 2 ? interpolate(t, [s.t0 - 0.35, s.t0], [1, 0], clamp) : interpolate(t, [s.t1 + 0.2, s.t1 + 0.7], [0, 1], clamp)), 1);

export const Scenes3D: React.FC<{ story: Story; t: number }> = ({ story, t }) => {
  const { fps } = useVideoConfig();
  return (
    <>
      {scenes3d(story).map((s) => {
        const a = s.t0 - HANDLE, b = s.t1 + HANDLE;
        if (t < a || t >= b) return null;
        const op = interpolate(t, [s.t0 - 0.25, s.t0 + 0.15, s.t1 - 0.15, s.t1 + 0.25], [0, 1, 1, 0], clamp);
        const zoom = interpolate(t, [a, s.t0 + 0.7], [0, 1], { ...clamp, easing: (x) => 1 - Math.pow(1 - x, 3) });
        const mist = Math.max(interpolate(t, [s.t0 - 0.35, s.t0, s.t0 + 0.45], [0, 0.5, 0], clamp), interpolate(t, [s.t1 - 0.35, s.t1, s.t1 + 0.45], [0, 0.5, 0], clamp));
        return (
          <React.Fragment key={s.id}>
            <Sequence from={Math.round(a * fps)} durationInFrames={Math.round((b - a) * fps)}>
              <AbsoluteFill style={{ opacity: op }}>
                <OffthreadVideo src={staticFile(`clips3d/${s.id}.mp4`)} muted style={{ width: W, height: H, objectFit: "cover", transform: `scale(${1.1 - 0.1 * zoom})` }} />
              </AbsoluteFill>
            </Sequence>
            {mist > 0 && <AbsoluteFill style={{ opacity: mist, background: "radial-gradient(circle at 50% 50%, rgba(238,240,232,.95), rgba(226,232,228,.55) 55%, rgba(210,222,224,.15))" }} />}
            {s.tag && t > s.t0 + 0.4 && t < s.t1 - 0.1 && <Tag tag={s.tag} a={interpolate(t, [s.t0 + 0.4, s.t0 + 0.8, s.t1 - 0.4, s.t1 - 0.1], [0, 1, 1, 0], clamp)} />}
          </React.Fragment>
        );
      })}
    </>
  );
};
const Tag: React.FC<{ tag: { title: string; sub?: string }; a: number }> = ({ tag, a }) => (
  <div style={{ position: "absolute", left: W * 0.055, top: H * 0.075, opacity: a, transform: `translateX(${(1 - a) * -30}px)`, borderLeft: "6px solid #E8B04A", paddingLeft: 22, fontFamily: "MapSerif, serif", color: "#FFF6E2", textShadow: "0 2px 12px rgba(0,0,0,.65), 0 1px 3px rgba(0,0,0,.8)" }}>
    <div style={{ fontWeight: 800, fontSize: 62, lineHeight: 1.1 }}>{tag.title}</div>
    {tag.sub && <div style={{ fontSize: 34, marginTop: 6, opacity: 0.92 }}>{tag.sub}</div>}
  </div>
);
