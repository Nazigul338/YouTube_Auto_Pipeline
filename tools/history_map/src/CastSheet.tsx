import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { Chibi } from "./Chibi";
import { SERIF } from "./fonts";
import type { Story } from "./types";

/** Model sheet: every cast member front / right / left + a key expression. Approve before the storyboard. */
export const CastSheet: React.FC<{ story: Story }> = ({ story }) => {
  const frame = useCurrentFrame();
  const ids = Object.keys(story.cast);
  const rowH = 1920 / Math.max(3, ids.length);
  const s = Math.min(0.9, (rowH - 70) / 330);
  return (
    <AbsoluteFill style={{ background: "#efe6cf" }}>
      <svg width={1080} height={1920}>
        {ids.map((id, r) => (
          <g key={id} transform={`translate(0 ${r * rowH})`}>
            <rect width={1080} height={rowH} fill={r % 2 ? "#e6dcc0" : "#efe6cf"} />
            <text x={30} y={46} fontFamily={SERIF} fontWeight={800} fontSize={40} fill="#222">{story.cast[id].name}  ·  id: {id}</text>
            {(["front", "right", "left", "front"] as const).map((face, k) => (
              <g key={k} transform={`translate(${60 + k * 250} ${rowH - 14}) scale(${s}) translate(0 -318)`}>
                <Chibi costume={story.cast[id].costume} face={face} pose={k === 3 ? "cheer" : "idle"} expr={k === 3 ? "grin" : "smile"} frame={frame} />
              </g>
            ))}
          </g>
        ))}
      </svg>
    </AbsoluteFill>
  );
};
