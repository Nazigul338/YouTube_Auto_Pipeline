import React from "react";
import { staticFile } from "remotion";
import type { Costume, Expr, HoldItem, Pose } from "./types";

// Chibi peg-doll: legless bell/pawn body, big round head (≈1:2 head:body), two black dot eyes,
// no nose, simple line mouth, thin black stick arms with white cartoon gloves.
// Local canvas 240 x 330, feet (base) at (120, 318). Everything a character holds sits IN the glove.

const INK = "#161616";
const OUT = 5;

type ArmSet = { l: [number, number]; r: [number, number]; lElbow?: [number, number]; rElbow?: [number, number] };
const SH_L: [number, number] = [86, 196];
const SH_R: [number, number] = [154, 196];

const ARMS: Record<Pose, ArmSet> = {
  idle: { l: [66, 262], r: [174, 262] },
  wave: { l: [66, 262], r: [204, 128], rElbow: [196, 178] },
  point: { l: [70, 258], r: [230, 186], rElbow: [196, 196] },
  cheer: { l: [44, 120], r: [196, 120], lElbow: [56, 170], rElbow: [184, 170] },
  shock: { l: [78, 128], r: [162, 128], lElbow: [58, 178], rElbow: [182, 178] },
  hold: { l: [70, 258], r: [196, 222], rElbow: [184, 232] },
  fight: { l: [62, 240], r: [206, 142], rElbow: [198, 190] },
  sad: { l: [100, 272], r: [140, 272] },
  shrug: { l: [40, 168], r: [200, 168], lElbow: [58, 210], rElbow: [182, 210] },
  think: { l: [70, 258], r: [146, 152], rElbow: [190, 210] },
  give: { l: [70, 258], r: [222, 214], rElbow: [190, 214] },
};

