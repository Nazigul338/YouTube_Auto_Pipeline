import React from "react";
import { interpolate, Easing } from "remotion";

// Full-screen animated diagrams (video 22 onwards): story.graphics = [{t0,t1,kind,title,sub,night}]. Drawn in code, one kind per idea,
// so no picture has to be shown twice. `night` keeps the drawing clear of the power panel (top right).
export type GraphicDef = { t0: number; t1: number; kind: string; title?: string; sub?: string; night?: boolean };
const Y = "#FFD21E", R = "#FF5A45", C = "#FFF6E2", B = "#63BCE4", G = "#9CE37D", D = "#1B222C";
const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const k = (u: number, a: number, b: number) => interpolate(u, [a, b], [0, 1], { ...cl, easing: Easing.inOut(Easing.cubic) });
const pop = (u: number, a: number) => interpolate(u, [a, a + 0.25, a + 0.4], [0, 1.12, 1], cl);
const Tx: React.FC<{ x: number; y: number; s?: number; c?: string; a?: "start" | "middle" | "end"; o?: number; serif?: boolean; children: React.ReactNode }> = ({ x, y, s = 44, c = C, a = "middle", o = 1, serif, children }) => (
  <text x={x} y={y} fontSize={s} fill={c} textAnchor={a} opacity={o} fontFamily={serif ? "MapSerif, serif" : "MapDisplay, sans-serif"} fontWeight={700}>{children}</text>);
