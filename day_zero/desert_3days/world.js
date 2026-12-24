// WORLD: "Stranded in the Desert" (fictional). Cast, desert set, props and the chapter builder.
const FILM = { title: 'Stranded in the Desert', chapters: [[1, 'The Shortcut'], [2, 'Stay or Walk'], [3, 'The Lake That Was Not'], [4, 'The Signal']] };
const PI = Math.PI;
const nadia = Kit.actor('Nadia', 'nadia', { top: '#1f9e94', bottom: '#3b3550', shoe: '#8a5a3a', scarf: '#7a3f8f' });
const sami = Kit.actor('Sami', 'sami', { top: '#f4c531', bottom: '#4a6fa5', shoe: '#d84a3a', cap: '#d84a3a', capFront: true, hair: '#2a1c14' });
const ortiz = Kit.actor('Ortiz', 'ortiz', { top: '#8a9a5a', bottom: '#4f4a32', shoe: '#2f2418', cap: '#6b5a34', capFront: true, collar: '#e8d9a0' });
const SCALE = new Map([[nadia, .97], [sami, .72], [ortiz, 1.05]]);
function put(ch, x, z, ry, mode = 'stand') { putIn(ch, 'desert', x, z, ry, mode); ch.g.scale.setScalar(SCALE.get(ch)); ch.g.position.y = GROUND[mode] * SCALE.get(ch); }
function act(ch, x, z, ry, p, t) { const mode = p.mode || 'stand'; put(ch, x, z, ry, mode); pose(ch, Object.assign({ mode, blink: (t * 1 + SCALE.get(ch) * 7) % 3.4 > 3.28 }, p), t); }
function go(ch, keys, t, p = {}) { const r = track(keys, t); act(ch, r.x, r.z, r.ry, Object.assign({}, p, { mode: r.moving ? 'walk' : 'stand', walk: r.phase }), t); return r; }

const DES = Kit.outdoor('desert', 300, { sky: ['#4f9fe0', '#9fd0ee', '#f8e2b4'], ground: '#e2b677', groundSize: 160 });
const G = DES.g;
Kit.light(DES, 'day');
const SKY = { noon: DES.bg, night: gradTex(['#0b1030', '#1d2458', '#4a3f6a']), dawn: gradTex(['#6b6fb8', '#f0a07a', '#ffd89a']) };
const solid = (geo, col, x, y, z, parent = G, size = 's') => { const m = part(geo, col, size); m.position.set(x, y, z); parent.add(m); return m; };
// mesas, dunes, cacti, stones
for (const [x, z, r, h, c] of [[-24, -38, 7, 8, '#b9643f'], [-8, -46, 5, 11, '#a85636'], [16, -40, 9, 6, '#c2714a'], [31, -30, 5, 9, '#b05d3c']]) {
  solid(new T.CylinderGeometry(r * .7, r, h, 9), c, x, h / 2, z, G, null); solid(new T.CylinderGeometry(r * .72, r * .74, h * .09, 9), '#e09a68', x, h * .72, z, G, null); }
for (let i = 0; i < 22; i++) { const x = ((i * 9.7) % 44) - 22, z = -9 - (i * 5.3) % 18; const d = solid(new T.SphereGeometry(1.6 + (i % 4) * .5, 16, 8), '#d9a866', x, -.25, z, G, null); d.scale.y = .28; }
const cactus = (x, z, k) => { const c = new T.Group(); c.position.set(x, 0, z); c.scale.setScalar(k); G.add(c);
  solid(capsule(.17, 1.7), '#3f8a52', 0, 1.0, 0, c, 'm');
  for (const [s, y] of [[-1, 1.05], [1, 1.35]]) { const a = solid(capsule(.1, .3), '#3f8a52', s * .32, y, 0, c); a.rotation.z = PI / 2; solid(capsule(.1, .42), '#3f8a52', s * .52, y + .3, 0, c); } };
