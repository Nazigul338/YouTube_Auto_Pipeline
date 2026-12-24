import { geoArea, geoCentroid, geoMercator, geoPath } from "d3-geo";
import { useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, staticFile } from "remotion";
import type { Camera, LonLat } from "./types";

// 16:9 by default; REMOTION_ASPECT=9x16 (env, read by Remotion) renders the vertical version of the same engine.
const TALL = process.env.REMOTION_ASPECT === "9x16";
export const W = TALL ? 1080 : 1920;
export const H = TALL ? 1920 : 1080;
export const WORLD = 1920; // map units for 360° of longitude, independent of the frame size
export const projection = geoMercator()
  .scale(WORLD / (2 * Math.PI))
  .translate([0, 0])
  .precision(0.2);
const pathGen = geoPath(projection);

export const project = (p: LonLat): [number, number] => {
  // longitudes past ±180 continue onto the next copy of the world (e.g. -236 = the Philippines reached westwards)
  const k = Math.round(p[0] / 360);
  const r = projection([p[0] - 360 * k, p[1]]);
  return r ? [r[0] + k * WORLD, r[1]] : [0, 0];
};

// GeoJSON from GIS tools is often counter-clockwise; d3-geo needs clockwise outer rings or
// a polygon becomes "the whole world minus the country". Fix each polygon.
const fixWinding = (geom: any) => {
  if (!geom) return geom;
  const fixPoly = (rings: number[][][]) => {
    const area = geoArea({ type: "Polygon", coordinates: rings } as any);
    if (area > 2 * Math.PI) return rings.map((r) => [...r].reverse());
    return rings;
  };
  if (geom.type === "Polygon") return { ...geom, coordinates: fixPoly(geom.coordinates) };
  if (geom.type === "MultiPolygon") return { ...geom, coordinates: geom.coordinates.map(fixPoly) };
  return geom;
};

export type Region = { name: string; subj: string; partof: string; d: string; centroid: [number, number] };
export type Geo = { landD: string; regions: Region[] };

const cache: Record<string, Promise<Geo>> = {};
const load = (basemap: string): Promise<Geo> => {
  if (!cache[basemap]) {
    cache[basemap] = (async () => {
      const [land, borders] = await Promise.all([
        fetch(staticFile("basemap/land.geojson")).then((r) => r.json()),
        fetch(staticFile(basemap)).then((r) => r.json()),
      ]);
      const landFeatures = (land.features ?? [land]).map((f: any) => ({ ...f, geometry: fixWinding(f.geometry) }));
      const landD = landFeatures.map((f: any) => pathGen(f) ?? "").join(" ");
      const regions: Region[] = (borders.features ?? [])
        .filter((f: any) => f.geometry)
        .map((f: any) => {
          const fixed = { ...f, geometry: fixWinding(f.geometry) };
          const c = geoCentroid(fixed);
          return {
            name: f.properties?.NAME ?? "",
            subj: f.properties?.SUBJECTO ?? "",
            partof: f.properties?.PARTOF ?? "",
            d: pathGen(fixed) ?? "",
            centroid: project(c as LonLat),
          };
        });
      return { landD, regions };
    })();
  }
  return cache[basemap];
};

export const useGeo = (basemap: string): Geo | null => {
  const [geo, setGeo] = useState<Geo | null>(null);
  const [handle] = useState(() => delayRender("Loading map data"));
  useEffect(() => {
    load(basemap)
      .then((g) => {
        setGeo(g);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [basemap, handle]);
  return geo;
};

// ---- Camera -------------------------------------------------------------
export type CamState = { cx: number; cy: number; z: number; rot: number };

const easeInOut = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

export const camFor = (c: Camera): CamState => {
  const [x, y] = project(c.center);
  return { cx: x, cy: y, z: c.zoom, rot: 0 };
};

/**
 * Smooth camera: glides from the previous beat's framing to this one over `move` seconds
 * (log-space zoom so zoom-ins feel even), then holds with a slow push-in drift.
 * If both framings are far apart it pulls out a little mid-move (fly-to arc).
 */
export const cameraAt = (prev: Camera | undefined, cur: Camera, tInBeat: number, beatLen: number, frame: number): CamState => {
  const to = camFor(cur);
  const move = cur.move ?? 1.1;
  const driftAmt = cur.drift ?? 0.04;
  let s: CamState;
  if (!prev || tInBeat >= move) {
    s = { ...to };
  } else {
    const from = camFor(prev);
    const p = easeInOut(Math.min(1, Math.max(0, tInBeat / move)));
    const dist = Math.hypot(to.cx - from.cx, to.cy - from.cy) * Math.max(from.z, to.z);
    const arc = Math.min(0.55, dist / 2600); // pull back when travelling far
    const lz = Math.log(from.z) + (Math.log(to.z) - Math.log(from.z)) * p - arc * Math.sin(Math.PI * p);
    s = { cx: from.cx + (to.cx - from.cx) * p, cy: from.cy + (to.cy - from.cy) * p, z: Math.exp(lz), rot: 0 };
  }
  // drift after the move settles: slow push-in over the remaining beat
  const settle = prev ? move : 0;
  const rest = Math.max(0.001, beatLen - settle);
  const dp = Math.min(1, Math.max(0, (tInBeat - settle) / rest));
  s.z *= 1 + driftAmt * dp;
  if (cur.shake && tInBeat < 0.6) {
    const a = cur.shake * (1 - tInBeat / 0.6) * 6;
    s.cx += (Math.sin(frame * 2.3) * a) / s.z;
    s.cy += (Math.cos(frame * 3.1) * a) / s.z;
  }
  return s;
};

export const toScreen = (cam: CamState, p: [number, number]): [number, number] => [W / 2 + (p[0] - cam.cx) * cam.z, H * 0.5 + (p[1] - cam.cy) * cam.z];
export const geoToScreen = (cam: CamState, ll: LonLat) => toScreen(cam, project(ll));
export const camTransform = (cam: CamState) => `translate(${W / 2} ${H * 0.5}) scale(${cam.z}) translate(${-cam.cx} ${-cam.cy})`;

// Load several period basemaps at once (for stories that span eras).
export const useGeos = (files: string[]): Record<string, Geo> | null => {
  const [geos, setGeos] = useState<Record<string, Geo> | null>(null);
  const [handle] = useState(() => delayRender("Loading map data"));
  const key = files.join("|");
  useEffect(() => {
    Promise.all(files.map((f) => load(f)))
      .then((gs) => {
        const out: Record<string, Geo> = {};
        files.forEach((f, i) => (out[f] = gs[i]));
        setGeos(out);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [key, handle]);
  return geos;
};
