// WORLD: DZ008 "Under the Bakery" (fictional). Cast, bakery basement, rubble, street, poses, chapter builder.
const FILM = { title: 'Under the Bakery', chapters: [[1, 'Ten Past Four'], [2, 'In the Dark'], [3, 'The Pipe'], [4, 'The Aftershock'], [5, "Marta's Story"], [6, 'The Answer'], [7, 'Daylight']] };
const PI = Math.PI;
const marta = Kit.actor('Marta', 'marta', { top: '#8a3f62', bottom: '#46364a', shoe: '#5a3a2a', apron: '#efe6d2' });
const leo = Kit.actor('Leo', 'leo', { top: '#3f9a54', bottom: '#2f4a6a', shoe: '#e8e8ee', hood: '#35854a' });
const dana = Kit.actor('Dana', 'dana', { top: '#e8701f', bottom: '#2c3040', shoe: '#1c1c22', });
const mom = Kit.actor('Mom', 'narrator', { top: '#5a78c8', bottom: '#3a3550', shoe: '#6a3a3a', });
// ---------- every character gets an own face: skin, eyes, hair, extras
function faceOf(ch, o) {
  const tint = m => { m.material = m.material.clone(); m.material.color.set(o.skin); };
  tint(ch.head.children[0]); tint(ch.P.handL); tint(ch.P.handR);
  const add = (geo, col, x, y, z, size = 's') => { const m = part(geo, col, size); m.position.set(x, y, z); ch.head.add(m); return m; };
  ch.F.eyes.forEach(e => { const w = new T.Mesh(new T.SphereGeometry(.055, 16, 12), new T.MeshBasicMaterial({ color: '#ffffff' })); const k = o.eye || 1; w.scale.set(1.8 * k, 1.28 * k, 1.1); w.position.z = -.02; e.add(w); });
  ch.F.blush.forEach(m => { m.material.opacity = o.blush ?? 0; });
  const nose = add(new T.SphereGeometry(o.nose || .035, 12, 10), o.skin, 0, -.04, .34, null); nose.material = ch.head.children[0].material;
  return add;
}
{ const add = faceOf(marta, { skin: '#c98d62', blush: .55, nose: .05 });
  add(new T.SphereGeometry(.17, 18, 14), '#cfccd8', 0, .34, -.1);
  for (const x of [-.29, .29]) add(new T.SphereGeometry(.11, 14, 10), '#cfccd8', x, .08, -.08);
  add(new T.SphereGeometry(.355, 28, 14, 0, PI * 2, 0, .9), '#cfccd8', 0, .03, -.02).rotation.x = -.25;
  for (const x of [-.12, .12]) add(new T.TorusGeometry(.1, .012, 8, 28), '#c9a23a', x, .035, .352, null);
  add(new T.BoxGeometry(.06, .012, .012), '#c9a23a', 0, .06, .355, null);
  marta.P.torso.scale.set(1.28, 1, 1.2); }
{ const add = faceOf(leo, { skin: '#f0c49a', eye: 1.08 });
  for (let i = 0; i < 46; i++) { const a = i * 2.4, r = Math.sqrt(i / 46) * 1.05, x = .34 * Math.sin(r) * Math.cos(a), z = .34 * Math.sin(r) * Math.sin(a) - .06, y = .34 * Math.cos(r); if (z > .2 && y < .27) continue; add(new T.SphereGeometry(.085, 10, 8), '#5a2f16', x, y, z); }
  for (const [x, y] of [[-.21, -.05], [-.17, -.08], [-.23, -.1], [.21, -.05], [.17, -.08], [.23, -.1]]) add(new T.SphereGeometry(.009, 6, 5), '#9a5a34', x, y, Math.sqrt(.343 * .343 - x * x - y * y), null); }
{ const add = faceOf(dana, { skin: '#7a4a2e', eye: .95 });
  const hat = add(new T.SphereGeometry(.375, 24, 12, 0, PI * 2, 0, 1.15), '#f4d21f', 0, .05, -.01, 'm'); add(new T.CylinderGeometry(.43, .43, .025, 28), '#f4d21f', 0, .19, 0);
  const tail = add(capsule(.085, .3), '#1d120c', 0, -.08, -.38, 'm'); tail.rotation.x = .5; }
{ const add = faceOf(mom, { skin: '#e8b48a', blush: .4 });
  add(new T.SphereGeometry(.36, 28, 18, PI / 2 + 1.0, PI * 2 - 2.0, 0, PI * .72), '#8a3a1c', 0, .03, -.03).material.side = T.DoubleSide;
  add(new T.SphereGeometry(.362, 28, 10, 0, PI * 2, 0, .7), '#8a3a1c', 0, .03, -.02).rotation.x = -.2; }