[[-6.5, -4, 1.1], [7.5, -6, 1.35], [-11, -10, 1.5], [12, -3, .9], [-4, -12, 1.2]].forEach(a => cactus(...a));
for (let i = 0; i < 60; i++) { const x = ((i * 4.13) % 30) - 15, z = ((i * 2.71) % 14) - 8; if (Math.abs(x) < 4.5 && z > -2.5 && z < 2.5) continue; solid(new T.DodecahedronGeometry(.05 + (i % 5) * .025, 0), i % 2 ? '#a8794f' : '#8f6a4a', x, .04, z, G, null); }
const sunDisc = new T.Mesh(new T.SphereGeometry(2.2, 24, 16), new T.MeshBasicMaterial({ color: '#fff3c0', fog: false })); G.add(sunDisc);
// the car (nose toward +x)
const car = new T.Group(); G.add(car);
const RED = '#c8432f';
solid(new T.BoxGeometry(3.3, .55, 1.6), RED, 0, .66, 0, car, 'm');
solid(new T.BoxGeometry(1.75, .62, 1.52), RED, -.45, 1.22, 0, car, 'm');
for (const z of [-.77, .77]) for (const x of [-.86, -.06]) solid(new T.BoxGeometry(.7, .38, .03), '#a8d8ee', x, 1.24, z, car, null);
solid(new T.BoxGeometry(.03, .42, 1.36), '#a8d8ee', .44, 1.22, 0, car, null);
const hood = new T.Group(); hood.position.set(.46, .95, 0); car.add(hood); solid(new T.BoxGeometry(1.15, .07, 1.5), '#d9563f', .58, .02, 0, hood);
for (const x of [-1.05, 1.08]) for (const z of [-.8, .8]) { const w = solid(new T.CylinderGeometry(.36, .36, .26, 20), '#22222a', x, .36, z, car); w.rotation.x = PI / 2; const hub = solid(new T.CylinderGeometry(.14, .14, .28, 12), '#c9ccd4', x, .36, z, car, null); hub.rotation.x = PI / 2; }
for (const z of [-.5, .5]) solid(new T.BoxGeometry(.05, .14, .26), '#fff2b0', 1.66, .7, z, car, null);
const mounds = [-.8, .8].map(z => { const m = solid(new T.SphereGeometry(.62, 16, 10), '#e6bd80', -1.05, 0, z, car, null); m.scale.y = .55; return m; });
// bottles, rock X, mirror, flash, lake, plane, stars, rescue truck
const bottle = () => { const b = new T.Group(); G.add(b); solid(new T.CylinderGeometry(.065, .065, .24, 12), '#8fd0f0', 0, .12, 0, b); solid(new T.CylinderGeometry(.03, .03, .05, 8), '#2f6fd0', 0, .26, 0, b, null); return b; };
const bottles = [bottle(), bottle()];
const rocksX = []; for (let i = 0; i < 18; i++) { const s = i < 9 ? 1 : -1, u = (i % 9) / 8 - .5; rocksX.push(solid(new T.DodecahedronGeometry(.17, 0), '#4f3f3a', 3.9 + u * 2.2, .1, 1.0 + s * u * 1.9)); }
const mirror = Kit.float(part(new T.CylinderGeometry(.075, .075, .02, 16), '#e8f4ff', 's'));
const flash = Kit.float(new T.Mesh(new T.SphereGeometry(.2, 16, 10), new T.MeshBasicMaterial({ color: '#fffbe0', transparent: true, opacity: .9 })));
const lake = new T.Mesh(new T.CircleGeometry(6, 48), new T.MeshBasicMaterial({ color: '#2f9fe0', transparent: true, opacity: 0, depthWrite: false })); lake.rotation.x = -PI / 2; lake.position.set(9, .05, -6); lake.scale.y = .55; G.add(lake);
const plane = new T.Group(); G.add(plane); solid(capsule(.3, 2.0), '#f4f6fa', 0, 0, 0, plane, 'm').rotation.z = PI / 2; solid(new T.BoxGeometry(.7, .09, 3.6), '#e0762f', .1, .05, 0, plane, 'm'); solid(new T.BoxGeometry(.4, .6, .09), '#e0762f', -1.1, .4, 0, plane);
const stars = new T.Group(); G.add(stars); for (let i = 0; i < 120; i++) { const s = new T.Mesh(new T.SphereGeometry(.06 + (i % 3) * .03, 6, 4), new T.MeshBasicMaterial({ color: '#fff', fog: false })); s.position.set(((i * 7.31) % 60) - 30, 5 + (i * 3.17) % 18, -34 - (i % 5)); stars.add(s); }
const truck = new T.Group(); G.add(truck); solid(new T.BoxGeometry(2.6, .8, 1.5), '#eee8d8', 0, .85, 0, truck, 'm'); solid(new T.BoxGeometry(1.2, .7, 1.45), '#eee8d8', -.3, 1.55, 0, truck, 'm'); solid(new T.BoxGeometry(2.62, .16, 1.52), '#3f8a52', 0, .85, 0, truck, null);
for (const x of [-.85, .85]) for (const z of [-.75, .75]) solid(new T.CylinderGeometry(.42, .42, .28, 18), '#22222a', x, .42, z, truck).rotation.x = PI / 2;

