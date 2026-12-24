// Elias: rig for this story only. Sizes (metres) and colours match the 3D Builds model.
(function () {
  const T = THREE;
  const C = { parka: 0xe4682b, skin: 0xf6d9bd, hat: 0xb92f2a, dark: 0x33363d, pants: 0x3d4a5c,
    boot: 0x5b3a26, scarf: 0xe3a82b, pack: 0x4f6b3c, white: 0xfbfbf8, ink: 0x1c1b22 };
  const ramp = new T.DataTexture(new Uint8Array([90, 160, 225, 255].flatMap(v => [v, v, v, 255])), 4, 1, T.RGBAFormat);
  ramp.magFilter = ramp.minFilter = T.NearestFilter; ramp.needsUpdate = true;
  const toon = c => new T.MeshToonMaterial({ color: c, gradientMap: ramp });
  const line = new T.MeshBasicMaterial({ color: 0x141319, side: T.BackSide });
  line.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>',
    'vec3 transformed = position + normalize(normal) * 0.006;'); };
  function mesh(parent, geo, color, pos, outline = true) {
    const m = new T.Mesh(geo, toon(color)); if (pos) m.position.set(...pos);
    m.castShadow = true; m.receiveShadow = true; parent.add(m);
    if (outline) m.add(new T.Mesh(geo, line));
    return m;
  }
  const group = (p, pos) => { const g = new T.Group(); if (pos) g.position.set(...pos); p.add(g); return g; };
  const ball = r => new T.SphereGeometry(r, 24, 18);
  const limb = (p, len, r, c, dx = 0) => {
    const g = new T.CylinderGeometry(r, r, Math.hypot(len, dx), 18);
    const m = mesh(p, g, c, [dx / 2, -len / 2, 0]); m.rotation.z = Math.atan2(dx, len);
    mesh(p, ball(r * 1.04), c, [0, 0, 0], false); return m;
  };
  const tube = (p, pts, r, c, outline = false) =>
    mesh(p, new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(v => new T.Vector3(...v))), 24, r, 10), c, null, outline);

  window.makeElias = function (scene) {
    const R = { root: group(scene) };
    R.tilt = group(R.root);                       // whole-body fall, pivot at the ground
    R.pelvis = group(R.tilt, [0, 0.63, 0]);
    R.torso = group(R.pelvis);
    const prof = [[0.001, -0.03], [0.19, -0.03], [0.175, 0.13], [0.16, 0.33], [0.14, 0.43], [0.09, 0.495], [0.001, 0.5]];
    mesh(R.torso, new T.LatheGeometry(prof.map(p => new T.Vector2(...p)), 36), C.parka);
    tube(R.torso, [[0, -0.01, 0.19], [0, 0.13, 0.178], [0, 0.3, 0.166], [0, 0.42, 0.148]], 0.009, C.dark);
    const scarf = mesh(R.torso, new T.TorusGeometry(0.112, 0.044, 14, 36), C.scarf, [0, 0.485, 0]); scarf.rotation.x = Math.PI / 2;
    R.scarfTail = group(R.torso, [0.06, 0.475, 0.13]);
    tube(R.scarfTail, [[0, 0, 0], [0.018, -0.095, 0.055], [0.012, -0.205, 0.065]], 0.033, C.scarf, true);
    mesh(R.torso, new T.BoxGeometry(0.25, 0.31, 0.1), C.pack, [0, 0.27, -0.2]);
    const roll = mesh(R.torso, new T.CylinderGeometry(0.045, 0.045, 0.3, 18), C.pack, [0, 0.465, -0.215]); roll.rotation.z = Math.PI / 2;

    R.head = group(R.torso, [0, 0.48, 0]);
    mesh(R.head, ball(0.2), C.skin, [0, 0.23, 0]);
    const cap = [[0.204, 0.325], [0.19, 0.39], [0.148, 0.435], [0.08, 0.462], [0.001, 0.47]];
    mesh(R.head, new T.LatheGeometry(cap.map(p => new T.Vector2(...p)), 36), C.hat);
    const brim = mesh(R.head, new T.TorusGeometry(0.196, 0.021, 10, 48), C.hat, [0, 0.33, 0]); brim.rotation.x = Math.PI / 2;
    mesh(R.head, ball(0.048), C.hat, [0, 0.492, 0]);
    R.eyes = []; R.pupils = [];
    for (const s of [-1, 1]) {
      const e = group(R.head, [s * 0.072, 0.232, 0.17]);
      mesh(e, ball(0.047), C.white, null, false);
      R.pupils.push(mesh(e, ball(0.021), C.ink, [-s * 0.006, -0.002, 0.043], false));
      R.eyes.push(e);
    }
    R.brows = [-1, 1].map(s => {
      const b = group(R.head, [s * 0.08, 0.297, 0.19]);
      const m = mesh(b, new T.CapsuleGeometry(0.008, 0.08, 4, 8), C.ink, null, false); m.rotation.z = Math.PI / 2;
      return b;
    });
    R.mouth = group(R.head, [0, 0.135, 0.193]);
    R.frown = tube(R.mouth, [[-0.042, -0.006, 0], [0, 0.008, 0.008], [0.042, -0.006, 0]], 0.0075, C.ink);
    R.smile = tube(R.mouth, [[-0.042, 0.008, 0], [0, -0.012, 0.008], [0.042, 0.008, 0]], 0.0075, C.ink);
    R.gasp = mesh(R.mouth, ball(0.026), C.ink, [0, 0, -0.005], false);

    R.marks = [];                                 // [object, radius]: points that may touch the ground
    const mark = (p, pos, r) => { const o = group(p, pos); R.marks.push([o, r]); };
    R.arm = {}; R.leg = {};
    for (const [k, s] of [['l', -1], ['r', 1]]) {
      const sh = group(R.torso, [s * 0.175, 0.405, 0]); limb(sh, 0.185, 0.05, C.parka, s * 0.055);
      const el = group(sh, [s * 0.055, -0.185, 0]); limb(el, 0.17, 0.046, C.parka);
      const wr = group(el, [0, -0.17, 0]);
      mesh(wr, ball(0.062), C.dark, [0, -0.045, 0]);
      mesh(wr, new T.CylinderGeometry(0.056, 0.056, 0.035, 18), C.dark, [0, 0.005, 0]);
      mark(wr, [0, -0.045, 0], 0.062); mark(el, [0, 0, 0], 0.05);
      R.arm[k] = { sh, el, wr };
      const hip = group(R.pelvis, [s * 0.085, 0, 0]); limb(hip, 0.285, 0.059, C.pants);
      const kn = group(hip, [0, -0.285, 0]); limb(kn, 0.25, 0.054, C.pants);
      const an = group(kn, [0, -0.25, 0]);
      mesh(an, new T.CylinderGeometry(0.069, 0.069, 0.075, 20), C.boot, [0, -0.002, 0]);
      mesh(an, new T.CapsuleGeometry(0.067, 0.095, 6, 16), C.boot, [0, -0.042, 0.042]).rotation.x = Math.PI / 2;
      mark(an, [0, -0.042, -0.02], 0.055); mark(an, [0, -0.042, 0.1], 0.055); mark(kn, [0, 0, 0], 0.06);
      R.leg[k] = { hip, kn, an };
    }
    mark(R.head, [0, 0.23, 0], 0.2); mark(R.torso, [0, 0.27, 0.0], 0.175); mark(R.torso, [0, 0.27, -0.2], 0.08);
    mark(R.pelvis, [0, 0, 0], 0.13);
    return R;
  };
})();
