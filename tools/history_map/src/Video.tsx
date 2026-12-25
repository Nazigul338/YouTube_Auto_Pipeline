import { PopTitle } from "./PopTitle";
import { Infographics } from "./Infographic";
import React from "react";
import { AbsoluteFill, Audio, Img, interpolate, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Chibi } from "./Chibi";
import { DISPLAY, SERIF } from "./fonts";
import { applyTheme, THEME } from "./theme";
import { StructOverlay } from "./struct";
import { FullScenes } from "./FullScene";
import { ClipScenes } from "./ClipScenes";
import { coveredBy3D, diveCam, mapInkOpacity, Scenes3D } from "./Scene3D";
import { cameraAt, CamState, camTransform, geoToScreen, H, project, toScreen, useGeos, W } from "./geo";
import { MapLabels, MapLayer } from "./MapLayer";
import { AttackArrow, autoControl, Bubble, Icon, qPoint, qTangent, Ship } from "./Props";
import { SceneBg } from "./SceneBg";
import type { Beat, CharacterInBeat, Highlight, LonLat, Story } from "./types";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const easeIO = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const CH_SCALE_MAP = 0.82; // ≈ 270px tall characters on the map: big and readable
const CH_SCALE_SCENE = 1.65; // ground-level scenes: characters fill the frame

const beatAt = (beats: Beat[], t: number) => {
  let i = beats.findIndex((b) => t >= b.start && t < b.end);
  if (i < 0) i = t < (beats[0]?.start ?? 0) ? 0 : beats.length - 1;
  return i;
};

/** Highlights persist from beat to beat until a beat sets clearHighlights. */
const activeHighlights = (beats: Beat[], idx: number, t: number) => {
  const map = new Map<string, { h: Highlight; t0: number }>();
  for (let i = 0; i <= idx; i++) {
    const b = beats[i] as Beat & { clearHighlights?: boolean | string[] };
    if (b.clearHighlights === true) map.clear();
    if (Array.isArray(b.clearHighlights)) b.clearHighlights.forEach((k) => map.delete(k));
    for (const h of b.highlights ?? []) {
      const key = h.match.join("|");
      const prev = map.get(key);
      const t0 = b.start + (h.t ?? 0);
      map.set(key, { h, t0: prev && prev.h.fill === h.fill ? prev.t0 : t0 });
    }
  }
  return [...map.values()].map(({ h, t0 }) => ({ h, t: t - t0 })).filter((x) => x.t >= 0);
};

const prevMapCamera = (beats: Beat[], idx: number) => {
  for (let i = idx - 1; i >= 0; i--) if ((beats[i].mode ?? "map") === "map" && beats[i].camera) return beats[i].camera;
  return undefined;
};

