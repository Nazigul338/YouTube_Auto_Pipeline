import React from "react";
import { Img, staticFile } from "remotion";
import { H, W } from "./geo";
import type { Beat } from "./types";

const INK = "#161616";

type Env = NonNullable<Beat["env"]>;
const PAL: Record<Env, { sky: [string, string]; far: string; mid: string; ground: string; groundDark: string }> = {
  atacama: { sky: ["#7fb6e0", "#f3d9b0"], far: "#b98b6a", mid: "#c9925a", ground: "#d9ab72", groundDark: "#b8864e" },
  desert: { sky: ["#8fc7e8", "#f6dcaa"], far: "#e0b878", mid: "#d6a35c", ground: "#e8c27e", groundDark: "#c99a55" },
  field: { sky: ["#7fbde6", "#dff0f7"], far: "#8fb57a", mid: "#6e9e52", ground: "#86b45c", groundDark: "#628c3f" },
  beach: { sky: ["#6fb9e8", "#e4f4fb"], far: "#3d8fb0", mid: "#55a8c4", ground: "#eed9a4", groundDark: "#d4bb80" },
  sea: { sky: ["#6aa7d6", "#d7ecf6"], far: "#2f6f93", mid: "#3b82a8", ground: "#2f7aa0", groundDark: "#24607f" },
  snow: { sky: ["#a8c4dc", "#eef3f7"], far: "#c9d6e2", mid: "#dfe7ee", ground: "#f3f6f9", groundDark: "#cfdae4" },
  palace: { sky: ["#c99a5a", "#e8c98e"], far: "#b5864a", mid: "#a8743a", ground: "#7a1f24", groundDark: "#5c161a" },
  throne: { sky: ["#5c2a2a", "#8a4a3a"], far: "#6b3434", mid: "#7a3d3a", ground: "#7a1f24", groundDark: "#561418" },
  battlefield: { sky: ["#9a8f86", "#d9c7ad"], far: "#8a7d6a", mid: "#7a6a52", ground: "#8a7350", groundDark: "#6a573a" },
  city: { sky: ["#86bfe4", "#e8f2f6"], far: "#b9b2a2", mid: "#a79b86", ground: "#b8a88a", groundDark: "#968568" },
  forest: { sky: ["#7fb6d8", "#d8ecd8"], far: "#4d7a44", mid: "#3e6a36", ground: "#5c8a3c", groundDark: "#456c2c" },
  night: { sky: ["#0f1d3a", "#2b3f6b"], far: "#1d2c4f", mid: "#23365c", ground: "#2f3f5c", groundDark: "#202d45" },
  tent: { sky: ["#c9ad7a", "#e8d2a2"], far: "#b8975e", mid: "#a8874e", ground: "#8a6a3e", groundDark: "#6e532e" },
};

