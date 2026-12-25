import React from "react";
import { AbsoluteFill, interpolate, useVideoConfig } from "remotion";
import { THEME } from "./theme";

// Visual "structure" layer: intro / progress / frame / outro, chosen per video via theme.struct.
export const StructOverlay: React.FC<{ story: any; t: number }> = ({ story, t }) => {
  const { width: W, height: H } = useVideoConfig();
  const S = (THEME as any).struct ?? {};
  const acc = THEME.capAccent, ink = THEME.capColor;
  const dur: number = story.durationSec;
  const beats: any[] = story.beats ?? [];
  const title = String(story.title ?? "").toUpperCase();
  const els: React.ReactNode[] = [];
  const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
  const portrait = H > W;

  // INTRO
  if (S.intro === "title" && t < 2.2) {
    const a = interpolate(t, [0, 0.25, 1.6, 2.2], [0, 1, 1, 0], clamp);
    els.push(<AbsoluteFill key="i" style={{ opacity: a, background: "linear-gradient(180deg, rgba(0,0,0,0.65), rgba(0,0,0,0) 55%)" }}>
      <div style={{ position: "absolute", top: H * 0.035, width: "100%", textAlign: "center", fontFamily: "Oswald, Impact, sans-serif", fontWeight: 700, fontSize: portrait ? 120 : 110, letterSpacing: 8, color: ink, textShadow: "0 6px 20px rgba(0,0,0,.7)", transform: `scale(${1 + (1 - a) * 0.08})` }}>{title}</div>
      <div style={{ position: "absolute", top: H * 0.035 + (portrait ? 150 : 135), left: "50%", width: interpolate(t, [0, 0.8], [0, 360], clamp), height: 6, background: acc, transform: "translateX(-50%)" }} />
    </AbsoluteFill>);
  }
  if (S.intro === "lower" && t > 0.4 && t < 3.4) {
    const x = interpolate(t, [0.4, 0.9, 2.9, 3.4], [-W, 0, 0, -W], clamp);
    els.push(<div key="i" style={{ position: "absolute", left: 0, top: H * 0.045, transform: `translateX(${x}px)`, background: acc, color: "#111", padding: "18px 44px 18px 40px", fontFamily: "Oswald, Impact, sans-serif", fontWeight: 700, fontSize: 74, letterSpacing: 4, borderRadius: "0 12px 12px 0", boxShadow: "0 8px 24px rgba(0,0,0,.45)" }}>{title}</div>);
  }
  if (S.intro === "wipe" && t < 1.3) {
    const x = interpolate(t, [0, 1.0], [0, W * 1.1], clamp);
    els.push(<div key="i" style={{ position: "absolute", left: x - W * 0.06, top: 0, width: W * 0.06, height: H, background: acc, opacity: interpolate(t, [0, 0.2, 1.1, 1.3], [0, 0.9, 0.9, 0], clamp) }} />);
  }

  // PROGRESS
  const cur = Math.max(0, beats.findIndex((b) => b.end != null ? t < b.end : true));
  if (S.progress === "steps") {
    const st: number[] = story.steps ?? [];
    const k = st.filter((x) => t >= x).length;
    if (k > 0) els.push(<div key="p" style={{ position: "absolute", right: 40, top: 34, display: "flex", gap: 12, opacity: interpolate(t, [st[0], st[0] + 0.5], [0, 1], clamp) }}>
      {st.map((x, i) => { const on = i < k, now = i === k - 1; return <div key={i} style={{ width: 54, height: 54, borderRadius: 99, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "MapDisplay, sans-serif", fontWeight: 700, fontSize: 32,
        background: now ? acc : on ? "#2F7F5B" : "rgba(10,35,45,.55)", color: now ? "#1b1410" : "#fff", border: "4px solid #0B2A33", transform: `scale(${now ? 1.12 + 0.05 * Math.sin(t * 4) : 1})` }}>{on && !now ? "✓" : i + 1}</div>; })}
    </div>);
  }
  // SHIP'S LOG (video 21): day counter + how many ships are left. story.log = [{t, day, ships}], day runs evenly between the points
  if (S.progress === "bitacora") {
    const lg: { t: number; day: number; ships: number }[] = (story as any).log ?? [];
    const k = lg.filter((x) => t >= x.t).length - 1;
    if (k >= 0) {
      const a0 = lg[k], b0 = lg[k + 1];
      const day = Math.round(b0 ? a0.day + (b0.day - a0.day) * Math.min(1, (t - a0.t) / Math.max(0.01, b0.t - a0.t)) : a0.day);
      const total = lg[0].ships;
      const lost = lg.filter((x, i) => i > 0 && x.ships < lg[i - 1].ships);
      els.push(<div key="p" style={{ position: "absolute", right: 36, top: 30, opacity: interpolate(t, [lg[0].t, lg[0].t + 0.6, dur - 1.6, dur - 0.9], [0, 1, 1, 0], clamp), background: "rgba(12,26,42,.80)", border: `2px solid ${acc}`, borderRadius: 10, padding: "10px 18px 10px", fontFamily: "MapSerif, serif", color: "#FFF6E2", width: 262 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}><span style={{ fontSize: 24, letterSpacing: 3, color: acc, fontWeight: 700 }}>DÍA</span><span style={{ fontSize: 46, fontWeight: 800, lineHeight: 1, fontVariantNumeric: "tabular-nums" }}>{day}</span></div>
        <div style={{ display: "flex", gap: 7, marginTop: 8 }}>{Array.from({ length: total }, (_, i) => {
          const li = total - 1 - i, when = lost[li]?.t ?? 1e9, q = interpolate(t, [when, when + 0.7], [0, 1], clamp), pop = when < t && t < when + 1.2 ? 1 + 0.35 * Math.sin(Math.PI * Math.min(1, (t - when) / 1.2)) : 1;
          return <svg key={i} width={40} height={38} viewBox="0 0 40 38" style={{ transform: `scale(${pop})` }}>
            <g opacity={1 - 0.68 * q}><path d="M3 25 H37 L32 34 H9 Z" fill="#8A5A34" stroke="#FFF6E2" strokeWidth={1.5} /><path d="M20 3 V25" stroke="#FFF6E2" strokeWidth={2} /><path d="M12 6 Q24 13 12 21 L29 21 Q36 13 29 6 Z" fill="#FFF1CF" /></g>
            {q > 0 && <path d="M6 5 L34 33 M34 5 L6 33" stroke="#E2543B" strokeWidth={4} strokeLinecap="round" opacity={q} />}
          </svg>; })}</div>
      </div>);
    }
  }
  // REACTOR LOG (video 22): time of that night + thermal power as a line that draws itself. story.power = [{t, time, mw, end}]
  if (S.progress === "potencia") {
    const pw: { t: number; time: string; mw: number; end?: number; over?: boolean; clockAt?: number }[] = (story as any).power ?? [];
    const k = pw.filter((x) => t >= x.t).length - 1;
    if (k >= 0 && t < (pw[pw.length - 1].end ?? dur)) {
      const now = pw[k], end = pw[pw.length - 1].end ?? dur, red = now.over || now.mw < 100;
      const X = (i: number) => 14 + (i * 372) / (pw.length - 1), Y = (mw: number) => 150 - (Math.min(mw, 3400) / 3400) * 120;
      let d = `M${X(0)} ${Y(pw[0].mw)}`;
      for (let i = 1; i <= k; i++) {
        const q = i < k ? 1 : interpolate(t, [pw[i].t, pw[i].t + 0.9], [0, 1], clamp), y = pw[i].over ? 2 : Y(pw[i].mw);
        d += ` L${X(i - 1) + (X(i) - X(i - 1)) * q} ${Y(pw[i - 1].mw) + (y - Y(pw[i - 1].mw)) * q}`;
      }
      els.push(<div key="p" style={{ position: "absolute", right: 34, top: 28, width: 470, opacity: interpolate(t, [pw[0].t, pw[0].t + 0.5, end - 0.6, end], [0, 1, 1, 0], clamp), background: "rgba(14,16,20,.86)", border: `3px solid ${red ? "#FF5A45" : acc}`, borderRadius: 8, padding: "10px 0 6px", fontFamily: "MapSerif, serif", color: "#FFF6E2" }}>
        <div style={{ display: "flex", justifyContent: "space-between", padding: "0 16px", alignItems: "baseline" }}><span style={{ fontSize: 40, fontWeight: 800, fontVariantNumeric: "tabular-nums" }}>{t >= (pw[k + 1]?.clockAt ?? 1e9) ? pw[k + 1].time : now.time}</span><span style={{ fontSize: 36, fontWeight: 800, color: red ? "#FF5A45" : acc }}>{now.over ? "▲▲▲" : `≈ ${now.mw} MW`}</span></div>
        <svg width={464} height={188} viewBox="0 0 400 162"><line x1={14} x2={386} y1={150} y2={150} stroke="#FFF6E2" strokeOpacity={0.45} strokeWidth={2} />
          <rect x={14} y={Y(700)} width={372} height={150 - Y(700)} fill="#FF5A45" opacity={0.16} /><text x={20} y={145} fontSize={17} fill="#FF9A88" fontFamily="MapSerif, serif">ZONA INESTABLE</text>
          <path d={d} fill="none" stroke={red ? "#FF5A45" : acc} strokeWidth={6} strokeLinejoin="round" strokeLinecap="round" /></svg>
        <div style={{ fontSize: 22, opacity: 0.75, textAlign: "center", letterSpacing: 2 }}>POTENCIA TÉRMICA · cifras aproximadas</div>
      </div>);
    }
  }
  if (S.progress === "bar") {
    els.push(<div key="p" style={{ position: "absolute", left: 0, top: 0, width: W * Math.min(1, t / dur), height: 10, background: acc, boxShadow: `0 0 14px ${acc}` }} />);
  }
  if (S.progress === "dots") {
    els.push(<div key="p" style={{ position: "absolute", right: 22, top: H * 0.3, display: "flex", flexDirection: "column", gap: 12 }}>
      {beats.map((_, i) => <div key={i} style={{ width: i === cur ? 16 : 10, height: i === cur ? 16 : 10, borderRadius: 99, background: i <= cur ? acc : "rgba(255,255,255,.35)", marginLeft: i === cur ? -3 : 0 }} />)}
    </div>);
  }
  if (S.progress === "ticks") {
    els.push(<div key="p" style={{ position: "absolute", left: 40, right: 40, bottom: portrait ? 90 : 40, display: "flex", gap: 6 }}>
      {beats.map((b, i) => <div key={i} style={{ flex: Math.max(0.2, ((b.end ?? dur) - b.start)), height: 8, borderRadius: 4, background: "rgba(255,255,255,.28)", overflow: "hidden" }}>
        <div style={{ width: `${Math.max(0, Math.min(1, (t - b.start) / Math.max(0.01, (b.end ?? dur) - b.start))) * 100}%`, height: "100%", background: acc }} /></div>)}
    </div>);
  }

  // FRAME
  if (S.frame === "corners") {
    const c = (st: React.CSSProperties, k: string) => <div key={k} style={{ position: "absolute", width: 90, height: 90, borderColor: acc, borderStyle: "solid", borderWidth: 0, opacity: 0.85, ...st }} />;
    els.push(c({ left: 28, top: 28, borderLeftWidth: 6, borderTopWidth: 6 }, "f1"), c({ right: 28, top: 28, borderRightWidth: 6, borderTopWidth: 6 }, "f2"), c({ left: 28, bottom: 28, borderLeftWidth: 6, borderBottomWidth: 6 }, "f3"), c({ right: 28, bottom: 28, borderRightWidth: 6, borderBottomWidth: 6 }, "f4"));
  }
  if (S.frame === "inset") {
    els.push(<div key="f" style={{ position: "absolute", inset: 18, border: `3px solid ${acc}`, opacity: 0.55, borderRadius: 14 }} />);
  }
  if (S.frame === "vignette") {
    els.push(<AbsoluteFill key="f" style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,0.5) 100%)" }} />);
  }

  // TWO CLOCKS (video 21): the ship sails west around the world and its clock falls behind the clock at home, 15° = 1 h
  const ck = (story as any).clocks as { t0: number; a: number; b: number; t1: number } | undefined;
  if (ck && t > ck.t0 && t < ck.t1) {
    const op = interpolate(t, [ck.t0, ck.t0 + 0.5, ck.t1 - 0.5, ck.t1], [0, 1, 1, 0], clamp), k = interpolate(t, [ck.a, ck.b], [0, 1], clamp);
    const R = 118, gap = Math.round(24 * k);
    const Clock = (x: number, h: number, name: string, sub: string, col: string) => (
      <g key={name} transform={`translate(${x},${H * 0.44})`}>
        <circle r={R + 12} fill="rgba(12,26,42,.86)" stroke={col} strokeWidth={6} /><circle r={R - 4} fill="#FFF6E2" />
        {Array.from({ length: 12 }, (_, i) => <line key={i} x1={0} x2={0} y1={-R + 14} y2={-R + (i % 3 ? 26 : 34)} stroke="#2A2018" strokeWidth={i % 3 ? 4 : 7} transform={`rotate(${i * 30})`} />)}
        <line x1={0} y1={12} x2={0} y2={-R * 0.52} stroke="#2A2018" strokeWidth={11} strokeLinecap="round" transform={`rotate(${h * 30})`} />
        <line x1={0} y1={16} x2={0} y2={-R * 0.76} stroke="#2A2018" strokeWidth={6} strokeLinecap="round" transform={`rotate(${(h % 1) * 360})`} /><circle r={9} fill={col} />
        <text y={-R - 34} textAnchor="middle" fontFamily="MapSerif, serif" fontWeight={800} fontSize={42} fill="#FFF6E2" stroke="#14202A" strokeWidth={9} paintOrder="stroke">{name}</text>
        <text y={R + 62} textAnchor="middle" fontFamily="MapSerif, serif" fontWeight={800} fontSize={40} fill={col} stroke="#14202A" strokeWidth={9} paintOrder="stroke">{sub}</text>
      </g>);
    els.push(<svg key="ck" width={W} height={H} style={{ position: "absolute", left: 0, top: 0, opacity: op }}>
      {Clock(W * 0.17, 12, "A BORDO", `${Math.round(360 * k)}° al oeste`, acc)}
      {Clock(W * 0.83, 12 + 24 * k, "EN CASA", gap ? `+${gap} h${gap === 24 ? " = 1 día" : ""}` : "la misma hora", "#FF8A6B")}
    </svg>);
  }

  // OUTRO
  const rem = dur - t;
  if (S.outro === "bars" && rem < 5) {
    const h = interpolate(rem, [3.8, 5], [H * 0.09, 0], clamp);
    els.push(<div key="o1" style={{ position: "absolute", left: 0, right: 0, top: 0, height: h, background: "#000" }} />, <div key="o2" style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: h, background: "#000" }} />);
  }
  if (S.outro === "vignette" && rem < 4.5) {
    els.push(<AbsoluteFill key="o" style={{ opacity: interpolate(rem, [2.5, 4.5], [1, 0], clamp), background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 35%, rgba(0,0,0,0.75) 100%)" }} />);
  }
  if (S.outro === "wipe" && rem < 1.6) {
    const x = interpolate(rem, [0.2, 1.6], [W, -W * 0.06], clamp);
    els.push(<div key="o" style={{ position: "absolute", left: x, top: 0, width: W * 0.06, height: H, background: acc, opacity: 0.9 }} />);
  }
  if (S.outro === "tint" && rem < 4) {
    els.push(<AbsoluteFill key="o" style={{ opacity: interpolate(rem, [1.5, 4], [0.35, 0], clamp), background: acc, mixBlendMode: "multiply" }} />);
  }
  return <>{els}</>;
};
