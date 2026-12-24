import React from "react";
import { AbsoluteFill, interpolate, OffthreadVideo, Sequence, staticFile, useVideoConfig } from "remotion";
import type { Story } from "./types";
import { H, W } from "./geo";

// Full-screen pre-rendered animation clips (e.g. restyled Menin_montaj scenes). story.clips: [{src,t0,t1}]
export type ClipDef = { src: string; t0: number; t1: number; fade?: number };
export const ClipScenes: React.FC<{ story: Story; t: number }> = ({ story, t }) => {
  const { fps } = useVideoConfig();
  const clips: ClipDef[] = ((story as unknown) as { clips?: ClipDef[] }).clips ?? [];
  return (
    <>
      {clips.map((c, i) => {
        if (t < c.t0 || t >= c.t1) return null;
        const f = c.fade ?? 0.2;
        const op = interpolate(t, [c.t0, c.t0 + f, c.t1 - f, c.t1], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return (
          <Sequence key={i} from={Math.round(c.t0 * fps)} durationInFrames={Math.max(1, Math.round((c.t1 - c.t0) * fps))}>
            <AbsoluteFill style={{ opacity: op }}>
              <OffthreadVideo src={staticFile(c.src)} muted style={{ width: W, height: H }} />
            </AbsoluteFill>
          </Sequence>
        );
      })}
    </>
  );
};