const SCALE = new Map([[marta, .94], [leo, 1.02], [dana, 1.03], [mom, .97]]);
const SHAKE = { x: 0, y: 0 };
function act(ch, set, x, z, ry, p, t) { const mode = p.mode || 'stand', k = SCALE.get(ch); putIn(ch, set, x + SHAKE.x, z, ry, mode); ch.g.scale.setScalar(k); ch.g.position.y = GROUND[mode] * k + SHAKE.y;
  pose(ch, Object.assign({ blink: (t + k * 7) % 3.6 > 3.47 }, p, { mode }), t); }
const solid = (parent, geo, col, x, y, z, size = 's') => { const m = part(geo, col, size); m.position.set(x, y, z); parent.add(m); return m; };
const bx = (p, w, h, d, col, x, y, z, size) => solid(p, new T.BoxGeometry(w, h, d), col, x, y, z, size);
const cyl = (p, r, h, col, x, y, z, size) => solid(p, new T.CylinderGeometry(r, r, h, 14), col, x, y, z, size);
const rnd = i => { const s = Math.sin(i * 127.1 + 11.3) * 43758.5453; return s - Math.floor(s); };

// ---------- basement
const BK = Kit.outdoor('bakery', 300, { sky: ['#3a2a22', '#4a352a', '#5a4030'], ground: '#8d6a52', groundSize: 40 });
const G = BK.g, BASE = G.position.x;
Kit.light(BK, 'day');
const SKY = { warm: gradTex(['#4a3226', '#6a4a34']), dark: gradTex(['#05060c', '#0c0e18']), open: gradTex(['#8fc4f0', '#ffe2b8']) };
bx(G, 12, 4.4, .3, '#b9775a', 0, 2.2, -2.6, null);
for (let r = 0; r < 9; r++) for (let c = 0; c < 9; c++) bx(G, 1.1, .34, .04, (r + c) % 3 ? '#a8664c' : '#c4896a', -5.4 + c * 1.3 + (r % 2) * .6, .3 + r * .45, -2.43, null);
bx(G, .3, 4.4, 8, '#9d6650', -5.6, 2.2, 1, null); bx(G, .3, 4.4, 8, '#9d6650', 5.6, 2.2, 1, null);
const before = new T.Group(); G.add(before);       // things that fall
const oven = bx(G, 1.7, 1.5, .8, '#5a5560', 3.4, .75, -1.9, 'm'); bx(G, 1.1, .65, .06, '#201a1a', 3.4, .8, -1.47, null);
const fire = new T.Mesh(new T.PlaneGeometry(.95, .5), new T.MeshBasicMaterial({ color: '#ff9a30' })); fire.position.set(3.4, .8, -1.43); G.add(fire);
for (const y of [1.5, 2.3]) { bx(before, 2.6, .09, .5, '#7a5034', -3.3, y, -2.2); for (let i = 0; i < 5; i++) { const x = -4.3 + i * .5; if (y > 2) cyl(before, .15, .36, ['#e8e0c8', '#c8d8e8', '#e8c8a0'][i % 3], x, y + .23, -2.2); else { const loaf = solid(before, capsule(.13, .18), '#d99a4a', x, y + .17, -2.2); loaf.rotation.z = PI / 2; } } }
for (let i = 0; i < 6; i++) bx(before, 1.1, .2, .5, '#8a5c3c', 1.7 + i * .0, .1 + i * .42, -2.2 + i * .0).position.set(-1.9 + i * .5, .12 + i * .36, -2.1);
// the old oak table
const table = new T.Group(); table.position.set(0, 0, 0); G.add(table);
bx(table, 2.9, .14, 1.35, '#8a5a32', 0, 1.42, -.05, 'm');
for (const x of [-1.32, 1.32]) for (const z of [-.6, .5]) bx(table, .14, 1.36, .14, '#6e4526', x, .68, z);
// water pipe with joints
const pipe = new T.Group(); G.add(pipe); cyl(pipe, .085, 4.4, '#8fa3b0', -2.05, 2.2, .75, 'm'); for (const y of [.35, 1.6, 2.9]) cyl(pipe, .11, .12, '#c08a4a', -2.05, y, .75);
// rubble and the fallen beam
const rubble = new T.Group(); G.add(rubble); const bricks = [];
for (let i = 0; i < 150; i++) { const side = i % 2 ? 1 : -1, far = i % 5 === 0;
  const x = far ? -3 + rnd(i) * 6 : side * (2.35 + rnd(i) * 2.8), z = far ? -2.2 + rnd(i + 3) * .7 : -2 + rnd(i + 3) * 3.4, y = .1 + rnd(i + 7) * (far ? 1.3 : 1.1) * (1 - Math.abs(z) / 5);
  const b = bx(rubble, .28 + rnd(i + 1) * .35, .14 + rnd(i + 2) * .16, .22, ['#a8603f', '#b9775a', '#7d6a66', '#97563b'][i % 4], x, Math.max(.08, y), z, i % 3 ? null : 's'); b.rotation.set(rnd(i + 4) * .8 - .4, rnd(i + 5) * PI, rnd(i + 6) * .9 - .45); bricks.push(b); }
