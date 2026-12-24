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
