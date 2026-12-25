const FILM = { title: 'Thumbnails', chapters: [] };
const PI = Math.PI;
const rnd = i => { const s = Math.sin(i * 127.1 + 11.3) * 43758.5453; return s - Math.floor(s); };
const solid = (p, geo, col, x, y, z, size = 's') => { const m = part(geo, col, size); m.position.set(x, y, z); p.add(m); return m; };
const bx = (p, w, h, d, col, x, y, z, size) => solid(p, new T.BoxGeometry(w, h, d), col, x, y, z, size);
const cyl = (p, r, h, col, x, y, z, size) => solid(p, new T.CylinderGeometry(r, r, h, 12), col, x, y, z, size);
const glowM = (col, o = 1) => new T.MeshBasicMaterial({ color: col, transparent: o < 1, opacity: o, depthWrite: o >= 1, fog: false });
function faceOf(ch, o) {
  const tint = m => { m.material = m.material.clone(); m.material.color.set(o.skin); };
  tint(ch.head.children[0]); tint(ch.P.handL); tint(ch.P.handR);
  const add = (geo, col, x, y, z, size = 's') => { const m = part(geo, col, size); m.position.set(x, y, z); ch.head.add(m); return m; };
  ch.F.eyes.forEach(e => { const w = new T.Mesh(new T.SphereGeometry(.055, 16, 12), new T.MeshBasicMaterial({ color: '#ffffff' })); const k = o.eye || 1; w.scale.set(1.8 * k, 1.28 * k, 1.1); w.position.z = -.02; e.add(w); });
  ch.F.blush.forEach(m => { m.material.opacity = o.blush ?? 0; });
  const nose = add(new T.SphereGeometry(o.nose || .035, 12, 10), o.skin, 0, -.04, .34, null); nose.material = ch.head.children[0].material;
  return add;
}