const slabs = [[-1.3, 1.72, -.2, .12], [1.0, 1.82, -.3, -.2], [0, 2.1, -.9, .06]].map(([x, y, z, r]) => { const m = bx(rubble, 2.2, .24, 1.2, '#8b8288', x, y, z, 'm'); m.rotation.z = r; return m; });
const beam = bx(G, .3, .3, 2.9, '#5a3a20', 2.0, .5, .5, 'm');
// small props
const bottle = new T.Group(); G.add(bottle); cyl(bottle, .08, .34, '#9fd8f0', 0, .17, 0); cyl(bottle, .035, .06, '#2f6fd0', 0, .37, 0, null);
const tray = new T.Group(); G.add(tray); bx(tray, .9, .05, .55, '#b9bcc4', 0, 0, 0); const rolls = [0, 1, 2, 3, 4, 5].map(i => { const r = solid(tray, new T.SphereGeometry(i === 5 ? .075 : .11, 14, 10), '#dd9c48', -.28 + (i % 3) * .28, .09, -.12 + Math.floor(i / 3) * .25); r.scale.y = .75; return r; });
const sacks = [marta, leo].map(ch => { const m = part(new T.CylinderGeometry(.19, .4, .34, 18, 1, true, PI * .3, PI * 1.4), '#d9c79c', 's'); m.material.side = T.DoubleSide; m.position.set(0, -.44, -.02); ch.head.add(m); return m; });
const spoons = [0, 1, 2, 3, 4].map(i => { const s = bx(table, .04, .02, .3, '#dfe4ee', -.6 + i * .28, 1.51, .25, null); return s; });
spoons.forEach(s => { const e = solid(s, new T.SphereGeometry(.05, 10, 8), '#dfe4ee', 0, 0, .17, null); e.scale.y = .35; });
const phone = Kit.float(box(.1, .18, .025, '#14161e', null)), scr = Kit.float(new T.Mesh(new T.PlaneGeometry(.08, .15), new T.MeshBasicMaterial({ color: '#bfe4ff' })));
const spoon = Kit.float(box(.035, .28, .03, '#dfe4ee', 's')), matchbox = Kit.float(box(.14, .05, .09, '#d0342c', 's'));
const dust = Array.from({ length: 70 }, () => Kit.float(new T.Mesh(new T.SphereGeometry(.025, 6, 4), new T.MeshBasicMaterial({ color: '#e8d8c0', transparent: true, opacity: .6 }))));
const rings = [0, 1, 2].map(() => Kit.float(new T.Mesh(new T.TorusGeometry(.2, .014, 8, 32), new T.MeshBasicMaterial({ color: '#ffe27a', transparent: true }))));
const glow = new T.PointLight('#a8d4ff', 0, 6); G.add(glow);
const shaft = new T.Mesh(new T.ConeGeometry(.9, 3.6, 24, 1, true), new T.MeshBasicMaterial({ color: '#ffedc0', transparent: true, opacity: .11, depthWrite: false, side: T.DoubleSide })); shaft.position.set(-1.6, 2.1, .7); G.add(shaft);