const CharacterView: React.FC<{
  c: CharacterInBeat;
  story: Story;
  beat: Beat;
  prevBeat?: Beat;
  nextBeat?: Beat;
  tIn: number;
  cam?: CamState;
  scene: boolean;
}> = ({ c, story, beat, prevBeat, nextBeat, tIn, cam, scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const member = story.cast[c.id];
  if (!member) return null;
  const carried = prevBeat?.characters?.find((p) => p.id === c.id) && (prevBeat?.mode ?? "map") === (beat.mode ?? "map");
  const enter = c.enter ?? 0;
  if (tIn < enter) return null;
  const popF = (tIn - enter) * fps;
  const pop = carried && c.enter === undefined ? 1 : spring({ frame: popF, fps, config: { damping: 9, stiffness: 170, mass: 0.6 } });
  const len = beat.end - beat.start;
  const staysNext = nextBeat?.characters?.some((n) => n.id === c.id) && (nextBeat?.mode ?? "map") === (beat.mode ?? "map");
  const autoExit = !staysNext && (beat.mode ?? "map") === "map" ? interpolate(tIn, [len - 0.22, len], [1, 0], clamp) : 1;
  const exitS = (c.exit !== undefined ? interpolate(tIn, [c.exit, c.exit + 0.25], [1, 0], clamp) : 1) * autoExit;
  if (exitS <= 0) return null;

  // position (moves with the map in map mode)
  const toXY = (p: number[] | undefined): [number, number] => {
    if (scene) return [((p?.[0] ?? 0.5) as number) * W, ((p?.[1] ?? 0.8) as number) * H];
    return cam ? geoToScreen(cam, (p ?? [0, 0]) as LonLat) : [W / 2, H / 2];
  };
  const startP = scene ? [c.x ?? 0.5, c.y ?? 0.8] : c.at;
  let [x, y] = toXY(startP);
  let hopY = 0;
  if (c.moveTo) {
    const ms = c.moveStart ?? 0.3;
    const me = c.moveEnd ?? ms + 1.4;
    const mp = easeIO(interpolate(tIn, [ms, me], [0, 1], clamp));
    const [x2, y2] = toXY(c.moveTo as number[]);
    x += (x2 - x) * mp;
    y += (y2 - y) * mp;
    if ((c.hop ?? true) && mp > 0 && mp < 1) hopY = -Math.abs(Math.sin((tIn - ms) * Math.PI * 3.2)) * 34;
  }
  // pose / expression changes over time
  let pose = c.pose ?? "idle";
  let expr = c.expr ?? "smile";
  let hold = c.hold ?? "none";
  let face = c.face ?? "right";
  for (const k of c.poseAt ?? []) {
    if (tIn >= k.t) {
      pose = k.pose ?? pose;
      expr = k.expr ?? expr;
      hold = k.hold ?? hold;
      face = k.face ?? face;
    }
  }
  const base = (scene ? CH_SCALE_SCENE : CH_SCALE_MAP) * (c.size ?? 1);
  const idle = Math.sin(frame * 0.12 + x * 0.01) * 0.012;
  const fallA = c.fall !== undefined ? interpolate(tIn, [c.fall, c.fall + 0.45], [0, 92], { ...clamp, easing: (q) => q * q }) : 0;
  const s = base * pop * exitS;
  const headTop = y - 330 * s;
  const b = c.bubble;
  const bubbleS = b ? spring({ frame: (tIn - b.t) * fps, fps, config: { damping: 10, stiffness: 180 } }) * interpolate(tIn, [b.t + (b.dur ?? 2.2), b.t + (b.dur ?? 2.2) + 0.25], [1, 0], clamp) : 0;
  return (
    <g>
      <g transform={`translate(${x} ${y + hopY}) rotate(${fallA * (face === "left" ? -1 : 1)}) scale(${s} ${s * (1 + idle)}) translate(-120 -318)`}>
        <Chibi costume={member.costume} pose={pose} expr={expr} face={face} hold={hold} holdFlag={c.holdFlag} tint={c.tint} frame={frame} />
      </g>
      {b && tIn >= b.t && bubbleS > 0.01 && (
        <g transform={`translate(${Math.min(W - 200, Math.max(200, x + (face === "left" ? -40 : 40)))} ${Math.max(140, headTop - 30)})`}>
          <Bubble text={b.text} style={b.style} s={bubbleS} />
        </g>
      )}
    </g>
  );
};

const RouteView: React.FC<{ r: NonNullable<Beat["routes"]>[number]; tIn: number; cam: CamState; frame: number }> = ({ r, tIn, cam, frame }) => {
  const a = geoToScreen(cam, r.from);
  const b = geoToScreen(cam, r.to);
  const cMap = r.via ? project(r.via) : autoControl(project(r.from), project(r.to), r.kind === "attack" ? 0.18 : 0.12);
  const c = toScreen(cam, cMap);
  const p = easeIO(interpolate(tIn, [r.t0 ?? 0.2, r.t1 ?? 1.8], [0, 1], clamp));
  if (p <= 0) return null;
  const color = r.color ?? (r.kind === "attack" ? "#c62828" : "#ffffff");
  if (r.kind === "attack") return <AttackArrow a={a} c={c} b={b} p={p} color={color} />;
  const P = r.path?.map((q) => geoToScreen(cam, q));
  const at = (u: number): [number, number] => {
    if (!P) return qPoint(a, c, b, u);
    const f = Math.min(P.length - 1.0001, Math.max(0, u * (P.length - 1))), k = Math.floor(f), v = f - k; // Catmull-Rom
    const g = (i: number) => P[Math.min(P.length - 1, Math.max(0, i))];
    const h = (j: 0 | 1) => 0.5 * (2 * g(k)[j] + (g(k + 1)[j] - g(k - 1)[j]) * v + (2 * g(k - 1)[j] - 5 * g(k)[j] + 4 * g(k + 1)[j] - g(k + 2)[j]) * v * v + (3 * g(k)[j] - g(k - 1)[j] - 3 * g(k + 1)[j] + g(k + 2)[j]) * v * v * v);
    return [h(0), h(1)];
  };
  const pts = Array.from({ length: 81 }).map((_, i) => at((i / 80) * p));
  const d = "M " + pts.map((q) => q.join(" ")).join(" L ");
  const [hx, hy] = at(p);
  const back = at(Math.max(0, p - 0.03));
  const ang = P ? (Math.atan2(hy - back[1], hx - back[0]) * 180) / Math.PI : (qTangent(a, c, b, Math.min(0.999, p)) * 180) / Math.PI;
  const goingLeft = Math.cos((ang * Math.PI) / 180) < 0;
  const n = r.count ?? 1;
  return (
    <g>
      <path d={d} fill="none" stroke="#000" strokeOpacity={0.25} strokeWidth={12} strokeLinecap="round" transform="translate(3 5)" />
      <path d={d} fill="none" stroke={color} strokeWidth={8} strokeDasharray={r.kind === "line" ? undefined : "18 16"} strokeLinecap="round" />
      {(r.kind === "ship" || r.kind === "trade") &&
        Array.from({ length: n }).map((_, k) => {
          const pk = Math.max(0, p - k * (r.gap ?? 0.05));
          const [sx, sy] = at(pk);
          const off = (k % 2 === 0 ? 1 : -1) * Math.ceil(k / 2) * (r.spread ?? 46) * ((r.size ?? 0.8) / 0.8);
          return (
            <g key={k} transform={`translate(${sx} ${sy + off}) scale(${(goingLeft ? -1 : 1) * (r.size ?? 0.8)} ${r.size ?? 0.8})`}>
              <path d="M -110 -4 Q -80 8 -60 -4 M -130 6 Q -95 18 -70 6" fill="none" stroke="#fff" strokeOpacity={0.7} strokeWidth={5} strokeLinecap="round" />
              <Ship sail="#f4ead0" old={r.sailFlag === "old"} frame={frame + k * 7} />
            </g>
          );
        })}
      {r.kind === "march" && (
        <g transform={`translate(${hx} ${hy})`}>
          <circle r={22} fill={color} stroke="#161616" strokeWidth={5} />
        </g>
      )}
      {r.label && p > 0.5 && (
        <text x={(a[0] + b[0]) / 2} y={(a[1] + b[1]) / 2 - 30} textAnchor="middle" fontFamily={SERIF} fontStyle="italic" fontWeight={800} fontSize={42} fill="#fff" stroke="#161616" strokeWidth={8} paintOrder="stroke" opacity={interpolate(p, [0.5, 0.7], [0, 1], clamp)}>
          {r.label}
        </text>
      )}
    </g>
  );
};

const Rain: React.FC<{ story: Story; t: number }> = ({ story, t }) => {
  const w = ((story as any).rain ?? []).find((r: number[]) => t >= r[0] && t < r[1]);
  if (!w) return null;
  const o = Math.min(1, (t - w[0]) / 0.6, (w[1] - t) / 0.6);
  let d = "";
  for (let i = 0; i < 170; i++) {
    const v = 1500 + ((i * 53) % 700), x = ((i * 397) % (W + 300)) - 60, y = ((i * 211) % 1300 + t * v) % 1300 - 110;
    d += `M${x - y * 0.12} ${y}l-7 58`;
  }
  return <svg width={W} height={H} style={{ position: "absolute", inset: 0, opacity: o }}><rect width={W} height={H} fill="#16303d" opacity={0.28} /><path d={d} stroke="#DDF1F7" strokeWidth={3} strokeLinecap="round" opacity={0.6} fill="none" /></svg>;
};

const Captions: React.FC<{ story: Story; t: number }> = ({ story, t }) => {
  const words = story.words ?? [];
  if (!words.length || story.showCaptions === false) return null;
  // chunk into 2–3 word cards, broken at pauses or punctuation
  const chunks: { ws: typeof words; start: number; end: number }[] = [];
  let cur: typeof words = [];
  words.forEach((w, i) => {
    cur.push(w);
    const next = words[i + 1];
    const pause = next ? next.start - w.end > 0.25 : true;
    if (cur.length >= 3 || pause || /[.,!?;:»]$/.test(w.w)) {
      chunks.push({ ws: cur, start: cur[0].start, end: next ? Math.min(next.start, w.end + 0.4) : w.end + 0.5 });
      cur = [];
    }
  });
  if (THEME.cap === "doc") {
    // whole phrases, split into even lines of at most 6 words: no single word is ever left alone
    const all = chunks.splice(0).flatMap((c) => c.ws), phrases: (typeof words)[] = [[]];
    all.forEach((w, i) => { phrases[phrases.length - 1].push(w); if (all[i + 1] && (/[.!?;:»]$/.test(w.w) || (/,$/.test(w.w) && phrases[phrases.length - 1].length > 2) || all[i + 1].start - w.end > 0.45)) phrases.push([]); });
    const lines = phrases.flatMap((p) => { const n = Math.ceil(p.length / 6); return Array.from({ length: n }, (_, i) => p.slice(Math.round((i * p.length) / n), Math.round(((i + 1) * p.length) / n))); });
    // a line never ends on a short linking word (a, de, la, con…)
    lines.forEach((l, i) => { const nx = lines[i + 1]; while (nx && l.length > 2 && /^[a-záéíóúñ]{1,3}$/.test(l[l.length - 1].w)) nx.unshift(l.pop()!); });
    lines.forEach((ws, i) => { const end = ws[ws.length - 1].end, next = lines[i + 1]?.[0].start; chunks.push({ ws, start: ws[0].start, end: next ? Math.min(next, end + 0.6) : end + 0.8 }); });
  }
  const ch = chunks.find((c) => t >= c.start && t < c.end);
  if (!ch) return null;
  const pop = interpolate(t - ch.start, [0, 0.08, 0.16], [0.86, 1.06, 1], clamp);
  const curW = [...ch.ws].reverse().find((q) => t >= q.start);
  const fam = THEME.capFont === "serif" ? SERIF : THEME.capFont === "mono" ? "'Courier New', monospace" : DISPLAY;
  const clean = (x: string) => x.replace(/(?<!\d)[.,:]|[.,:](?!\d)|[!?;"«»]/g, "")   // keep 01:23:40 and 4.000;
  if (THEME.cap === "bar") {
    return (
      <div style={{ position: "absolute", left: 160, right: 160, top: H * 0.82, display: "flex", justifyContent: "center", transform: `translateY(${(1 - Math.min(1, (t - ch.start) / 0.12)) * 24}px)` }}>
        <div style={{ background: THEME.capBg, borderRadius: 22, padding: "12px 30px", fontFamily: fam, fontWeight: 700, fontSize: 50, color: THEME.capColor, textAlign: "center", lineHeight: 1.15, borderBottom: `6px solid ${THEME.capAccent}` }}>
          {ch.ws.map((w, i) => (<span key={i} style={{ color: w === curW ? THEME.capAccent : THEME.capColor, marginRight: 14 }}>{clean(w.w)}</span>))}
        </div>
      </div>
    );
  }
  if (THEME.cap === "doc") {
    // documentary subtitle: serif, no box, the spoken word in the accent colour
    return (
      <div style={{ position: "absolute", left: W * 0.08, right: W * 0.08, top: H * (H > W ? 0.68 : 0.83), textAlign: "center", opacity: Math.min(1, (t - ch.start) / 0.1 + 0.3), fontFamily: SERIF, fontWeight: 800, fontSize: H > W ? 66 : 58, color: THEME.capColor, lineHeight: 1.2, WebkitTextStroke: `9px ${THEME.capStroke}`, paintOrder: "stroke fill", textShadow: "0 4px 14px rgba(0,0,0,.55)" }}>
        {ch.ws.map((w, i) => (<span key={i} style={{ color: w === curW ? THEME.capAccent : THEME.capColor }}>{w.w}{i < ch.ws.length - 1 ? " " : ""}</span>))}
      </div>
    );
  }
  if (THEME.cap === "top") {
    return (
      <div style={{ position: "absolute", left: 60, right: 60, top: H * 0.07, textAlign: "center", transform: `scale(${pop})` }}>
        {ch.ws.map((w, i) => (<span key={i} style={{ display: "inline-block", fontFamily: fam, fontStyle: "italic", fontWeight: 800, fontSize: 92, color: w === curW ? THEME.capAccent : THEME.capColor, marginRight: 22, textShadow: `0 4px 0 ${THEME.capStroke}, 0 0 24px ${THEME.capStroke}`, lineHeight: 1.1 }}>{clean(w.w)}</span>))}
      </div>
    );
  }
  if (THEME.cap === "type") {
    return (
      <div style={{ position: "absolute", left: 0, right: 0, top: H * 0.83, display: "flex", justifyContent: "center" }}>
        <div style={{ background: THEME.capBg, padding: "14px 30px", fontFamily: fam, fontWeight: 700, fontSize: 70, color: THEME.capColor, letterSpacing: 2, textTransform: "lowercase", border: `4px solid ${THEME.capAccent}` }}>
          {ch.ws.map((w) => clean(w.w)).join(" ")}<span style={{ color: THEME.capAccent }}>{Math.floor(t * 3) % 2 ? "_" : " "}</span>
        </div>
      </div>
    );
  }
  if (THEME.cap === "stack") {
    return (
      <div style={{ position: "absolute", left: 56, top: H * 0.66, textAlign: "left", transform: `translateX(${(1 - Math.min(1, (t - ch.start) / 0.1)) * -60}px)` }}>
        {ch.ws.map((w, i) => (<div key={i} style={{ fontFamily: fam, fontWeight: 800, fontSize: 104, textTransform: "uppercase", lineHeight: 0.98, color: w === curW ? THEME.capAccent : THEME.capColor, textShadow: `5px 5px 0 ${THEME.capStroke}`, WebkitTextStroke: `3px ${THEME.capStroke}` }}>{clean(w.w)}</div>))}
      </div>
    );
  }
  return (
    <div style={{ position: "absolute", left: 50, right: 50, top: H * 0.76, textAlign: "center", transform: `scale(${pop})` }}>
      {ch.ws.map((w, i) => (
        <span key={i} style={{ display: "inline-block", fontFamily: DISPLAY, fontWeight: 700, fontSize: 84, textTransform: "uppercase", color: w === curW ? THEME.capAccent : THEME.capColor, WebkitTextStroke: `14px ${THEME.capStroke}`, paintOrder: "stroke", marginRight: 20, letterSpacing: 1, lineHeight: 1.12, textShadow: "0 8px 0 rgba(0,0,0,0.35)" }}>
          {clean(w.w)}
        </span>
      ))}
    </div>
  );
};

export const MapVideo: React.FC<{ story: Story }> = ({ story }) => {
  applyTheme((story as any).theme);
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const beats = story.beats;
  const files = Array.from(new Set([story.basemap, ...beats.map((b) => b.basemap).filter((x): x is string => !!x)]));
  const geos = useGeos(files);
  const idx = beatAt(beats, t);
  let activeMap = story.basemap;
  for (let i = 0; i <= idx; i++) if (beats[i].basemap) activeMap = beats[i].basemap!;
  const geo = geos ? geos[activeMap] : null;
  const beat = beats[idx];
  const prevBeat = beats[idx - 1];
  const tIn = t - beat.start;
  const len = beat.end - beat.start;
  const mode = beat.mode ?? "map";
  const modeChanged = prevBeat && (prevBeat.mode ?? "map") !== mode;

  let cam: CamState | undefined;
  if (mode === "map" && geo) {
    const camDef = beat.camera ?? prevMapCamera(beats, idx) ?? { center: [0, 20] as LonLat, zoom: 1 };
    cam = cameraAt(modeChanged ? undefined : prevMapCamera(beats, idx), camDef, tIn, len, frame);
    cam = diveCam(cam, story, t);
  }
  const flash = modeChanged ? interpolate(tIn, [0, 0.12], [0.85, 0], clamp) : 0;
  const yearS = beat.year ? spring({ frame: tIn * fps, fps, config: { damping: 11, stiffness: 140 } }) * interpolate(tIn, [1.9, 2.3], [1, 0], clamp) * mapInkOpacity(story, t) : 0;
  // a full-screen picture that has finished fading in hides the map completely: no need to paint it
  const covered = ((story as any).scenes ?? []).some((q: any) => t > q.t0 + (q.fade ?? 0.7) + 0.05 && t < q.t1 - (q.fade ?? 0.7) - 0.05);
  const hidden3D = coveredBy3D(story, t), ink = mapInkOpacity(story, t);
  const rewindOn = beat.rewind && tIn > len - 0.9;

  return (
    <AbsoluteFill style={{ backgroundColor: "#4B7282", overflow: "hidden" }}>
      {!covered && !hidden3D && mode === "map" && geo && cam && <MapLayer geo={geo} cam={cam} highlights={activeHighlights(beats, idx, t)} fps={fps} sat={story.satellite} />}
      {mode === "globe" && beat.globe && (
        <Img src={staticFile(`${beat.globe.dir}/f_${String(Math.min(beat.globe.frames - 1, Math.max(0, Math.round((tIn / Math.max(0.001, len)) * (beat.globe.frames - 1))))).padStart(3, "0")}.jpg`)} style={{ position: "absolute", inset: 0, width: W, height: H }} />
      )}
      {mode === "scene" && <SceneBg env={beat.env ?? "field"} t={tIn} bgImage={beat.bgImage} />}
      {mode === "card" && (
        <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 40%, #efe2c0, #c9b48a)", alignItems: "center", justifyContent: "center" }}>
          <div style={{ fontFamily: SERIF, fontWeight: 900, fontSize: 120, color: "#1d1d1d", textAlign: "center", padding: 80, lineHeight: 1.05, transform: `scale(${spring({ frame: tIn * fps, fps, config: { damping: 12 } })})` }}>{beat.title}</div>
          {beat.subtitle && <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 56, color: "#4a3a22" }}>{beat.subtitle}</div>}
        </AbsoluteFill>
      )}

      <svg width={W} height={H} style={{ position: "absolute", inset: 0, opacity: hidden3D ? 0 : 1 }}>
        {cam &&
          (beat.overlays ?? []).map((o, i) => {
            const a = interpolate(tIn, [o.t ?? 0, (o.t ?? 0) + 0.4], [0, 1], clamp);
            if (a <= 0) return null;
            return (
              <g key={"ov" + i} transform={camTransform(cam!)} opacity={a}>
                {o.fill && <path d={o.d} fill={o.fill} fillOpacity={(o.fillOpacity ?? 0.9) * (o.pulse ? 0.75 + 0.25 * Math.sin(tIn * 6) : 1)} stroke="none" />}
                {!o.noStroke && <path d={o.d} fill="none" stroke="#161616" strokeWidth={(o.width ?? 6) + 5} vectorEffect="non-scaling-stroke" strokeLinejoin="round" />}
                {!o.noStroke && <path d={o.d} fill="none" stroke={o.color ?? "#FFE14D"} strokeWidth={o.width ?? 6} strokeDasharray={o.solid ? undefined : "16 10"} vectorEffect="non-scaling-stroke" strokeLinejoin="round" />}
              </g>
            );
          })}
        {cam && (beat.routes ?? []).map((r, i) => <RouteView key={i} r={r} tIn={tIn} cam={cam!} frame={frame} />)}
        {cam &&
          (beat.pins ?? []).map((p, i) => {
            if (tIn < (p.t ?? 0)) return null;
            const [x, y] = geoToScreen(cam!, p.at);
            const s = spring({ frame: (tIn - (p.t ?? 0)) * fps, fps, config: { damping: 9, stiffness: 180 } }) * (p.size ?? 1);
            const side = p.labelSide ?? "right";
            const lx = side === "right" ? 70 : side === "left" ? -70 : 0;
            const ly = side === "top" ? -150 : side === "bottom" ? 70 : -30;
            return (
              <g key={i} transform={`translate(${x} ${y}) scale(${s})`}>
                {p.icon ? <g transform="scale(0.9)"><Icon icon={p.icon} frame={frame} /></g> : <circle r={16} fill="#FFE14D" stroke="#161616" strokeWidth={5} />}
                {p.label && (
                  <text x={lx} y={ly} textAnchor={side === "right" ? "start" : side === "left" ? "end" : "middle"} fontFamily={SERIF} fontWeight={800} fontSize={46} fill="#fff" stroke="#161616" strokeWidth={9} paintOrder="stroke">
                    {p.label}
                  </text>
                )}
              </g>
            );
          })}
        {(beat.props ?? []).map((pr, i) => {
          if (tIn < (pr.t ?? 0)) return null;
          let [x, y] = mode === "map" && cam && pr.at ? geoToScreen(cam, pr.at) : [(pr.x ?? 0.5) * W, (pr.y ?? 0.7) * H];
          if (pr.moveTo) {
            const mp = easeIO(interpolate(tIn, [pr.moveStart ?? 0.3, pr.moveEnd ?? 1.5], [0, 1], clamp));
            const [x2, y2] = mode === "map" && cam ? geoToScreen(cam, pr.moveTo as LonLat) : [(pr.moveTo[0] as number) * W, (pr.moveTo[1] as number) * H];
            x += (x2 - x) * mp;
            y += (y2 - y) * mp;
          }
          const fadeS = pr.fade !== undefined ? interpolate(tIn, [pr.fade, pr.fade + 0.25], [1, 0], clamp) : 1;
          if (fadeS <= 0) return null;
          const s = spring({ frame: (tIn - (pr.t ?? 0)) * fps, fps, config: { damping: 9, stiffness: 180 } }) * (pr.size ?? 1) * (mode === "scene" ? 1.6 : 1) * fadeS;
          const n = pr.count ?? 1;
          return (
            <g key={i}>
              {Array.from({ length: n }).map((_, k) => {
                const ox = n > 1 ? ((k % 4) - 1.5) * 70 : 0;
                const oy = n > 1 ? Math.floor(k / 4) * 50 : 0;
                const ks = n > 1 ? spring({ frame: (tIn - (pr.t ?? 0)) * fps - k * 3, fps, config: { damping: 9 } }) : 1;
                return (
                  <g key={k} transform={`translate(${x + ox * s} ${y + oy * s}) scale(${s * ks})`}>
                    <Icon icon={pr.icon} frame={frame} />
                  </g>
                );
              })}
              {pr.label && (
                <text x={x} y={y + 64 * s} textAnchor="middle" fontFamily={SERIF} fontWeight={900} fontSize={56} fill="#FFE14D" stroke="#161616" strokeWidth={10} paintOrder="stroke">
                  {pr.label}
                </text>
              )}
            </g>
          );
        })}
        {/* characters: sorted by screen y so nearer ones overlap farther ones */}
        {[...(beat.characters ?? [])]
          .sort((a, b) => (a.y ?? 0) - (b.y ?? 0))
          .map((c, i) => (
            <CharacterView key={c.id + i} c={c} story={story} beat={beat} prevBeat={prevBeat} nextBeat={beats[idx + 1]} tIn={tIn} cam={cam} scene={mode === "scene"} />
          ))}
        {beat.callout && tIn >= (beat.callout.t ?? 0) && (() => {
          const co = beat.callout!;
          const [px, py] = co.at && cam ? geoToScreen(cam, co.at) : [(co.x ?? 0.5) * W, (co.y ?? 0.4) * H];
          const s = spring({ frame: (tIn - (co.t ?? 0)) * fps, fps, config: { damping: 11 } });
          const halfW = Math.max(160, co.text.length * 44 * 0.6 + 64) / 2;
          const bx = Math.min(W - 30 - halfW, Math.max(30 + halfW, px));
          const by = Math.max(170, py - 230);
          return (
            <g opacity={s}>
              <path d={`M ${bx} ${by + 40} Q ${bx + 60} ${(by + py) / 2} ${px} ${py - 26}`} fill="none" stroke="#FFE14D" strokeWidth={9} strokeLinecap="round" />
              <path d={`M ${px - 16} ${py - 46} L ${px} ${py - 20} L ${px + 18} ${py - 42}`} fill="none" stroke="#FFE14D" strokeWidth={9} strokeLinecap="round" strokeLinejoin="round" />
              <g transform={`translate(${bx} ${by}) scale(${s})`}>
                <Bubble text={co.text} style="badge" s={1} />
              </g>
            </g>
          );
        })()}
      </svg>

      {mode === "map" && geo && cam && ink > 0 && <MapLabels geo={geo} cam={cam} highlights={activeHighlights(beats, idx, t)} fps={fps} />}

      {beat.year && yearS > 0.01 && (
        <AbsoluteFill style={{ alignItems: "center", top: H * 0.09, height: 260 }}>
          <div style={{ fontFamily: SERIF, fontWeight: 900, fontSize: 210, color: "rgba(255,255,255,0.92)", WebkitTextStroke: "6px #161616", transform: `scale(${yearS})`, textShadow: "0 12px 0 rgba(0,0,0,0.3)" }}>{beat.year}</div>
        </AbsoluteFill>
      )}

      <Rain story={story} t={t} />
      {(beat.bigText ?? []).map((bt, i) => {
        const s0 = spring({ frame: (tIn - (bt.t ?? 0)) * fps, fps, config: { damping: 10, stiffness: 160 } });
        if (tIn < (bt.t ?? 0)) return null;
        const out = interpolate(tIn, [len - 0.25, len], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) * ink;
        return (
          <PopTitle key={"bt" + i} text={bt.text} x={(bt.x ?? 0.5) * W} y={(bt.y ?? 0.22) * H} size={bt.size ?? 120} color={bt.color ?? "#ffffff"} scale={s0} rotate={bt.rotate ?? -10} opacity={out} />
        );
      })}

      <FullScenes story={story} t={t} />
      <Infographics story={story} t={t} />
      <ClipScenes story={story} t={t} />
      <Scenes3D story={story} t={t} />
      <StructOverlay story={story} t={t} />
      <Captions story={story} t={t} />

      {rewindOn && (
        <AbsoluteFill style={{ background: "repeating-linear-gradient(0deg, rgba(255,255,255,0.08) 0 3px, rgba(0,0,0,0.12) 3px 7px)", mixBlendMode: "screen" }}>
          <div style={{ position: "absolute", top: 120, left: 70, fontFamily: DISPLAY, fontWeight: 700, fontSize: 110, color: "#fff", textShadow: "4px 0 #ff2a6d, -4px 0 #05d9e8", opacity: frame % 10 < 6 ? 1 : 0.5 }}>◀◀ REWIND</div>
        </AbsoluteFill>
      )}
      {flash > 0 && <AbsoluteFill style={{ backgroundColor: "#fff", opacity: flash }} />}

      {story.voice && <Audio src={staticFile(story.voice)} volume={story.voiceGain ?? 1} />}
      {story.music && <Audio src={staticFile(story.music)} volume={story.musicGain ?? 0.12} loop />}
      {(story.sfx ?? []).map((s, i) => (
        <Sequence key={i} from={Math.round(s.t * fps)} layout="none">
          <Audio src={staticFile(`sfx/${s.file}`)} volume={s.gain ?? 0.7} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