Kit.sand = Array.from({ length: 14 }, () => Kit.float(new T.Mesh(new T.SphereGeometry(.07, 8, 6), new T.MeshBasicMaterial({ color: '#d9a866' }))));
// ---- everything that depends on the time of day; chapters call this first
function world(t, time, o = {}) {
  Kit.reset();
  const L = DES.lights; DES.bg = SKY[time];
  L.hemi.intensity = { noon: .82, night: .62, dawn: .7 }[time]; L.hemi.color.set({ noon: '#fff0d8', night: '#8f9ae0', dawn: '#ffd8c0' }[time]);
  L.sun.intensity = { noon: .85, night: .18, dawn: .75 }[time]; L.sun.color.set({ noon: '#fff4d8', night: '#9fb0ff', dawn: '#ffb070' }[time]);
  sunDisc.position.set(...({ noon: [13, 17, -48], night: [-14, 15, -48], dawn: [-18, 5, -48] }[time]));
  sunDisc.material.color.set(time === 'night' ? '#dfe6ff' : '#fff3c0'); sunDisc.scale.setScalar(time === 'night' ? .55 : 1);
  stars.visible = time === 'night';
  car.position.set(o.carX ?? 0, -(o.sunk ?? 0) * .1, -1); car.rotation.z = (o.sunk ?? 0) * .05;
  mounds.forEach(m => { m.visible = (o.sunk ?? 0) > 0; m.scale.set(1, .55 * (o.sunk ?? 0), 1); });
  hood.rotation.z = (o.hood ?? 0) * .95;
  rocksX.forEach((r, i) => r.visible = i < (o.rocks ?? 0));
  bottles.forEach((b, i) => { b.visible = i < (o.bottles ?? 0); b.position.set(-.1 + i * .22, 0, .75); b.rotation.set(0, 0, 0); });
  lake.material.opacity = o.lake ?? 0; lake.visible = lake.material.opacity > .01;
  plane.visible = !!o.plane; if (o.plane) { plane.position.set(...o.plane); plane.rotation.set(0, o.planeRy || 0, o.planeRz || 0); }
  truck.visible = o.truck !== undefined; if (truck.visible) truck.position.set(o.truck, 0, -2.6);
}
// one shot per sentence: beats[lineId] = { cam, look, fov, run(t, u, T0), key }
function CHAPTER(n, title, beats, tail = 1.6) {
  const cues = cuesFor(n), ids = cues.map(c => c[0]);
  const start = ids.map((id, i) => i ? Math.max(0, lineStart(id) - .15) : 0);
  const dur = chapterDur(n, tail), end = i => (i + 1 < ids.length ? start[i + 1] : dur);
  const at = t => { let i = 0; while (i + 1 < ids.length && t >= start[i + 1]) i++; return i; };
  return { n, title, cues, dur,
    keys: ids.map((id, i) => beats[id].key ? [start[i] + .4, end(i) - .2, beats[id].key] : null).filter(Boolean),
    update(t) { const i = at(t), u = Math.min(1, (t - start[i]) / (end(i) - start[i])); beats[ids[i]].run(t, u, t - start[i]); },
    shots: ids.map((id, i) => ({ t0: start[i], t1: i + 1 < ids.length ? start[i + 1] : 999, set: 'desert', cam: beats[id].cam, look: beats[id].look, fov: beats[id].fov || 40 })),
  };
}
const shade = (t, a = {}, b = {}) => { // sitting side by side against the car, in its shade
  act(nadia, -.35, .12, .1, Object.assign({ mode: 'floor', brow: .25, mouth: 'line', lean: .05 }, a), t);
  act(sami, .42, .2, -.15, Object.assign({ mode: 'floor', brow: .35, mouth: 'frown' }, b), t);
};