// ---------- street for the end
const ST = Kit.outdoor('street', 600, { sky: ['#7db8ee', '#cfe6f8', '#ffe0b0'], ground: '#9a949c', groundSize: 90 });
Kit.light(ST, 'day'); const S = ST.g; ST.lights.hemi.intensity = .6; ST.lights.sun.intensity = .55;
[[-9, -8, 5, '#c98a6a'], [-4, -10, 7, '#a8b4c8'], [7, -9, 4, '#d8b080'], [12, -8, 6, '#b88a90']].forEach(([x, z, h, c]) => { bx(S, 3.6, h, 2, c, x, h / 2, z, 'm'); for (let r = 0; r < h - 1; r++) for (const dx of [-1, 0, 1]) bx(S, .6, .5, .05, '#3a4660', x + dx * 1.1, .9 + r, z + 1.03, null); });
for (let i = 0; i < 90; i++) { const x = -.5 + (rnd(i) - .5) * 5.5, z = -3.4 + (rnd(i + 2) - .5) * 2.4, b = bx(S, .3 + rnd(i + 1) * .5, .2 + rnd(i + 3) * .2, .3, ['#a8603f', '#b9775a', '#7d6a66'][i % 3], x, .1 + rnd(i + 4) * 1.3 * (1 - Math.abs(x + .5) / 3.2), z, i % 3 ? null : 's'); b.rotation.set(rnd(i + 5), rnd(i + 6) * 3, rnd(i + 7)); }
bx(S, 7, .1, .03, '#f4c21f', 0, 1.0, .1); for (const x of [-3.4, 0, 3.4]) cyl(S, .05, 1.1, '#44444c', x, .55, .1);
const momPhone = bx(S, .12, .2, .03, '#14161e', 0, 0, 0);

// ---------- state of the world for one moment
function world(t, o = {}) {
  Kit.reset();
  const light = o.light || 'dark', L = BK.lights, amp = o.shake || 0;
  SHAKE.x = amp * Math.sin(t * 43); SHAKE.y = amp * .5 * Math.sin(t * 57); G.position.x = BASE + SHAKE.x;
  BK.bg = SKY[light];
  L.hemi.intensity = { warm: .8, dark: .66, open: .62 }[light]; L.hemi.color.set({ warm: '#ffe2c0', dark: '#7f8cc8', open: '#fff0d8' }[light]);
  L.sun.intensity = { warm: .55, dark: .2, open: .5 }[light]; L.sun.color.set({ warm: '#ffd090', dark: '#8fa8e0', open: '#ffe8c0' }[light]);
  const fallen = o.fallen ?? (light !== 'warm');
  before.visible = !fallen; rubble.visible = fallen || o.falling > 0;
  if (o.falling !== undefined) { rubble.position.y = 4.5 * (1 - o.falling); } else rubble.position.y = 0;
  fire.visible = !fallen; oven.rotation.z = fallen ? .12 : 0;
  beam.visible = fallen; const bm = o.beam ?? 0; beam.position.set(2.0 - bm * .25, 1.7 - bm * 1.25, .55); beam.rotation.z = bm * .25; beam.rotation.y = bm * .35;
  bottle.visible = o.bottle !== false && fallen; bottle.position.set(-.05, 0, .65); bottle.rotation.z = 0;
  tray.visible = o.tray !== false; if (fallen) tray.position.set(.05, .06, .5); else tray.position.set(1.0, 1.53, .1);
  rolls.forEach((r, i) => r.visible = i < (o.rolls ?? 6));
  sacks.forEach(s => s.visible = !!o.sacks);
  spoons.forEach((s, i) => { s.visible = !fallen; s.position.x = -.6 + i * .28 + (o.rattle ? .04 * Math.sin(t * 38 + i * 2) : 0); });
  shaft.visible = light === 'open';
  glow.intensity = 0; if (light === 'dark') { glow.intensity = o.phone ? 1.0 : .38; glow.color.set(o.phone ? '#a8d4ff' : '#ffcf9a'); glow.position.set(0, 1.15, 1.3); }
  const d = o.dust ?? 0; dust.forEach((m, i) => { m.visible = i < d; if (m.visible) { m.position.set(BASE - 3 + rnd(i) * 6, ((3 - rnd(i + 1) * 3 - t * (.15 + rnd(i + 2) * .5 + (amp ? 1.6 : 0))) % 3 + 3) % 3, -1.5 + rnd(i + 3) * 2.8); m.scale.setScalar(.6 + rnd(i + 4)); } });
}
function inHand(ch, prop, dy = .05, dz = .06, side = 'handR') { prop.visible = true; prop.position.copy(wpos(ch.P[side])).add(V(0, dy, dz)); }
function showPhone(ch) { inHand(ch, phone, .07, .06); inHand(ch, scr, .07, .075); }
function knockRings(t, y = 1.0) { rings.forEach((r, i) => { const q = (t * .9 + i / 3) % 1; r.visible = true; r.position.set(BASE - 2.05, y, .88); r.scale.setScalar(.4 + q * 3); r.material.opacity = 1 - q; }); }
const beat3 = t => { const c = t % 2.4; return c < 1.35 ? Math.abs(Math.sin(c / .45 * PI)) : 0; };   // three knocks, then wait