const Hat: React.FC<{ c: Costume }> = ({ c }) => {
  const col = c.hatColor ?? "#1b1b1b";
  const plume = c.plume ?? "#c62828";
  switch (c.hat) {
    case "mongol": {
      // conical felt hat with a thick fur brim and a red knot on top (13th-c. Mongol loovuuz style)
      const trim = c.hatTrim ?? "#7a5230";
      return (
        <g>
          <path d="M 62 72 Q 66 14 120 2 Q 174 14 178 72 Z" fill={col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 92 40 Q 120 28 148 40" fill="none" stroke="#000" strokeOpacity={0.18} strokeWidth={6} />
          <path d="M 46 78 Q 120 44 194 78 Q 198 94 190 102 Q 120 76 50 102 Q 42 94 46 78 Z" fill={trim} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 64 84 L 70 92 M 90 76 L 94 86 M 120 72 L 120 82 M 150 76 L 146 86 M 176 84 L 170 92" stroke={INK} strokeOpacity={0.35} strokeWidth={3} strokeLinecap="round" />
          <circle cx={120} cy={0} r={11} fill={plume} stroke={INK} strokeWidth={4} />
          <path d="M 124 8 Q 136 22 132 36" fill="none" stroke={plume} strokeWidth={6} strokeLinecap="round" />
        </g>
      );
    }
    case "kalpak": {
      // Kyrgyz ak kalpak: tall white felt hat with a black turned-up brim split at the front, tassel on top
      const brim = c.hatTrim ?? "#151515";
      return (
        <g>
          <path d="M 66 70 Q 70 4 120 -22 Q 170 4 174 70 Z" fill={col === "#1b1b1b" ? "#F4F1E8" : col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 120 -18 L 120 66 M 96 6 Q 104 40 100 68 M 144 6 Q 136 40 140 68" fill="none" stroke={INK} strokeOpacity={0.28} strokeWidth={3.5} />
          <path d="M 58 72 Q 62 50 112 56 L 106 76 Q 78 70 58 72 Z" fill={brim} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          <path d="M 182 72 Q 178 50 128 56 L 134 76 Q 162 70 182 72 Z" fill={brim} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          <path d="M 120 -22 Q 132 -34 128 -44" fill="none" stroke={plume} strokeWidth={6} strokeLinecap="round" />
        </g>
      );
    }
    case "doppi": {
      // Uzbek doppi skullcap: low square-ish black cap with white pepper-pod pattern
      return (
        <g>
          <path d="M 62 64 L 70 14 Q 120 0 170 14 L 178 64 Q 120 54 62 64 Z" fill={col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 120 6 L 120 58" stroke="#fff" strokeOpacity={0.5} strokeWidth={3} />
          {[86, 154].map((x) => (
            <path key={x} d={`M ${x} 22 q 12 10 0 26 q -12 -10 0 -26 Z`} fill="none" stroke="#F4F1E8" strokeWidth={4} />
          ))}
          <path d="M 64 60 Q 120 50 176 60" fill="none" stroke="#F4F1E8" strokeWidth={4} />
        </g>
      );
    }
    case "bicorne":
      return (
        <g>
          <path d="M 22 66 Q 120 -18 218 66 Q 170 44 120 46 Q 70 44 22 66 Z" fill={col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 30 62 Q 120 52 210 62" fill="none" stroke="#d4a72c" strokeWidth={6} />
          <circle cx={120} cy={30} r={11} fill={c.hatTrim ?? "#1f4fbf"} stroke="#fff" strokeWidth={5} />
          <circle cx={120} cy={30} r={4} fill={c.plume ?? "#d62828"} />
        </g>
      );
    case "tricorne":
      return (
        <g>
          <path d="M 34 60 Q 60 6 120 10 Q 180 6 206 60 Q 160 40 120 52 Q 80 40 34 60 Z" fill={col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 40 58 Q 80 40 120 52 Q 160 40 200 58" fill="none" stroke="#d4a72c" strokeWidth={5} />
        </g>
      );
    case "crown":
      return (
        <g>
          <path d="M 64 56 L 60 6 L 88 30 L 120 0 L 152 30 L 180 6 L 176 56 Z" fill="#F2C230" stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <circle cx={120} cy={40} r={8} fill="#c62828" stroke={INK} strokeWidth={3} />
          <circle cx={86} cy={44} r={6} fill="#1f4fbf" stroke={INK} strokeWidth={3} />
          <circle cx={154} cy={44} r={6} fill="#2e8b3a" stroke={INK} strokeWidth={3} />
        </g>
      );
    case "tophat":
      return (
        <g>
          <rect x={72} y={-30} width={96} height={86} rx={6} fill={col} stroke={INK} strokeWidth={OUT} />
          <rect x={72} y={30} width={96} height={14} fill="#7a1c1c" />
          <ellipse cx={120} cy={58} rx={72} ry={12} fill={col} stroke={INK} strokeWidth={OUT} />
        </g>
      );
    case "shako":
      return (
        <g>
          <path d="M 76 60 L 82 -6 L 158 -6 L 164 60 Z" fill={col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 70 62 Q 120 78 170 62 L 168 54 Q 120 66 72 54 Z" fill="#111" stroke={INK} strokeWidth={3} />
          <path d="M 82 4 L 158 4" stroke="#d4a72c" strokeWidth={6} />
          <ellipse cx={120} cy={-26} rx={11} ry={22} fill={plume} stroke={INK} strokeWidth={3} />
          <circle cx={120} cy={28} r={9} fill="#d4a72c" stroke={INK} strokeWidth={3} />
        </g>
      );
    case "turban":
      return (
        <g>
          <path d="M 52 70 Q 44 8 120 2 Q 196 8 188 70 Q 120 50 52 70 Z" fill={col === "#1b1b1b" ? "#f4f1e8" : col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 60 52 Q 120 24 180 52 M 64 34 Q 120 10 176 34" fill="none" stroke={INK} strokeOpacity={0.35} strokeWidth={4} />
          <circle cx={120} cy={40} r={10} fill="#c62828" stroke="#F2C230" strokeWidth={4} />
          <path d="M 120 30 Q 110 0 132 -12" fill="none" stroke={plume} strokeWidth={7} strokeLinecap="round" />
        </g>
      );
    case "roman":
      return (
        <g>
          <path d="M 52 74 Q 50 6 120 4 Q 190 6 188 74 L 170 74 Q 166 36 120 34 Q 74 36 70 74 Z" fill="#D9A93A" stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 70 16 Q 120 -44 170 16 Q 120 -6 70 16 Z" fill={plume} stroke={INK} strokeWidth={4} />
        </g>
      );
    case "fez":
      return (
        <g>
          <path d="M 82 54 L 90 0 L 150 0 L 158 54 Z" fill={col === "#1b1b1b" ? "#b81d24" : col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 120 0 Q 150 10 152 44" fill="none" stroke="#111" strokeWidth={4} />
        </g>
      );
    case "pickelhaube":
      return (
        <g>
          <path d="M 56 66 Q 56 10 120 8 Q 184 10 184 66 Z" fill={col} stroke={INK} strokeWidth={OUT} />
          <path d="M 112 10 L 120 -34 L 128 10 Z" fill="#d4a72c" stroke={INK} strokeWidth={3} />
          <circle cx={120} cy={40} r={10} fill="#d4a72c" stroke={INK} strokeWidth={3} />
        </g>
      );
    case "kepi":
      return (
        <g>
          <path d="M 70 62 L 78 10 L 162 10 L 170 62 Z" fill={col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 60 64 Q 120 84 180 64 L 172 56 L 68 56 Z" fill="#111" />
        </g>
      );
    case "viking":
      return (
        <g>
          <path d="M 56 70 Q 56 10 120 8 Q 184 10 184 70 Z" fill="#9aa3ad" stroke={INK} strokeWidth={OUT} />
          <path d="M 58 46 Q 20 30 26 -10 Q 46 30 72 34" fill="#f1ead6" stroke={INK} strokeWidth={4} />
          <path d="M 182 46 Q 220 30 214 -10 Q 194 30 168 34" fill="#f1ead6" stroke={INK} strokeWidth={4} />
          <path d="M 120 10 L 120 70" stroke={INK} strokeWidth={4} />
        </g>
      );
    case "mitre": {
      // bishop's / papal mitre: tall split white cap with gold bands and a cross
      const band = c.hatTrim ?? "#D9A93A";
      return (
        <g>
          <path d="M 74 66 L 70 6 Q 96 -30 118 -44 L 120 -40 L 122 -44 Q 144 -30 170 6 L 166 66 Z" fill={col === "#1b1b1b" ? "#F4F1E8" : col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 120 -40 L 120 66" stroke={band} strokeWidth={10} />
          <path d="M 74 56 L 166 56" stroke={band} strokeWidth={10} />
          <path d="M 120 -8 L 120 22 M 106 4 L 134 4" stroke="#C62828" strokeWidth={6} strokeLinecap="round" />
        </g>
      );
    }
    case "brimhat":
      // wide-brim felt hat (settler / prospector)
      return (
        <g>
          <path d="M 76 60 Q 74 8 120 6 Q 166 8 164 60 Z" fill={col} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
          <path d="M 120 10 Q 112 26 120 40" fill="none" stroke={INK} strokeOpacity={0.3} strokeWidth={4} />
          <rect x={76} y={44} width={88} height={12} fill={c.hatTrim ?? "#2a1d12"} />
          <ellipse cx={120} cy={62} rx={92} ry={14} fill={col} stroke={INK} strokeWidth={OUT} />
        </g>
      );
    case "cap":
      return (
        <g>
          <path d="M 60 62 Q 60 16 120 14 Q 180 16 180 62 Z" fill={col} stroke={INK} strokeWidth={OUT} />
          <path d="M 120 60 L 200 64 Q 198 76 120 72 Z" fill={col} stroke={INK} strokeWidth={4} />
        </g>
      );
    case "laurel":
      return (
        <g fill="#4f8a2b" stroke={INK} strokeWidth={3}>
          {Array.from({ length: 7 }).map((_, i) => (
            <ellipse key={i} cx={70 + i * 17} cy={52 - Math.sin((i / 6) * Math.PI) * 18} rx={10} ry={6} transform={`rotate(${-40 + i * 13} ${70 + i * 17} ${52 - Math.sin((i / 6) * Math.PI) * 18})`} />
          ))}
        </g>
      );
    case "headscarf":
      return <path d="M 50 110 Q 40 20 120 16 Q 200 20 190 110 Q 186 60 120 52 Q 54 60 50 110 Z" fill={col === "#1b1b1b" ? "#7b4a9a" : col} stroke={INK} strokeWidth={OUT} />;
    case "pith":
      return (
        <g>
          <ellipse cx={120} cy={60} rx={86} ry={14} fill="#e8dcb4" stroke={INK} strokeWidth={OUT} />
          <path d="M 66 60 Q 66 8 120 6 Q 174 8 174 60 Z" fill="#e8dcb4" stroke={INK} strokeWidth={OUT} />
        </g>
      );
    default:
      return null;
  }
};

const Hair: React.FC<{ c: Costume; back?: boolean }> = ({ c, back }) => {
  const col = c.hairColor ?? "#3a2717";
  if (c.hat === "wig" || c.hair === "wig") {
    // powdered wig with side curls
    const w = c.hairColor ?? "#f3f0ea";
    return back ? (
      <path d="M 60 150 Q 34 100 62 54 Q 120 10 178 54 Q 206 100 180 150 Z" fill={w} stroke={INK} strokeWidth={OUT} />
    ) : (
      <g fill={w} stroke={INK} strokeWidth={4}>
        <ellipse cx={58} cy={118} rx={16} ry={13} />
        <ellipse cx={182} cy={118} rx={16} ry={13} />
        <path d="M 66 70 Q 120 30 174 70 Q 150 52 120 56 Q 90 52 66 70 Z" />
      </g>
    );
  }
  if (back) {
    if (c.hair === "long") return <path d="M 58 168 Q 40 90 70 50 Q 120 22 170 50 Q 200 90 182 168 Z" fill={col} stroke={INK} strokeWidth={OUT} />;
    if (c.hair === "bun") return <circle cx={120} cy={30} r={24} fill={col} stroke={INK} strokeWidth={OUT} />;
    if (c.hair === "braids")
      // looped braids behind the ears (13th-c. Mongol men's hairstyle)
      return (
        <g fill="none" stroke={INK} strokeWidth={OUT}>
          <path d="M 64 104 Q 30 120 44 154 Q 62 170 70 140" fill={col} />
          <path d="M 176 104 Q 210 120 196 154 Q 178 170 170 140" fill={col} />
        </g>
      );
    return null;
  }
  if (c.hair === "none" || !c.hair || c.hair === "braids") return null;
  if (c.hair === "curly")
    return (
      <g fill={col} stroke={INK} strokeWidth={3}>
        {[70, 92, 116, 140, 164, 82, 152].map((x, i) => (
          <circle key={i} cx={x} cy={i > 4 ? 66 : 54 - Math.sin(((x - 70) / 94) * Math.PI) * 12} r={17} />
        ))}
      </g>
    );
  return <path d="M 60 96 Q 56 40 120 36 Q 184 40 180 96 Q 170 66 140 62 Q 120 74 96 62 Q 70 66 60 96 Z" fill={col} stroke={INK} strokeWidth={4} />;
};

const Mouth: React.FC<{ e: Expr; dx: number }> = ({ e, dx }) => {
  const cx = 120 + dx;
  switch (e) {
    case "grin":
      return <path d={`M ${cx - 20} 128 Q ${cx} 150 ${cx + 20} 128 Z`} fill="#5a1414" stroke={INK} strokeWidth={4} strokeLinejoin="round" />;
    case "open":
      return <ellipse cx={cx} cy={134} rx={9} ry={11} fill="#5a1414" stroke={INK} strokeWidth={4} />;
    case "shock":
      return <ellipse cx={cx} cy={138} rx={13} ry={18} fill="#3a0d0d" stroke={INK} strokeWidth={4} />;
    case "jawdrop":
      // OverSimplified-style gag: the jaw drops way down the body
      return <rect x={cx - 15} y={124} width={30} height={120} rx={15} fill="#3a0d0d" stroke={INK} strokeWidth={4} />;
    case "sad":
    case "worried":
      return <path d={`M ${cx - 16} 140 Q ${cx} 128 ${cx + 16} 140`} fill="none" stroke={INK} strokeWidth={5} strokeLinecap="round" />;
    case "angry":
      return <path d={`M ${cx - 16} 140 Q ${cx} 130 ${cx + 16} 140`} fill="none" stroke={INK} strokeWidth={6} strokeLinecap="round" />;
    case "dead":
      return <path d={`M ${cx - 14} 136 L ${cx + 14} 136`} stroke={INK} strokeWidth={5} strokeLinecap="round" />;
    case "smug":
      return <path d={`M ${cx - 16} 132 Q ${cx + 4} 142 ${cx + 20} 126`} fill="none" stroke={INK} strokeWidth={5} strokeLinecap="round" />;
    default:
      return <path d={`M ${cx - 16} 130 Q ${cx} 142 ${cx + 16} 130`} fill="none" stroke={INK} strokeWidth={5} strokeLinecap="round" />;
  }
};

export const HeldItem: React.FC<{ item: HoldItem; flag?: string }> = ({ item, flag }) => {
  // drawn with the grip at (0,0), pointing up/forward
  switch (item) {
    case "sword":
      return (
        <g>
          {/* slightly curved sabre */}
          <path d="M -5 -12 Q -10 -70 2 -124 Q 6 -70 5 -12 Z" fill="#dfe6ee" stroke={INK} strokeWidth={3} strokeLinejoin="round" />
          <rect x={-20} y={-14} width={40} height={8} rx={3} fill="#d4a72c" stroke={INK} strokeWidth={3} />
          <rect x={-4} y={-6} width={8} height={20} fill="#5b3a1e" stroke={INK} strokeWidth={2} />
        </g>
      );
    case "bow":
      return (
        <g>
          <path d="M 0 -70 Q 34 -40 10 0 Q 34 40 0 70" fill="none" stroke="#7a4e2a" strokeWidth={8} strokeLinecap="round" />
          <path d="M 0 -70 L 0 70" stroke="#e8e0c8" strokeWidth={2} />
        </g>
      );
    case "whiteflag":
      return (
        <g>
          <rect x={-4} y={-150} width={8} height={170} fill="#7a5230" stroke={INK} strokeWidth={3} />
          <path d="M 4 -150 Q 44 -160 84 -146 Q 70 -126 84 -104 Q 44 -116 4 -108 Z" fill="#fff" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
        </g>
      );
    case "dagger":
      return (
        <g>
          <path d="M -4 -8 L -3 -52 L 0 -60 L 3 -52 L 4 -8 Z" fill="#dfe6ee" stroke={INK} strokeWidth={3} />
          <rect x={-12} y={-10} width={24} height={6} fill="#d4a72c" stroke={INK} strokeWidth={2} />
        </g>
      );
    case "musket":
      return (
        <g transform="rotate(-8) translate(0 40)">
          <rect x={-5} y={-130} width={10} height={160} rx={3} fill="#6b4423" stroke={INK} strokeWidth={3} />
          <rect x={-3} y={-150} width={6} height={30} fill="#aab4bf" stroke={INK} strokeWidth={2} />
        </g>
      );
    case "spear":
      return (
        <g>
          <rect x={-4} y={-150} width={8} height={190} fill="#7a5230" stroke={INK} strokeWidth={3} />
          <path d="M -12 -146 L 0 -186 L 12 -146 Z" fill="#cfd6de" stroke={INK} strokeWidth={3} />
        </g>
      );
    case "flag":
      return (
        <g>
          <rect x={-4} y={-150} width={8} height={170} fill="#7a5230" stroke={INK} strokeWidth={3} />
          <g transform="translate(4 -150)">
            <rect width={80} height={56} fill="#fff" stroke={INK} strokeWidth={4} />
            {flag && <image href={staticFile(`flags/${flag}.svg`)} width={80} height={56} preserveAspectRatio="none" />}
          </g>
        </g>
      );
    case "scroll":
    case "letter":
    case "map":
      return (
        <g>
          <rect x={-30} y={-46} width={60} height={50} rx={4} fill={item === "map" ? "#d8c79a" : "#f4ead0"} stroke={INK} strokeWidth={4} />
          <path d="M -20 -32 L 20 -32 M -20 -20 L 16 -20 M -20 -8 L 10 -8" stroke={INK} strokeOpacity={0.5} strokeWidth={3} />
        </g>
      );
    case "moneybag":
      return (
        <g>
          <path d="M -26 0 Q -34 -40 -10 -50 L -14 -62 L 14 -62 L 10 -50 Q 34 -40 26 0 Z" fill="#c9a25a" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          <text y={-12} textAnchor="middle" fontSize={26} fontWeight={900} fill="#2d6a1f" fontFamily="sans-serif">$</text>
        </g>
      );
    case "briefcase":
      return (
        <g>
          <rect x={-34} y={-10} width={68} height={48} rx={6} fill="#b9c2cc" stroke={INK} strokeWidth={4} />
          <path d="M -12 -10 L -12 -20 L 12 -20 L 12 -10" fill="none" stroke={INK} strokeWidth={4} />
        </g>
      );
    case "baguette":
      return <rect x={-9} y={-118} width={18} height={130} rx={9} fill="#d99a4e" stroke={INK} strokeWidth={4} />;
    case "crown":
      return <path d="M -26 0 L -28 -36 L -12 -20 L 0 -42 L 12 -20 L 28 -36 L 26 0 Z" fill="#F2C230" stroke={INK} strokeWidth={4} strokeLinejoin="round" />;
    case "goblet":
      return <path d="M -16 -50 L 16 -50 Q 14 -24 3 -20 L 3 -4 L 12 0 L -12 0 L -3 -4 L -3 -20 Q -14 -24 -16 -50 Z" fill="#d4a72c" stroke={INK} strokeWidth={4} />;
    case "torch":
      return (
        <g>
          <rect x={-5} y={-70} width={10} height={80} fill="#6b4423" stroke={INK} strokeWidth={3} />
          <path d="M 0 -116 Q 22 -88 10 -70 L -10 -70 Q -22 -88 0 -116 Z" fill="#ff9f1c" stroke={INK} strokeWidth={3} />
        </g>
      );
    case "pointer":
      return <rect x={-3} y={-120} width={6} height={130} fill="#7a5230" stroke={INK} strokeWidth={2} transform="rotate(60)" />;
    case "nugget":
      // raw gold nugget with sparkle
      return (
        <g>
          <path d="M -20 -10 L -14 -30 L 2 -36 L 18 -26 L 22 -8 L 6 2 L -12 0 Z" fill="#F2C230" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          <path d="M -8 -24 L 4 -28" stroke="#fff6c8" strokeWidth={4} strokeLinecap="round" />
          <path d="M 26 -40 l 4 -10 l 4 10 l 10 4 l -10 4 l -4 10 l -4 -10 l -10 -4 Z" fill="#fff6c8" stroke={INK} strokeWidth={2} />
        </g>
      );
    case "coin":
      return (
        <g>
          <circle cx={0} cy={-16} r={18} fill="#F2C230" stroke={INK} strokeWidth={4} />
          <text y={-8} textAnchor="middle" fontSize={22} fontWeight={900} fill="#8a6410" fontFamily="sans-serif">$</text>
        </g>
      );
    default:
      return null;
  }
};

export type ChibiProps = {
  costume: Costume;
  pose?: Pose;
  expr?: Expr;
  face?: "left" | "right" | "front";
  hold?: HoldItem;
  holdFlag?: string;
  tint?: string;
  frame: number;
  wave?: number; // 0..1 phase for waving/idle
};

export const Chibi: React.FC<ChibiProps> = ({ costume: c, pose = "idle", expr = "smile", face = "right", hold = "none", holdFlag, tint, frame }) => {
  const dx = face === "front" ? 0 : 10; // eyes look toward the facing side (body is mirrored for "left")
  const skin = tint ?? c.skin ?? "#F3CFA8";
  const arms = ARMS[pose];
  const wig = pose === "wave" ? Math.sin(frame * 0.5) * 10 : 0;
  const r: [number, number] = [arms.r[0] + (pose === "wave" ? wig : 0), arms.r[1]];
  const arm = (sh: [number, number], hand: [number, number], el?: [number, number]) => (
    <path d={el ? `M ${sh[0]} ${sh[1]} Q ${el[0]} ${el[1]} ${hand[0]} ${hand[1]}` : `M ${sh[0]} ${sh[1]} L ${hand[0]} ${hand[1]}`} fill="none" stroke={INK} strokeWidth={7} strokeLinecap="round" />
  );
  const glove = (p: [number, number]) => <circle cx={p[0]} cy={p[1]} r={13} fill="#fff" stroke={INK} strokeWidth={4} />;
  const eyeY = 104;
  const dead = expr === "dead";
  const itemAngle = pose === "point" || pose === "give" ? 60 : pose === "fight" ? 18 : 0;

  return (
    <g transform={face === "left" ? "translate(240 0) scale(-1 1)" : undefined}>
      <ellipse cx={120} cy={318} rx={74} ry={13} fill="#000" opacity={0.28} />
      <Hair c={c} back />
      {/* body */}
      <path d="M 52 312 Q 46 226 84 176 Q 100 158 120 158 Q 140 158 156 176 Q 194 226 188 312 Z" fill={c.coat} stroke={INK} strokeWidth={OUT} strokeLinejoin="round" />
      <path d="M 60 300 Q 120 318 180 300" fill="none" stroke="#000" strokeOpacity={0.18} strokeWidth={10} />
      {c.vest && <path d="M 106 166 L 134 166 L 146 310 L 94 310 Z" fill={c.vest} stroke={INK} strokeWidth={3} />}
      {c.vest && [200, 228, 256].map((y) => <circle key={y} cx={120} cy={y} r={4} fill="#d4a72c" stroke={INK} strokeWidth={1.5} />)}
      {c.collar === "deel" && (
        // wrap-over deel lapel: a coloured band from the neck down the right side
        <path d="M 100 164 Q 128 166 150 196 Q 162 214 160 312" fill="none" stroke={c.trim ?? "#d4a72c"} strokeWidth={14} strokeLinecap="round" />
      )}
      {c.collar === "deel" && <path d="M 100 164 Q 128 166 150 196 Q 162 214 160 312" fill="none" stroke={INK} strokeWidth={3} transform="translate(-8 0)" />}
      {c.belt && <rect x={56} y={250} width={128} height={14} fill={c.belt} stroke={INK} strokeWidth={3} />}
      {c.sash && <path d="M 86 180 L 104 172 L 176 288 L 160 300 Z" fill={c.sash} stroke={INK} strokeWidth={3} />}
      {c.epaulets && (
        <g fill="#E0B23A" stroke={INK} strokeWidth={3}>
          <ellipse cx={84} cy={186} rx={20} ry={9} />
          <ellipse cx={156} cy={186} rx={20} ry={9} />
        </g>
      )}
      {c.collar === "cravat" && <path d="M 104 160 L 136 160 L 120 196 Z" fill="#fff" stroke={INK} strokeWidth={3} />}
      {c.collar === "ruff" && <ellipse cx={120} cy={162} rx={46} ry={12} fill="#fff" stroke={INK} strokeWidth={3} />}
      {c.collar === "tie" && <path d="M 114 162 L 126 162 L 130 210 L 120 222 L 110 210 Z" fill="#9b1c1c" stroke={INK} strokeWidth={3} />}
      {/* left arm behind */}
      {arm(SH_L, arms.l, arms.lElbow)}
      {glove(arms.l)}
      {/* head */}
      <circle cx={120} cy={100} r={64} fill={skin} stroke={INK} strokeWidth={OUT} />
      <ellipse cx={96 + dx} cy={122} rx={11} ry={7} fill="#ff8a8a" opacity={0.35} />
      <ellipse cx={146 + dx} cy={122} rx={11} ry={7} fill="#ff8a8a" opacity={0.35} />
      <Hair c={c} />
      {c.beard && c.beard !== "none" && (
        <g fill={c.beardColor ?? c.hairColor ?? "#3a2717"} stroke={INK} strokeWidth={3}>
          {c.beard === "full" && <path d="M 62 112 Q 70 168 120 172 Q 170 168 178 112 Q 160 150 120 150 Q 80 150 62 112 Z" />}
          {c.beard === "moustache" && <path d={`M ${100 + dx} 124 Q ${120 + dx} 114 ${140 + dx} 124 Q ${120 + dx} 132 ${100 + dx} 124 Z`} />}
          {c.beard === "goatee" && <path d={`M ${108 + dx} 146 Q ${120 + dx} 172 ${132 + dx} 146 Z`} />}
          {c.beard === "mongol" && (
            <g>
              {/* thin moustache with long drooping tips (sits above the mouth) + small chin tuft */}
              <path d={`M ${100 + dx} 124 Q ${110 + dx} 114 ${120 + dx} 120 Q ${130 + dx} 114 ${140 + dx} 124 Q ${130 + dx} 121 ${120 + dx} 125 Q ${110 + dx} 121 ${100 + dx} 124 Z`} />
              <path d={`M ${101 + dx} 123 Q ${92 + dx} 132 ${94 + dx} 148`} fill="none" strokeWidth={5} stroke={c.beardColor ?? "#1e1712"} strokeLinecap="round" />
              <path d={`M ${139 + dx} 123 Q ${148 + dx} 132 ${146 + dx} 148`} fill="none" strokeWidth={5} stroke={c.beardColor ?? "#1e1712"} strokeLinecap="round" />
              <path d={`M ${113 + dx} 156 Q ${120 + dx} 178 ${127 + dx} 156 Z`} />
            </g>
          )}
        </g>
      )}
      {/* eyes */}
      {dead ? (
        <g stroke={INK} strokeWidth={5} strokeLinecap="round">
          <path d={`M ${92 + dx} ${eyeY - 8} l 14 14 m 0 -14 l -14 14`} />
          <path d={`M ${136 + dx} ${eyeY - 8} l 14 14 m 0 -14 l -14 14`} />
        </g>
      ) : (
        <g fill={INK}>
          <ellipse cx={100 + dx} cy={eyeY} rx={7} ry={expr === "shock" || expr === "jawdrop" ? 10 : 8} />
          <ellipse cx={140 + dx} cy={eyeY} rx={7} ry={expr === "shock" || expr === "jawdrop" ? 10 : 8} />
        </g>
      )}
      {(expr === "angry" || expr === "smug") && (
        <g stroke={INK} strokeWidth={5} strokeLinecap="round">
          <path d={`M ${88 + dx} ${expr === "angry" ? 84 : 90} L ${110 + dx} ${expr === "angry" ? 92 : 88}`} />
          <path d={`M ${152 + dx} ${expr === "angry" ? 84 : 90} L ${130 + dx} ${expr === "angry" ? 92 : 88}`} />
        </g>
      )}
      {(expr === "sad" || expr === "worried") && (
        <g stroke={INK} strokeWidth={4} strokeLinecap="round">
          <path d={`M ${90 + dx} 90 L ${108 + dx} 84`} />
          <path d={`M ${150 + dx} 90 L ${132 + dx} 84`} />
        </g>
      )}
      {expr === "sad" && <path d={`M ${100 + dx} 114 q -7 14 0 20 q 7 -6 0 -20 Z`} fill="#5fb7ff" stroke={INK} strokeWidth={2} />}
      <g transform={c.beard === "mongol" || c.beard === "moustache" ? "translate(0 6)" : undefined}>
        <Mouth e={expr} dx={dx} />
      </g>
      <Hat c={c} />
      {/* right arm in front with held item in the glove */}
      {arm(SH_R, r, arms.rElbow)}
      {hold !== "none" && (
        <g transform={`translate(${r[0]} ${r[1]}) rotate(${itemAngle})`}>
          <HeldItem item={hold} flag={holdFlag} />
        </g>
      )}
      {glove(r)}
    </g>
  );
};