const rr = (i: number) => { const v = Math.sin(i * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
const Person: React.FC<{ x: number; y: number; s?: number; c?: string; o?: number }> = ({ x, y, s = 1, c = C, o = 1 }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} opacity={o} fill={c}><circle cy={-52} r={15} /><path d="M-22 0 V-22 Q-22 -36 0 -36 Q22 -36 22 -22 V0 Z" /></g>);
const Clock: React.FC<{ x: number; y: number; r: number; h: number; m: number; c?: string }> = ({ x, y, r, h, m, c = Y }) => (
  <g transform={`translate(${x} ${y})`}><circle r={r} fill="#FFF6E2" stroke={c} strokeWidth={14} />
    {Array.from({ length: 12 }, (_, i) => <line key={i} y1={-r + 16} y2={-r + 34} stroke={D} strokeWidth={6} transform={`rotate(${i * 30})`} />)}
    <line y2={-r * 0.5} stroke={D} strokeWidth={13} strokeLinecap="round" transform={`rotate(${(h + m / 60) * 30})`} /><line y2={-r * 0.74} stroke={D} strokeWidth={8} strokeLinecap="round" transform={`rotate(${m * 6})`} /><circle r={11} fill={c} /></g>);

type P = { u: number; p: number; d: number; cx: number };
const KINDS: Record<string, React.FC<P>> = {
  // the emergency button: pressed, and the needle goes the wrong way
  button: ({ u, cx }) => { const press = k(u, 1.0, 1.3), a = -70 + 40 * k(u, 0, 1) + 140 * k(u, 1.8, 4.6); return (<g>
    <rect x={cx - 600} y={360} width={460} height={300} rx={24} fill="#2C3441" stroke={C} strokeWidth={6} />
    <ellipse cx={cx - 370} cy={520 + 4} rx={150} ry={70} fill="#5a120c" /><ellipse cx={cx - 370} cy={490 + 30 * press} rx={140} ry={64} fill={R} stroke="#fff" strokeWidth={7} />
    <Tx x={cx - 370} y={628} s={48}>AZ-5 · PARADA</Tx>
    <g transform={`translate(${cx + 280} 620)`}><path d="M-300 0 A300 300 0 0 1 300 0" fill="none" stroke="#3a4352" strokeWidth={60} /><path d="M160 -254 A300 300 0 0 1 300 0" fill="none" stroke={R} strokeWidth={60} />
      <line y2={-270} stroke={C} strokeWidth={16} strokeLinecap="round" transform={`rotate(${a + (a > 40 ? 3 * Math.sin(u * 30) : 0)})`} /><circle r={26} fill={Y} /><Tx x={0} y={80} s={46}>POTENCIA</Tx></g>
    <Tx x={cx} y={250} s={76} c={Y} o={k(u, 3.0, 3.5)}>¿Y SI HACE LO CONTRARIO?</Tx></g>); },
  distance: ({ u, cx }) => (<g>
    <g transform={`translate(${cx - 560} 640)`} fill={C}><rect x={-120} y={-150} width={240} height={150} /><rect x={40} y={-340} width={40} height={200} fill={R} /><rect x={40} y={-300} width={40} height={40} /><rect x={40} y={-220} width={40} height={40} /><circle cy={-90} r={70 * k(u, 0, 1) * (1 + 0.15 * Math.sin(u * 9))} fill="#FF8A2A" opacity={0.85} /></g>
    <g transform={`translate(${cx + 500} 640)`}>{[[-220, 250], [-90, 330], [50, 210], [180, 280]].map(([x, h], i) => <g key={i}><rect x={x} y={-h} width={110} height={h} fill="#C9CFD6" />
      {Array.from({ length: Math.floor(h / 45) }, (_, j) => [0, 1].map((q) => <rect key={j + "-" + q} x={x + 18 + q * 48} y={-h + 18 + j * 45} width={26} height={22} fill={rr(i * 40 + j * 3 + q) > 0.5 ? Y : "#4a5568"} />))}</g>)}</g>
    <line x1={cx - 390} x2={cx - 390 + 620 * k(u, 0.4, 1.8)} y1={520} y2={520} stroke={Y} strokeWidth={10} strokeDasharray="26 16" />
    <Tx x={cx - 80} y={480} s={120} c={Y} o={k(u, 1.2, 1.6)}>3 km</Tx><Tx x={cx - 560} y={720} s={46}>CENTRAL</Tx><Tx x={cx + 500} y={720} s={46}>PRÍPIAT</Tx></g>),
  domino: ({ u, cx }) => (<g>{Array.from({ length: 9 }, (_, i) => { const f = k(u, 0.5 + i * 0.3, 0.9 + i * 0.3), x = cx - 640 + i * 150;
    return <rect key={i} x={x} y={300} width={56} height={320} rx={8} fill={i === 8 ? R : C} stroke={D} strokeWidth={5} transform={`rotate(${f * (i === 8 ? 90 : 64)} ${x + 56} 620)`} />; })}
    <line x1={cx - 760} x2={cx + 760} y1={626} y2={626} stroke={Y} strokeWidth={8} /><Tx x={cx} y={240} s={84} c={Y}>UNA DECISIÓN EMPUJA A LA SIGUIENTE</Tx></g>),
  population: ({ u, cx }) => { const n = Math.round(k(u, 0.2, 3.2) * 100); return (<g>
    {Array.from({ length: n }, (_, i) => <Person key={i} x={cx - 640 + (i % 20) * 67} y={430 + Math.floor(i / 20) * 78} c={i % 7 === 0 ? Y : C} />)}
    <Tx x={cx} y={270} s={150} c={Y}>{(n * 500).toLocaleString("es-ES")}</Tx><Tx x={cx} y={820} s={40} o={0.75}>cada figura = 500 habitantes</Tx></g>); },
  // bubbles in a fuel channel: less water, more reaction
  bubbles: ({ u, cx }) => { const n = Math.round(4 + 46 * k(u, 1.5, 6)); return (<g>
    <rect x={cx - 520} y={180} width={300} height={580} rx={30} fill="#1d4f6e" stroke={C} strokeWidth={8} /><rect x={cx - 390} y={210} width={40} height={520} rx={14} fill="#c9ced0" />
    {Array.from({ length: n }, (_, i) => { const x = cx - 495 + rr(i) * 250, y = 730 - ((u * (70 + rr(i + 9) * 90) + rr(i + 3) * 520) % 520); return <circle key={i} cx={x} cy={y} r={8 + rr(i + 5) * 16} fill="#dff4ff" opacity={0.85} />; })}
    <Tx x={cx - 370} y={820} s={38}>AGUA + BURBUJAS</Tx>
    <path d={`M${cx + 60} 700 L${cx + 60} ${700 - 130 - 290 * k(u, 2, 7)}`} stroke={R} strokeWidth={90} /><path d={`M${cx - 40} ${700 - 120 - 290 * k(u, 2, 7)} h200 l-100 -130 z`} fill={R} />
    <Tx x={cx + 420} y={470} s={84} c={R}>LA REACCIÓN</Tx><Tx x={cx + 420} y={570} s={110} c={R} o={k(u, 3.5, 4)}>SUBE</Tx></g>); },
  generators: ({ u, cx }) => { const s = Math.round(60 * k(u, 1.0, 7)); return (<g>
    <Tx x={cx} y={230} s={74} c={R}>APAGÓN</Tx><Tx x={cx} y={430} s={190} c={Y}>{`${s} s`}</Tx>
    <rect x={cx - 650} y={520} width={1300} height={70} rx={35} fill="#39424f" /><rect x={cx - 650} y={520} width={1300 * s / 60} height={70} rx={35} fill={B} />
    <Tx x={cx - 650} y={660} s={42} a="start">LA TURBINA GIRA POR INERCIA</Tx><Tx x={cx + 650} y={660} s={42} a="end" c={G}>ARRANCAN LOS GENERADORES</Tx>
    <Tx x={cx} y={760} s={64} o={k(u, 6, 6.6)}>¿ALCANZA LA ENERGÍA?</Tx></g>); },
  shift: ({ u, cx }) => { const out = k(u, 1.2, 4), inn = k(u, 2.6, 6); return (<g>
    <Clock x={cx} y={330} r={150} h={23} m={k(u, 0, 8) * 55} />
    {[0, 1, 2, 3].map((i) => <Person key={i} x={cx - 260 - i * 110 - out * 700} y={720} s={2.2} c={C} o={1 - out * 0.8} />)}
    {[0, 1, 2, 3].map((i) => <Person key={"n" + i} x={cx + 260 + i * 110 + (1 - inn) * 700} y={720} s={2.2} c={B} />)}
    <Tx x={cx - 450} y={800} s={44}>EL TURNO PREPARADO SE VA</Tx><Tx x={cx + 450} y={800} s={44} c={B} o={inn}>LLEGA EL DE NOCHE</Tx></g>); },
  xenon: ({ u, cx }) => { const f = k(u, 0.5, 6); return (<g>
    <path d={`M${cx - 420} 190 h240 v470 a120 120 0 0 1 -240 0 z`} fill="#232b36" stroke={C} strokeWidth={8} />
    <rect x={cx - 412} y={772 - 570 * f} width={224} height={Math.max(0, 570 * f - 110)} fill="#7FB83A" />
    {Array.from({ length: 26 }, (_, i) => <circle key={i} cx={cx - 390 + rr(i) * 180} cy={740 - rr(i + 7) * 540 * f + 6 * Math.sin(u * 3 + i)} r={12} fill={G} opacity={f} />)}
    <Tx x={cx + 280} y={380} s={140} c={G}>XENÓN</Tx><Tx x={cx + 280} y={480} s={52}>«envenena» el reactor</Tx><Tx x={cx + 280} y={600} s={52} c={Y} o={k(u, 4, 4.6)}>ESPERAR: 1 DÍA O MÁS</Tx>
    <line x1={cx + 30} x2={cx + 30 + 520 * k(u, 6, 6.6)} y1={590} y2={590} stroke={R} strokeWidth={14} /></g>); },
  rodcount: ({ u, cx }) => (<g>
    {[{ x: cx - 620, n: 30, t: "EXIGIDAS (mínimo)", c: G }, { x: cx + 40, n: 8, t: "DENTRO ESA NOCHE: ≈ 6–8", c: R }].map((q, j) => <g key={j}>
      {Array.from({ length: q.n }, (_, i) => <rect key={i} x={q.x + (i % 10) * 56} y={230 + Math.floor(i / 10) * 120} width={32} height={96} rx={10} fill={q.c} opacity={k(u, 0.3 + j * 1.6 + i * 0.04, 0.5 + j * 1.6 + i * 0.04)} />)}
      <Tx x={q.x + 270} y={660} s={44} c={q.c}>{q.t}</Tx></g>)}
    <Tx x={cx} y={780} s={60} c={Y} o={k(u, 4.4, 5)}>Y PROTECCIONES DESCONECTADAS</Tx></g>),
  panel: ({ u, cx }) => (<g><rect x={cx - 700} y={170} width={1400} height={600} rx={26} fill="#56705f" stroke={C} strokeWidth={8} />
    {Array.from({ length: 8 }, (_, i) => { const x = cx - 510 + (i % 4) * 340, y = 330 + Math.floor(i / 4) * 200; return <g key={i} transform={`translate(${x} ${y})`}><circle r={82} fill="#FFF6E2" stroke={D} strokeWidth={8} /><line y2={-64} stroke={D} strokeWidth={7} transform={`rotate(${-40 + 20 * rr(i) + 4 * Math.sin(u * 1.3 + i)})`} /><circle r={10} fill={R} /></g>; })}
    {Array.from({ length: 16 }, (_, i) => <circle key={i} cx={cx - 560 + i * 75} cy={700} r={18} fill={rr(i + Math.floor(u * 1.5)) > 0.55 ? G : "#24432f"} />)}
    <path d={`M${cx + 620} 240 q40 -30 40 30`} fill="none" stroke={Y} strokeWidth={8} opacity={0.5 + 0.5 * Math.sin(u * 8)} /></g>),
  pumps: ({ u, cx }) => { const v = k(u, 0.4, 1.4), slow = k(u, 1.6, 4), up = k(u, 3.6, 6.5), a = u * 300 - 110 * Math.max(0, u - 1.6) * slow; return (<g>
    <path d={`M${cx - 640} 330 H${cx - 240}`} stroke="#d8dee6" strokeWidth={46} fill="none" /><g transform={`translate(${cx - 440} 330) rotate(${v * 90})`}><rect x={-16} y={-70} width={32} height={140} rx={10} fill={R} /></g><Tx x={cx - 440} y={220} s={42}>1 · SE CIERRA EL VAPOR</Tx>
    <g transform={`translate(${cx + 80} 330)`}><circle r={120} fill="#2C3441" stroke={C} strokeWidth={10} /><g transform={`rotate(${a})`}>{[0, 72, 144, 216, 288].map((q) => <path key={q} d="M0 0 Q50 -30 30 -100 Q-12 -72 0 0" fill={B} transform={`rotate(${q})`} />)}</g></g><Tx x={cx + 80} y={180} s={42}>2 · LAS BOMBAS SE FRENAN</Tx>
    <rect x={cx - 120} y={520} width={400} height={240} rx={22} fill="#1d4f6e" stroke={C} strokeWidth={7} />{Array.from({ length: Math.round(5 + 40 * k(u, 2.4, 6)) }, (_, i) => <circle key={i} cx={cx - 90 + rr(i) * 340} cy={735 - ((u * 110 + rr(i + 2) * 200) % 190)} r={7 + rr(i + 4) * 13} fill="#dff4ff" />)}
    <Tx x={cx - 140} y={660} s={42} a="end">3 · MÁS BURBUJAS</Tx>
    <path d={`M${cx + 520} 740 V${740 - 380 * up}`} stroke={R} strokeWidth={80} /><path d={`M${cx + 430} ${750 - 380 * up} h180 l-90 -110 z`} fill={R} opacity={up > 0 ? 1 : 0} /><Tx x={cx + 520} y={820} s={46} c={R}>4 · POTENCIA</Tx></g>); },
  az5: ({ u, cx }) => (<g><rect x={cx - 560} y={220} width={1120} height={300} rx={28} fill="#0b0d10" stroke={R} strokeWidth={10} />
    <Tx x={cx} y={450} s={250} c={u % 1 < 0.6 ? R : "#8a2318"}>01:23:40</Tx><ellipse cx={cx} cy={690 + 14 * k(u, 1.2, 1.5)} rx={190} ry={66} fill={R} stroke="#fff" strokeWidth={8} /><Tx x={cx} y={712} s={62}>AZ-5</Tx>
    <Tx x={cx} y={160} s={62} c={Y} o={k(u, 2.4, 3)}>TODAS LAS BARRAS BAJAN A LA VEZ</Tx></g>),
  spike: ({ u, cx }) => { const q = k(u, 0.2, 2.8), pts = Array.from({ length: 61 }, (_, i) => { const x = i / 60; return [cx - 660 + 1100 * x * 1, 720 - 14 - 600 * Math.pow(x, 7)]; }).filter((_, i) => i / 60 <= q);
    return (<g><path d={`M${cx - 660} 130 V720 H${cx + 520}`} stroke={C} strokeWidth={7} fill="none" />
      <line x1={cx - 660} x2={cx + 520} y1={600} y2={600} stroke={G} strokeWidth={6} strokeDasharray="20 14" /><Tx x={cx - 640} y={580} s={38} a="start" c={G}>MÁXIMO NORMAL</Tx>
      <path d={"M" + pts.map((v) => v.join(" ")).join("L")} stroke={R} strokeWidth={16} fill="none" />
      <Tx x={cx - 180} y={300} s={74} c={R} o={k(u, 2.2, 2.7)}>MUCHAS VECES EL MÁXIMO</Tx>
      <Tx x={cx - 180} y={420} s={56} o={k(u, 3.6, 4.2)}>EL COMBUSTIBLE SE ROMPE</Tx><Tx x={cx - 180} y={500} s={56} c={B} o={k(u, 5, 5.6)}>EL AGUA → VAPOR DE GOLPE</Tx></g>); },
  candles: ({ u, cx }) => (<g>{[-200, 200].map((x, i) => <g key={i} transform={`translate(${cx + x} 620)`} opacity={k(u, 0.3 + i * 0.8, 1 + i * 0.8)}>
    <rect x={-34} y={-190} width={68} height={190} rx={8} fill={C} /><path d={`M0 ${-196} q-36 -40 0 -100 q36 60 0 100`} fill="#FFB02E" transform={`skewX(${5 * Math.sin(u * 6 + i * 2)})`} /><circle cy={-240} r={110} fill="#FFB02E" opacity={0.14} /></g>)}
    <Tx x={cx} y={730} s={60} serif>Dos trabajadores mueren esa noche.</Tx></g>),
  stamp: ({ u, cx }) => (<g><g transform={`translate(${cx} 470) rotate(-3)`}><rect x={-520} y={-300} width={1040} height={600} rx={12} fill="#EFE3C4" />
    {Array.from({ length: 9 }, (_, i) => <rect key={i} x={-440} y={-220 + i * 52} width={(880 - 200 * rr(i)) * k(u, 0.1 + i * 0.12, 0.5 + i * 0.12)} height={16} fill="#8a7d63" />)}
    <g transform={`scale(${u < 1.6 ? 0 : interpolate(u, [1.6, 1.85], [2.2, 1], cl)}) rotate(-9)`}><rect x={-430} y={-90} width={860} height={180} rx={16} fill="none" stroke="#B3261A" strokeWidth={16} /><Tx x={0} y={34} s={96} c="#B3261A">«NO PODÍA EXPLOTAR»</Tx></g></g></g>),
  dosimeter: ({ u, cx }) => { const a = -75 + 150 * k(u, 0.6, 3.4) + (u > 3.4 ? 4 * Math.sin(u * 34) : 0); return (<g>
    <rect x={cx - 470} y={170} width={940} height={600} rx={46} fill="#8E9378" stroke={C} strokeWidth={9} /><rect x={cx - 380} y={240} width={760} height={350} rx={18} fill="#FFF6E2" />
    <g transform={`translate(${cx} 560)`}>{Array.from({ length: 21 }, (_, i) => <line key={i} y1={-260} y2={i % 5 ? -238 : -220} stroke={i > 15 ? R : D} strokeWidth={6} transform={`rotate(${-75 + i * 7.5})`} />)}<line y2={-270} stroke="#B3261A" strokeWidth={10} strokeLinecap="round" transform={`rotate(${a})`} /><circle r={20} fill={D} /></g>
    <Tx x={cx} y={690} s={64} c="#FFF6E2" o={u > 3.4 && u % 0.8 < 0.5 ? 1 : 0.15}>FUERA DE ESCALA</Tx></g>); },
  ars: ({ u, cx }) => { const n = Math.round(134 * k(u, 0.2, 2.2)), m = Math.round(28 * k(u, 3.0, 4.6)); return (<g>
    {Array.from({ length: n }, (_, i) => <Person key={i} x={cx - 700 + (i % 23) * 64} y={300 + Math.floor(i / 23) * 82} s={0.9} c={i < m ? R : C} />)}
    <Tx x={cx - 330} y={830 - 40} s={70}>{`${n} con síndrome agudo`}</Tx><Tx x={cx + 420} y={790} s={70} c={R} o={k(u, 3, 3.4)}>{`${m} murieron en meses`}</Tx></g>); },
  invisible: ({ u, cx }) => (<g><g transform={`translate(${cx} 430) scale(0.85)`}><rect x={-330} y={-290} width={660} height={580} fill="#9CC3DC" stroke={C} strokeWidth={22} /><line y1={-290} y2={290} stroke={C} strokeWidth={16} /><line x1={-330} x2={330} stroke={C} strokeWidth={16} />
    {Array.from({ length: 6 }, (_, i) => <circle key={i} cx={-200 + i * 36} cy={140 - i * 40 - 20 * Math.sin(u + i)} r={34 + i * 9} fill="#6b7280" opacity={0.6} />)}</g>
    {[0, 1, 2, 3].map((i) => { const q = (u * 0.45 + i / 4) % 1; return <circle key={i} cx={cx} cy={470} r={120 + q * 700} fill="none" stroke={G} strokeWidth={8} opacity={(1 - q) * 0.55} />; })}
    {["NO SE VE", "NO HUELE", "NO SUENA"].map((t, i) => <Tx key={t} x={cx - 640 + i * 640} y={830 - 30} s={60} c={G} o={k(u, 0.3 + i * 0.9, 0.7 + i * 0.9)}>{t}</Tx>)}</g>),
  calendar: ({ u, cx }) => { const f = k(u, 1.2, 2.2); const page = (day: string, note: string, c: string) => (<g><rect x={-280} y={-260} width={560} height={520} rx={20} fill="#FFF6E2" /><rect x={-280} y={-260} width={560} height={110} rx={20} fill={c} /><Tx x={0} y={-182} s={70}>ABRIL 1986</Tx><Tx x={0} y={120} s={280} c={D}>{day}</Tx><Tx x={0} y={215} s={48} c={D}>{note}</Tx></g>);
    return (<g transform={`translate(${cx} 470)`}>{page("27", "Evacuación de Prípiat", R)}<g transform={`translate(0 -260) scale(1 ${1 - f}) translate(0 260)`}>{f < 1 && page("26", "Explosión, 01:23", "#44505f")}</g></g>); },
  milk: ({ u, cx }) => (<g>{[0, 1, 2].map((i) => <g key={i} transform={`translate(${cx - 500 + i * 500} 470)`} opacity={k(u, 0.2 + i * 0.3, 0.6 + i * 0.3)}>
    {i === 0 && <g fill={C}><rect x={-60} y={-160} width={120} height={60} rx={10} /><path d="M-60 -110 L-100 -40 V190 H100 V-40 L60 -110 Z" /><rect x={-70} y={20} width={140} height={90} fill={B} /></g>}
    {i === 1 && <g><circle cy={30} r={140} fill="#6BAA45" /><path d="M0 -130 Q60 -200 120 -170 Q80 -100 0 -110" fill={G} /><path d="M-100 0 Q0 80 100 0 M-70 90 Q0 30 70 90" stroke="#3f7a26" strokeWidth={14} fill="none" /></g>}
    {i === 2 && <g><path d="M-150 90 Q-150 -120 0 -120 Q150 -120 150 90 Z" fill="#B5654B" /><rect x={-36} y={90} width={72} height={90} fill={C} />{[-70, 10, 80].map((x) => <circle key={x} cx={x} cy={-20 - Math.abs(x) * 0.3} r={18} fill={C} />)}</g>}
    <g transform={`scale(${pop(u, 1.6 + i * 0.4)})`}><path d="M-160 -150 L160 180 M160 -150 L-160 180" stroke={R} strokeWidth={30} strokeLinecap="round" /></g></g>)}
    <Tx x={cx} y={790} s={60}>Leche tirada · verduras prohibidas</Tx></g>),
  days: ({ u, cx }) => (<g>{Array.from({ length: 10 }, (_, i) => { const on = k(u, 0.2 + i * 0.45, 0.4 + i * 0.45), x = cx - 650 + (i % 5) * 275, y = 210 + Math.floor(i / 5) * 290;
    return <g key={i} transform={`translate(${x} ${y})`}><rect width={230} height={250} rx={18} fill="#232b36" stroke={on > 0.5 ? "#FF8A2A" : "#556070"} strokeWidth={7} /><path d="M115 40 q70 70 40 130 q-40 50 -80 0 q-20 -45 20 -75 q0 35 20 35 q18 -30 0 -90" fill="#FF8A2A" opacity={on} transform={`translate(0 ${3 * Math.sin(u * 9 + i)})`} /><Tx x={115} y={232} s={40}>{`DÍA ${i + 1}`}</Tx></g>; })}
    <Tx x={cx} y={810} s={52} c={Y}>Arena, plomo y boro desde el aire</Tx></g>),
  victims: ({ u, cx }) => (<g><Tx x={cx} y={590} s={520} c="#2f3947">?</Tx>{Array.from({ length: 90 }, (_, i) => <Person key={i} x={cx - 800 + rr(i) * 1600} y={260 + rr(i + 50) * 500} s={0.7} c={C} o={0.35 * k(u, rr(i + 3) * 2, rr(i + 3) * 2 + 0.6)} />)}
    <Tx x={cx} y={300} s={110} c={Y}>¿CUÁNTAS VÍCTIMAS?</Tx><Tx x={cx} y={730} s={64} o={k(u, 1.8, 2.4)}>No hay una sola cifra</Tx></g>),
  estimates: ({ u, cx }) => (<g><line x1={cx - 650} x2={cx + 650} y1={690} y2={690} stroke={C} strokeWidth={6} />
    <rect x={cx - 420} y={690 - 200 * k(u, 0.5, 2.5)} width={300} height={200 * k(u, 0.5, 2.5)} fill={Y} /><Tx x={cx - 270} y={450} s={92} c={Y} o={k(u, 1.8, 2.4)}>≈ 4.000</Tx>
    <rect x={cx + 120} y={690 - 420 * k(u, 6.2, 8)} width={300} height={420 * k(u, 6.2, 8)} fill="none" stroke={R} strokeWidth={8} strokeDasharray="26 18" /><Tx x={cx + 270} y={240} s={92} c={R} o={k(u, 7.2, 7.8)}>MÁS</Tx>
    <Tx x={cx - 270} y={750} s={40}>OMS · población más expuesta</Tx><Tx x={cx + 270} y={750} s={40}>otros estudios</Tx><Tx x={cx} y={140} s={50} o={0.8}>MUERTES POR CÁNCER ESTIMADAS A LARGO PLAZO</Tx></g>),
  verdict: ({ u, cx }) => { const tilt = -12 * k(u, 0.8, 2) + 24 * k(u, 6, 9); const pan = (x: number, t: string, c: string) => (<g transform={`translate(${x} 0) rotate(${-tilt})`}><line y2={170} x2={-110} stroke={C} strokeWidth={5} /><line y2={170} x2={110} stroke={C} strokeWidth={5} /><path d="M-150 170 H150 Q120 240 0 240 Q-120 240 -150 170 Z" fill={c} /><Tx x={0} y={310} s={52} c={c}>{t}</Tx></g>);
    return (<g><Tx x={cx} y={150} s={66} c={Y}>1987: JUICIO · ¿DE QUIÉN FUE LA CULPA?</Tx><rect x={cx - 14} y={260} width={28} height={480} fill={C} /><g transform={`translate(${cx} 290) rotate(${tilt})`}><rect x={-520} y={-12} width={1040} height={24} rx={12} fill={C} />{pan(-500, "OPERADORES", B)}{pan(500, "DISEÑO DEL REACTOR", R)}</g></g>); },
  reactors: ({ u, cx }) => (<g>{[0, 1, 2, 3].map((i) => { const off = i === 3 ? 1 : k(u, 0.6 + i * 0.9, 1.1 + i * 0.9); return <g key={i} transform={`translate(${cx - 600 + i * 400} 500)`}>
    <rect x={-150} y={-150} width={300} height={320} rx={16} fill="#2C3441" stroke={C} strokeWidth={6} /><circle cy={-20} r={80} fill={off > 0.5 ? "#4a5260" : Y} opacity={1} /><Tx x={0} y={140} s={44}>{`REACTOR ${i + 1}`}</Tx>{i === 3 && <path d="M-70 -90 L70 50 M70 -90 L-70 50" stroke={R} strokeWidth={22} />}</g>; })}
    <Tx x={cx} y={250} s={90} c={Y}>{u < 3.4 ? "MODIFICADOS" : "EL ÚLTIMO SE APAGA: 2000"}</Tx></g>),
  damage: ({ u, cx }) => (<g><path d={`M${cx - 620} 700 A620 500 0 0 1 ${cx + 620} 700 Z`} fill="#cfd5da" />{[-460, -230, 0, 230, 460].map((x) => <path key={x} d={`M${cx + x} 700 Q${cx + x * 0.7} 330 ${cx} 200`} stroke="#8b949c" strokeWidth={6} fill="none" />)}
    <g transform={`translate(${cx + 190} 320) scale(${pop(u, 0.9)})`}><path d="M-52 -20 L-10 -46 L8 -20 L50 -30 L30 12 L48 40 L0 30 L-40 46 L-30 8 Z" fill="#141820" /><circle r={86 + 12 * Math.sin(u * 7)} fill="none" stroke={R} strokeWidth={10} /></g>
    <Tx x={cx} y={130} s={66} c={R}>FEBRERO DE 2025 · IMPACTO DE UN DRON</Tx><Tx x={cx} y={790} s={52} o={k(u, 3, 3.6)}>Incendio y daños · la reparación llevará años</Tx></g>),
  chain: ({ u, d, cx }) => (<g><Tx x={cx} y={140} s={86} c={R}>NO FUE UN SOLO ERROR</Tx>
    <line x1={cx - 500} x2={cx - 500} y1={240} y2={800} stroke={Y} strokeWidth={14} strokeLinecap="round" strokeDasharray="4 38" strokeDashoffset={-u * 90} />
    <circle cx={cx - 500} cy={240 + ((u * 230) % 560)} r={22 + 6 * Math.sin(u * 8)} fill={R} />{["Un diseño con un defecto", "Un secreto sobre ese defecto", "Una prueba aplazada", "Un equipo sin preparar", "Reglas que se saltaron", "Un silencio de un día y medio"].map((t, i) => { const at = 0.8 + i * Math.max(0.9, (d - 4) / 6); return (
    <g key={t} opacity={k(u, at, at + 0.35)} transform={`translate(${cx - 430 + (1 - k(u, at, at + 0.35)) * -90} ${240 + i * 98})`}><rect width={70} height={70} rx={12} fill="none" stroke={Y} strokeWidth={7} /><path d="M14 36 L30 54 L60 14" stroke={i === 5 ? R : G} strokeWidth={11} fill="none" /><Tx x={110} y={52} s={58} a="start">{t}</Tx></g>); })}</g>),
};

export const Infographics: React.FC<{ story: any; t: number }> = ({ story, t }) => (<>
  {((story.graphics ?? []) as GraphicDef[]).filter((g) => t >= g.t0 && t < g.t1).map((g) => {
    const K = KINDS[g.kind], u = t - g.t0, d = g.t1 - g.t0, op = interpolate(u, [0, 0.2, d - 0.2, d], [0, 1, 1, 0], cl);
    return (<svg key={g.t0} width="100%" height="100%" viewBox="0 0 1920 1080" style={{ position: "absolute", inset: 0, opacity: op, background: "radial-gradient(ellipse at 45% 40%, #2a3444 0%, #10141b 100%)" }}>
      <defs><pattern id="gr" width={64} height={64} patternUnits="userSpaceOnUse"><path d="M64 0H0V64" fill="none" stroke="#ffffff" strokeOpacity={0.05} strokeWidth={2} /></pattern></defs>
      <rect width={1920} height={1080} fill="url(#gr)" />
      <g transform={`translate(960 540) scale(${1 + 0.02 * (u / d)}) translate(-960 -540)`}><g transform={`translate(${g.night ? 750 : 960} 80) scale(0.9) translate(${g.night ? -750 : -960} -80)`}><K u={u} p={u / d} d={d} cx={g.night ? 750 : 960} /></g></g>
    </svg>);
  })}
</>);