// ---------- poses (bakery set). x is the side each one sits on
const M = (t, p = {}, x = -.62, z = .15, ry = .22) => act(marta, 'bakery', x, z, ry, Object.assign({ mode: 'floor', brow: .25, mouth: 'line' }, p), t);
const Lp = (t, p = {}, x = .66, z = .2, ry = -.22) => act(leo, 'bakery', x, z, ry, Object.assign({ mode: 'floor', brow: .4, mouth: 'line' }, p), t);
const say = { talk: true, mouth: 'open' };
function knocker(t, p = {}, hit = true) { const k = hit ? beat3(t) : 0;
  Lp(t, Object.assign({ mode: 'kneel', handL: V(-.14, .3 + k * .1, .42 - (1 - k) * .14), brow: .15, yaw: .35 }, p), -1.6, .38, -.88);
  if (k > .6) knockRings(t); }

// ---------- camera presets and the chapter builder: one beat per spoken line
const CAM = {
  wide: { cam: [[0, 1.6, 6.8], [0, 1.45, 6.1]], look: [[0, .95, 0]], fov: 42 }, wideL: { cam: [[-3.6, 2.0, 5.2], [-3.0, 1.8, 5.0]], look: [[0, .85, -.2]], fov: 42 }, wideR: { cam: [[3.6, 1.7, 5.0], [3.0, 1.55, 4.8]], look: [[-.2, .85, -.2]], fov: 42 },
  two: { cam: [[0, 1.12, 4.0], [.3, 1.08, 3.7]], look: [[0, .78, .15]], fov: 38 }, twoL: { cam: [[-1.5, 1.15, 3.6]], look: [[.1, .75, .1]], fov: 38 },
  cuM: { cam: [[.15, 1.12, 2.7], [.05, 1.1, 2.45]], look: [[-.55, .95, .2]], fov: 34 }, cuL: { cam: [[-.15, 1.15, 2.7], [-.05, 1.13, 2.45]], look: [[.6, 1.0, .2]], fov: 34 },
  pipe: { cam: [[-.5, 1.25, 3.7], [-.8, 1.2, 3.4]], look: [[-1.55, .8, .45]], fov: 37 }, pipeUp: { cam: [[-3.3, 1.3, 3.5], [-3.2, 1.15, 3.6]], look: [[-1.75, .95, .6], [-1.9, 2.1, .6]], fov: 42 },
  low: { cam: [[1.1, .42, 2.9], [.8, .42, 2.6]], look: [[0, .55, .3]], fov: 40 }, floor: { cam: [[0, 1.3, 2.7], [0, 1.0, 2.2]], look: [[0, .2, .55]], fov: 36 },
  ceil: { cam: [[0, .8, 4.6]], look: [[0, 1.0, 0], [0, 2.0, -.6]], fov: 48 }, beam: { cam: [[3.9, 1.1, 3.4], [3.4, 1.0, 3.0]], look: [[1.5, .6, .4]], fov: 40 },
};
function CHAPTER(n, title, beats, tail = 1.2) {
  const cues = cuesFor(n), ids = cues.map(c => c[0]);
  const start = ids.map((id, i) => i ? Math.max(0, lineStart(id) - .15) : 0), dur = chapterDur(n, tail), end = i => (i + 1 < ids.length ? start[i + 1] : dur);
  const at = t => { let i = 0; while (i + 1 < ids.length && t >= start[i + 1]) i++; return i; };
  const B = ids.map((id, i) => { const b = beats[i]; if (!b) throw new Error('no beat for ' + id); return b; });
  return { n, title, cues, dur,
    keys: B.map((b, i) => b[2] ? [start[i] + .3, end(i) - .2, b[2]] : null).filter(Boolean),
    update(t) { const i = at(t); B[i][1](t, Math.min(1, (t - start[i]) / (end(i) - start[i]))); },
    shots: B.map((b, i) => { const c = typeof b[0] === 'string' ? CAM[b[0]] : b[0]; return { t0: start[i], t1: i + 1 < ids.length ? start[i + 1] : 999, set: c.set || 'bakery', cam: c.cam, look: c.look, fov: c.fov }; }),
  };
}
