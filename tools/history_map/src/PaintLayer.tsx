import React, { useLayoutEffect, useRef, useState } from "react";
import { cancelRender, continueRender, delayRender, interpolate, staticFile } from "remotion";
import { CamState, Geo, H, W, WORLD } from "./geo";

type Lit = { fill: string; pulse?: boolean; regs: Geo["regions"]; appear: number; t: number };
type Pt = [number, number] | null;
type Ring = { p: Path2D; x0: number; y0: number; x1: number; y1: number };
type Assets = { trees: Pt[]; local: { per: number; pts: Pt[] }[]; tex: HTMLImageElement; waves: HTMLImageElement };

const img = (src: string) => new Promise<HTMLImageElement>((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error("image " + src)); i.src = staticFile(src); });
let assets: Promise<Assets> | null = null;
const loadAssets = () => (assets ??= Promise.all([
  fetch(staticFile("sat/trees.json")).then((r) => r.json()),
  fetch(staticFile("sat/trees_local.json")).then((r) => (r.ok ? r.json() : [])).catch(() => []),
  img("sat/paint_land.jpg"), img("sat/waves.png"),
]).then(([trees, local, tex, waves]) => ({ trees, local, tex, waves })));

// each outline is split into rings with a bounding box, so only what the camera sees is drawn
const ringCache = new Map<string, Ring[]>();
const rings = (d: string): Ring[] => {
  let r = ringCache.get(d);
  if (!r) {
    r = d.split(/(?=M)/).filter((s) => s.length > 3).map((s) => {
      const n = (s.match(/-?\d*\.?\d+(?:e-?\d+)?/g) ?? []).map(Number);
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      for (let i = 0; i + 1 < n.length; i += 2) { x0 = Math.min(x0, n[i]); x1 = Math.max(x1, n[i]); y0 = Math.min(y0, n[i + 1]); y1 = Math.max(y1, n[i + 1]); }
      return { p: new Path2D(s), x0, y0, x1, y1 };
    });
    ringCache.set(d, r);
  }
  return r;
};
const pool: Record<string, HTMLCanvasElement> = {};
const buf = (k: string, w: number, h: number) => {
  const c = (pool[k] ??= Object.assign(document.createElement("canvas"), { width: w, height: h }));
  const g = c.getContext("2d")!; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = "source-over"; g.filter = "none"; g.clearRect(0, 0, w, h);
  return g;
};

/** Hand-painted look: vector coast (always sharp) + painted land texture + glowing shore + level-of-detail trees.
 *  Drawn on a canvas: same picture as the first SVG version, but many times faster to render. */