/** Ground-level diorama (Mode B). Layers drift at different speeds for parallax. */
export const SceneBg: React.FC<{ env: Env; t: number; bgImage?: string }> = ({ env, t, bgImage }) => {
  const p = PAL[env];
  const groundY = H * 0.66;
  const far = -t * 6;
  const mid = -t * 14;
  if (bgImage) {
    return (
      <div style={{ position: "absolute", inset: 0, overflow: "hidden" }}>
        <Img src={staticFile(bgImage)} style={{ width: "100%", height: "100%", objectFit: "cover", filter: "blur(3px) saturate(1.05)", transform: `scale(${1.08 + t * 0.006})` }} />
      </div>
    );
  }
  const interior = env === "palace" || env === "throne" || env === "tent";
  return (
    <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={p.sky[0]} />
          <stop offset="1" stopColor={p.sky[1]} />
        </linearGradient>
        <linearGradient id="grd" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={p.ground} />
          <stop offset="1" stopColor={p.groundDark} />
        </linearGradient>
        <filter id="soft">
          <feGaussianBlur stdDeviation={3} />
        </filter>
      </defs>
      <rect width={W} height={H} fill="url(#sky)" />
      {env === "night" &&
        Array.from({ length: 40 }).map((_, i) => <circle key={i} cx={(i * 263) % W} cy={(i * 137) % (H * 0.5)} r={2 + (i % 3)} fill="#fff" opacity={0.5 + 0.5 * Math.sin(t * 2 + i)} />)}
      {!interior && <circle cx={W * 0.78} cy={H * 0.16} r={env === "night" ? 60 : 80} fill={env === "night" ? "#f4f1d0" : "#fff6c8"} opacity={0.9} />}

      {interior ? (
        <g filter="url(#soft)">
          <rect x={0} y={0} width={W} height={groundY} fill={p.far} />
          {[0, 1, 2, 3, 4].map((i) => (
            <g key={i} transform={`translate(${((i * 280 + far) % (W + 280)) - 140} 0)`}>
              <rect x={-40} y={H * 0.08} width={80} height={groundY - H * 0.08} fill={p.mid} stroke="#00000033" strokeWidth={4} />
              <rect x={-56} y={H * 0.06} width={112} height={30} fill={p.mid} />
            </g>
          ))}
          {env !== "tent" && <path d={`M ${W * 0.2} 0 Q ${W * 0.5} ${H * 0.18} ${W * 0.8} 0`} fill="#c62828" opacity={0.6} />}
          {env === "throne" && (
            <g transform={`translate(${W / 2} ${groundY})`} stroke={INK} strokeWidth={6}>
              <rect x={-110} y={-420} width={220} height={420} rx={20} fill="#b8862c" />
              <rect x={-80} y={-380} width={160} height={260} rx={14} fill="#9b1c1c" />
            </g>
          )}
        </g>
      ) : (
        <g filter="url(#soft)">
          {env === "sea" || env === "beach" ? (
            <rect x={0} y={H * 0.5} width={W} height={H * 0.2} fill={p.far} />
          ) : (
            <path d={`M ${far % 400 - 400} ${H * 0.52} ${Array.from({ length: 8 }).map((_, i) => `Q ${far % 400 - 400 + i * 300 + 150} ${H * (0.4 + (i % 2) * 0.05)} ${far % 400 - 400 + (i + 1) * 300} ${H * 0.52}`).join(" ")} L ${W + 400} ${H} L -400 ${H} Z`} fill={p.far} />
          )}
          {env === "atacama" && (
            <g>
              <path d={`M ${W * 0.5 + far} ${H * 0.54} L ${W * 0.7 + far} ${H * 0.3} L ${W * 0.92 + far} ${H * 0.54} Z`} fill="#9c7258" />
              <path d={`M ${W * 0.64 + far} ${H * 0.37} L ${W * 0.7 + far} ${H * 0.3} L ${W * 0.76 + far} ${H * 0.37} L ${W * 0.72 + far} ${H * 0.355} L ${W * 0.7 + far} ${H * 0.37} L ${W * 0.67 + far} ${H * 0.355} Z`} fill="#f4f1e8" />
            </g>
          )}
          {env === "desert" && <path d={`M ${W * 0.62 + far} ${H * 0.54} L ${W * 0.74 + far} ${H * 0.4} L ${W * 0.86 + far} ${H * 0.54} Z`} fill="#c9a060" />}
          {env === "city" &&
            [0, 1, 2, 3, 4, 5, 6].map((i) => (
              <rect key={i} x={i * 170 + (mid % 170)} y={H * (0.36 + (i % 3) * 0.04)} width={130} height={H * 0.3} fill={p.mid} stroke="#00000022" strokeWidth={4} />
            ))}
          {(env === "forest" || env === "field") &&
            [0, 1, 2, 3, 4, 5].map((i) => (
              <g key={i} transform={`translate(${((i * 230 + mid) % (W + 230)) - 100} ${H * 0.6})`}>
                <rect x={-10} y={-60} width={20} height={60} fill="#5b3a1e" />
                <circle cx={0} cy={-100} r={env === "forest" ? 80 : 56} fill={p.mid} />
              </g>
            ))}
          {env === "battlefield" && [0, 1, 2].map((i) => <circle key={i} cx={W * (0.2 + i * 0.3) + far} cy={H * 0.48} r={120} fill="#6e6458" opacity={0.45} />)}
        </g>
      )}

      {/* foreground ground plane */}
      <path d={`M 0 ${groundY} Q ${W / 2} ${groundY - 30} ${W} ${groundY} L ${W} ${H} L 0 ${H} Z`} fill="url(#grd)" />
      {env === "sea" &&
        [0, 1, 2, 3].map((i) => (
          <path key={i} d={`M -100 ${groundY + 60 + i * 90} ${Array.from({ length: 10 }).map(() => `q 60 ${-24} 120 0`).join(" ")}`} transform={`translate(${((t * 40 + i * 50) % 120) - 120} 0)`} fill="none" stroke="#fff" strokeOpacity={0.35} strokeWidth={6} />
        ))}
      {env === "beach" && <path d={`M 0 ${groundY - 6} Q ${W * 0.3} ${groundY + 14 + Math.sin(t * 2) * 8} ${W} ${groundY - 4}`} fill="none" stroke="#fff" strokeOpacity={0.7} strokeWidth={10} />}
      {(env === "palace" || env === "throne") && <rect x={W * 0.32} y={groundY} width={W * 0.36} height={H - groundY} fill="#a8262c" opacity={0.8} />}
    </svg>
  );
};