const draw = (g: CanvasRenderingContext2D, geo: Geo, cam: CamState, lit: Lit[], A: Assets) => {
  const z = cam.z, vx = cam.cx - W / 2 / z, vy = cam.cy - H / 2 / z, m = 45 / z;
  const seen = (r: Ring) => r.x1 > vx - m && r.x0 < vx + W / z + m && r.y1 > vy - m && r.y0 < vy + H / z + m;
  const join = (rs: Ring[]) => { const p = new Path2D(); rs.forEach((r) => p.addPath(r.p)); return p; };
  const view = (c: CanvasRenderingContext2D, k = 1) => c.setTransform(z * k, 0, 0, z * k, (W / 2 - cam.cx * z) * k, (H / 2 - cam.cy * z) * k);
  const land = join(rings(geo.landD).filter(seen));
  // coasts of the neighbouring world copy near the date line: their shore glow must reach over the edge
  [-WORLD, WORLD].forEach((dx) => rings(geo.landD).forEach((r) => { if (seen({ ...r, x0: r.x0 + dx, x1: r.x1 + dx })) land.addPath(r.p, new DOMMatrix([1, 0, 0, 1, dx, 0])); }));
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.imageSmoothingQuality = "high";
  // sea
  g.save(); g.scale(W, H);
  const sea = g.createRadialGradient(0.5, 0.45, 0, 0.5, 0.45, 0.78);
  sea.addColorStop(0, "#2F6E9E"); sea.addColorStop(0.65, "#275F8C"); sea.addColorStop(1, "#1C4669"); g.fillStyle = sea; g.fillRect(0, 0, 1, 1); g.restore();
  g.globalAlpha = 0.35; g.drawImage(A.waves, 0, 0, W, H); g.globalAlpha = 1;
  // shore glow: stroked and blurred at a fraction of the size, then enlarged
  const glow = (col: string, w: number, sd: number, q: number) => {
    const a = buf("a" + q, W / q, H / q); view(a, 1 / q); a.lineJoin = "round"; a.strokeStyle = col; a.lineWidth = w / z; a.stroke(land);
    const b = buf("b" + q, W / q, H / q); b.filter = `blur(${sd / q}px)`; b.drawImage(a.canvas, 0, 0);
    g.globalAlpha = 0.75; g.drawImage(b.canvas, 0, 0, W, H); g.globalAlpha = 1;
  };
  glow("#6FB9D6", 30, 9, 4); glow("#BFE6EE", 8, 5, 2);
  // land texture + borders, masked by the coast
  const l = buf("land", W, H); view(l); l.fillStyle = "#6f7232"; l.fill(land); l.globalCompositeOperation = "source-atop"; l.imageSmoothingQuality = "high";
  const k = A.tex.width / WORLD, sx = Math.max(0, (vx + WORLD / 2) * k - 1), sy = Math.max(0, (vy + WORLD / 2) * k - 1);
  const sw = Math.min(A.tex.width - sx, (W / z) * k + 2), sh = Math.min(A.tex.height - sy, (H / z) * k + 2);
  l.drawImage(A.tex, sx, sy, sw, sh, sx / k - WORLD / 2, sy / k - WORLD / 2, sw / k, sh / k);
  l.strokeStyle = "rgba(107,74,34,0.6)"; l.lineWidth = 1.8 / z; l.setLineDash([8 / z, 5 / z]);
  geo.regions.forEach((r) => { const v = rings(r.d).filter(seen); if (v.length) l.stroke(join(v)); });
  l.setLineDash([]);
  g.drawImage(l.canvas, 0, 0);
  view(g); g.lineJoin = "round"; g.strokeStyle = "rgba(240,230,196,0.9)"; g.lineWidth = 2.2 / z; g.stroke(land); g.setTransform(1, 0, 0, 1, 0, 0);
  // trees: the array order is random, so "the first N" is an even thinning: constant on-screen density at every zoom
  const s = Math.min(1.9, 0.75 + 0.16 * Math.log2(Math.max(1, z)) + (z > 6 ? (z - 6) * 0.03 : 0));
  const shadow = new Path2D(), dark = new Path2D(), light = new Path2D();
  const put = (list: Pt[], n: number) => {
    const N = Math.min(list.length, Math.ceil(n));
    for (let i = 0; i < N; i++) {
      const q = list[i]; if (!q) continue;
      const x = (q[0] - cam.cx) * z + W / 2, y = (q[1] - cam.cy) * z + H / 2;
      if (x < -20 || x > W + 20 || y < -20 || y > H + 20) continue;
      const f = s * (0.8 + ((i * 37) % 10) / 22) * Math.min(1, (n - i) / (0.15 * n)); // newest trees grow in, never pop
      const w = 4.2 * f, h = 11 * f;
      shadow.moveTo(x, y); shadow.lineTo(x + w * 2.6, y - h * 0.22); shadow.lineTo(x + w * 2, y + h * 0.2); shadow.closePath();
      dark.moveTo(x - w, y); dark.quadraticCurveTo(x - w * 0.9, y - h * 0.6, x, y - h); dark.quadraticCurveTo(x + w * 0.9, y - h * 0.6, x + w, y); dark.quadraticCurveTo(x, y + h * 0.18, x - w, y); dark.closePath();
      light.moveTo(x - w * 0.75, y - h * 0.12); light.quadraticCurveTo(x - w * 0.7, y - h * 0.55, x, y - h * 0.92); light.quadraticCurveTo(x - w * 0.05, y - h * 0.4, x - w * 0.75, y - h * 0.12); light.closePath();
    }
  };
  put(A.trees, 1500 * z * z);
  // dense local lists (when the project has them) take over once the camera is close, at the same on-screen density
  if (z > 7) A.local.forEach((t) => { const need = (1500 * z * z * t.pts.length) / t.per; if (need < t.pts.length * 6) put(t.pts, need * Math.min(1, (z - 7) / 6)); });
  g.globalAlpha = 0.3; g.fillStyle = "#1E240C"; g.fill(shadow); g.globalAlpha = 1; g.fillStyle = "#3C5222"; g.fill(dark); g.fillStyle = "#6F8A35"; g.fill(light);
  // highlighted countries
  lit.forEach(({ fill, pulse, regs, appear, t }) => {
    const rs = regs.map((r) => rings(r.d).filter(seen)).filter((v) => v.length).map(join);
    if (!rs.length || appear <= 0) return;
    const flash = pulse === false ? 0 : interpolate(t, [0.1, 0.35, 0.9], [0, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const c = buf("lit", W, H); view(c); c.fillStyle = "#000"; c.fill(land); c.globalCompositeOperation = "source-in";
    const u = new Path2D(); rs.forEach((p) => u.addPath(p)); c.fillStyle = fill; c.fill(u);
    g.globalAlpha = appear * (0.62 + 0.2 * flash); g.drawImage(c.canvas, 0, 0);
    g.globalAlpha = appear * 0.95; view(g); g.lineJoin = "miter"; g.strokeStyle = "#FFF6DC"; g.lineWidth = 2.8 / z; rs.forEach((p) => g.stroke(p)); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1;
  });
  // vignette
  g.save(); g.scale(W, H);
  const v = g.createRadialGradient(0.5, 0.48, 0, 0.5, 0.48, 0.75); v.addColorStop(0.65, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,0.28)"); g.fillStyle = v; g.fillRect(0, 0, 1, 1); g.restore();
};

/** The world repeats: a camera that crosses the date line sees the next copy, joined without a seam. */
const paint = (g: CanvasRenderingContext2D, geo: Geo, cam: CamState, lit: Lit[], A: Assets) => {
  const left = cam.cx - W / 2 / cam.z, right = cam.cx + W / 2 / cam.z;
  const k0 = Math.floor(left / WORLD + 0.5), k1 = Math.floor(right / WORLD + 0.5);
  draw(g, geo, { ...cam, cx: cam.cx - k0 * WORLD }, lit, A);
  for (let k = k0 + 1; k <= k1; k++) {
    const x = Math.round(((k - 0.5) * WORLD - cam.cx) * cam.z + W / 2);
    const c = buf("copy", W, H);
    draw(c, geo, { ...cam, cx: cam.cx - k * WORLD }, lit, A);
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1;
    g.drawImage(c.canvas, x, 0, W - x, H, x, 0, W - x, H);
    if (x > 8 && x < W - 8) g.drawImage(g.canvas, x - 7, 0, 4, H, x - 3, 0, 6, H); // hides the outline of land cut at 180°
  }
};

export const PaintLayer: React.FC<{ geo: Geo; cam: CamState; lit: Lit[] }> = ({ geo, cam, lit }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const [A, setA] = useState<Assets | null>(null);
  const [handle] = useState(() => delayRender("Loading painted map"));
  useLayoutEffect(() => { loadAssets().then(setA).catch(cancelRender); }, []);
  useLayoutEffect(() => {
    if (!A || !ref.current) return;
    paint(ref.current.getContext("2d")!, geo, cam, lit, A);
    continueRender(handle);
  });
  return <canvas ref={ref} width={W} height={H} style={{ position: "absolute", inset: 0 }} />;
};
