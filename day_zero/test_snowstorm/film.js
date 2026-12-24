// "A Man Trapped in a Snowstorm for 5 Days" - test film. Everything is a pure function of t.
(function () {
  const T = THREE, DUR = 44;
  const ren = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  ren.setSize(1280, 720); ren.shadowMap.enabled = true; document.body.prepend(ren.domElement);
  const scene = new T.Scene(); scene.fog = new T.FogExp2(0x8fa3bb, 0.06);
  const cam = new T.PerspectiveCamera(34, 16 / 9, 0.05, 120);
  const hemi = new T.HemisphereLight(0xcfe0ff, 0x55627a, 0.75); scene.add(hemi);
  const sun = new T.DirectionalLight(0xdfe8ff, 0.65); sun.position.set(4, 6, 3); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.025; Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8 }); scene.add(sun);
  const fire = new T.PointLight(0xff8a2a, 0, 4, 2); scene.add(fire);
  const rnd = (i, k = 0) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };
  const mat = c => new T.MeshLambertMaterial({ color: c });
  const add = (p, g, c, pos) => { const m = new T.Mesh(g, mat(c)); m.position.set(...pos); m.castShadow = m.receiveShadow = true; p.add(m); return m; };

  // ground and drifts
  add(scene, new T.PlaneGeometry(200, 200), 0xdde6f2, [0, 0, 0]).rotation.x = -Math.PI / 2;
  for (let i = 0; i < 70; i++) {
    const x = (rnd(i, 1) - 0.5) * 26, z = (rnd(i, 2) - 0.5) * 26;
    if (Math.abs(z) < 1.6 && Math.abs(x) < 8) continue;
    const d = add(scene, new T.SphereGeometry(0.5 + rnd(i, 3), 16, 8), 0xe4ecf7, [x, -0.04, z]);
    d.scale.y = 0.16;
  }
  // pine forest
  const trees = [];
  for (let i = 0; i < 150; i++) {
    const x = (rnd(i, 4) - 0.5) * 34, z = -2.6 - rnd(i, 5) * 15 + (i % 7 === 0 ? 0 : 0);
    const h = 1.8 + rnd(i, 6) * 2.2, g = new T.Group(); g.position.set(x, 0, z); scene.add(g); trees.push(g);
    add(g, new T.CylinderGeometry(0.07, 0.11, h * 0.35, 8), 0x4a3426, [0, h * 0.17, 0]);
    for (let k = 0; k < 3; k++) {
      const r = h * (0.27 - k * 0.055), y = h * (0.43 + k * 0.21);
      add(g, new T.ConeGeometry(r, h * 0.34, 9), 0x25453c, [0, y, 0]);
      add(g, new T.ConeGeometry(r * 0.55, h * 0.17, 9), 0xe9f0fa, [0, y + h * 0.092, 0]);
    }
  }
  // temporary shelter: lean-to of branches against a ridge pole, then snow blocks
  const SX = 2.6, shelter = new T.Group(); shelter.position.set(SX, 0, -0.35); scene.add(shelter);
  const pieces = [];
  const stick = (a, b, r, c) => {
    const va = new T.Vector3(...a), d = new T.Vector3(...b).sub(va), m = add(shelter, new T.CylinderGeometry(r, r, d.length(), 8), c, [0, 0, 0]);
    m.position.copy(va).addScaledVector(d, 0.5); m.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), d.normalize()); pieces.push(m);
  };
  stick([-0.62, 0, -0.1], [-0.62, 1.22, -0.1], 0.05, 0x5a4030);
  stick([0.62, 0, -0.1], [0.62, 1.22, -0.1], 0.05, 0x5a4030);
  stick([-0.75, 1.2, -0.1], [0.75, 1.2, -0.1], 0.045, 0x5a4030);
  for (let i = 0; i < 9; i++) stick([-0.64 + i * 0.16, 0, -0.95], [-0.64 + i * 0.16, 1.3, -0.05], 0.035, i % 2 ? 0x274a3e : 0x6a4a33);
  for (let i = 0; i < 9; i++) {
    const p = add(shelter, new T.BoxGeometry(0.3, 0.2, 0.26), 0xeef4ff, [-0.75 - (i % 2) * 0.02, 0.1 + Math.floor(i / 3) * 0.2, -0.75 + (i % 3) * 0.3]);
    pieces.push(p);
  }
  for (let i = 0; i < 4; i++) { // snow packed on the sloping roof, bottom row first
    const u = 0.14 + i * 0.24;
    const p = add(shelter, new T.BoxGeometry(1.52 - i * 0.02, 0.09, 0.4), i % 2 ? 0xf4f8ff : 0xe6eefb, [0, 1.3 * u + 0.05, -0.95 + 0.9 * u - 0.035]);
    p.rotation.x = -Math.atan2(1.3, 0.9); pieces.push(p);
  }
  for (let i = 0; i < 5; i++) { // short wall on the windward-free side
    const p = add(shelter, new T.BoxGeometry(0.24, 0.2, 0.3), 0xeef4ff, [0.77, 0.1 + Math.floor(i / 3) * 0.2, -0.75 + (i % 3) * 0.31]);
    pieces.push(p);
  }
  // campfire
  const camp = new T.Group(); camp.position.set(SX + 0.55, 0, 0.42); scene.add(camp);
  for (let i = 0; i < 4; i++) { const l = add(camp, new T.CylinderGeometry(0.025, 0.025, 0.3, 6), 0x3d2a1e, [0, 0.03, 0]); l.rotation.set(Math.PI / 2, 0, i * 0.8); }
  const flames = [0, 1, 2].map(i => { const f = new T.Mesh(new T.ConeGeometry(0.07 - i * 0.018, 0.22 - i * 0.03, 8), new T.MeshBasicMaterial({ color: [0xff6a1f, 0xffa11f, 0xffe27a][i] })); f.position.y = 0.13; camp.add(f); return f; });
  // rescue light
  const beacon = new T.Group(); beacon.position.set(6.6, 0, -1.8); scene.add(beacon);
  const lamp = new T.Mesh(new T.SphereGeometry(0.11, 16, 12), new T.MeshBasicMaterial({ color: 0xfff2b0, fog: false })); beacon.add(lamp);
  const beam = new T.PointLight(0xffe9a0, 1.4, 6, 2); beacon.add(beam);
  // footprints
  const prints = [];
  for (let i = 0; i < 26; i++) {
    const p = new T.Mesh(new T.CircleGeometry(0.075, 14), new T.MeshBasicMaterial({ color: 0xaebdd4 }));
    p.rotation.x = -Math.PI / 2; p.scale.set(1.45, 1, 1); scene.add(p); prints.push(p);
  }
  // blowing snow and breath
  const N = 4200, sp = new Float32Array(N * 3), sg = new T.BufferGeometry(); sg.setAttribute('position', new T.BufferAttribute(sp, 3));
  const dot = document.createElement('canvas'); dot.width = dot.height = 32;
  const cx = dot.getContext('2d'); const gr = cx.createRadialGradient(16, 16, 1, 16, 16, 15);
  gr.addColorStop(0, '#fff'); gr.addColorStop(1, 'rgba(255,255,255,0)'); cx.fillStyle = gr; cx.fillRect(0, 0, 32, 32);
  const flake = new T.PointsMaterial({ map: new T.CanvasTexture(dot), size: 0.05, transparent: true, depthWrite: false });
  const snow = new T.Points(sg, flake); snow.frustumCulled = false; scene.add(snow);
  const breath = [...Array(5)].map(() => { const s = new T.Sprite(new T.SpriteMaterial({ map: flake.map, transparent: true, depthWrite: false })); scene.add(s); return s; });

  const E = makeElias(scene);

  // ---- poses (radians). hip/shoulder x<0 = forward, knee x>0 = bend, elbow x<0 = bend
  const P = (o) => Object.assign({ tor: 0, tz: 0, hx: 0, hy: 0, sx: [0, 0], sz: [0, 0], ex: [0, 0], ez: [0, 0], hip: [0, 0], kn: [0, 0], an: [0, 0], fall: 0 }, o);
  const stand = P({});
  const hug = P({ tor: 0.22, hx: 0.3, sx: [-0.75, -0.75], sz: [0.12, -0.12], ex: [-1.7, -1.7], ez: [0.95, -0.95], kn: [0.18, 0.18], hip: [-0.1, -0.1], an: [-0.08, -0.08] });
  const flail = P({ tor: 0.2, hx: -0.35, sx: [-2.3, -1.7], sz: [-0.6, 0.6], ex: [-0.4, -0.4], hip: [-0.7, 0.5], kn: [0.3, 0.9], fall: 0.6 });
  const prone = P({ tor: 0.05, hx: -0.55, sx: [-2.5, -2.2], sz: [-0.35, 0.4], ex: [-0.5, -0.7], hip: [0.05, -0.05], kn: [0.15, 0.4], fall: 1.52 });
  const pushup = P({ tor: 0.15, hx: -0.4, sx: [-1.5, -1.5], sz: [-0.15, 0.15], ex: [-0.25, -0.25], hip: [-0.9, -0.2], kn: [1.7, 1.4], fall: 1.0 });
  const kneel = P({ tor: 0.3, hx: 0.15, sx: [-0.9, -0.9], sz: [-0.1, 0.1], ex: [-0.6, -0.6], hip: [-1.45, -0.05], kn: [1.55, 1.65], an: [0, 1.2] });
  const crawl = P({ tor: 0.1, hx: -1.1, sx: [-1.5, -1.5], sz: [-0.05, 0.05], ex: [-0.15, -0.15], hip: [-1.45, -1.45], kn: [1.5, 1.5], an: [1.2, 1.2], fall: 1.35 });
  const curl = P({ tor: 0.12, hx: 0.28, sx: [-0.9, -0.9], sz: [0.1, -0.1], ex: [-1.55, -1.55], ez: [0.9, -0.9], hip: [-2.25, -2.15], kn: [1.95, 1.9], an: [0.3, 0.25] });
  const wave = P({ hx: -0.1, sx: [0, -0.2], sz: [-0.05, 2.5], ex: [-0.15, -0.3] });

  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
  const mix = (a, b, k) => { const o = {}; for (const n in a) o[n] = Array.isArray(a[n]) ? a[n].map((v, i) => v + (b[n][i] - v) * k) : a[n] + (b[n] - a[n]) * k; return o; };
  const keys = (t, list) => { // [[time, pose], ...]
    let i = 0; while (i < list.length - 1 && t >= list[i + 1][0]) i++;
    if (i === list.length - 1) return list[i][1];
    return mix(list[i][1], list[i + 1][1], ease((t - list[i][0]) / (list[i + 1][0] - list[i][0])));
  };
  // walk cycle from distance travelled, so feet match the ground speed
  const walk = (dist, k, lean) => {
    const f = dist / 0.62 * Math.PI, s = Math.sin(f), c = Math.cos(f);
    return mix(stand, P({ tor: lean, hx: lean * 0.6, hip: [-0.5 * s - 0.1, 0.5 * s - 0.1], kn: [0.15 + 0.8 * Math.max(0, c), 0.15 + 0.8 * Math.max(0, -c)],
      sx: [0.4 * s - 0.15, -0.4 * s - 0.15], sz: [-0.08, 0.08], ex: [-0.45, -0.45], tz: 0.04 * s }), k);
  };

  // ---- story: segments [start, end]
  const SEG = [
    [0, 9, 'DAY 1', 'The storm caught him two hours from the road.'],
    [9, 15, 'DAY 2', 'He could no longer feel his hands.'],
    [15, 22.5, '', 'One wrong step, and the snow took his legs.'],
    [22.5, 31, 'DAY 3', 'So he stopped walking, and started building.'],
    [31, 37, 'DAY 4', 'Stay small. Stay dry. Stay awake.'],
    [37, DUR, 'DAY 5', 'Then, through the white, a light.'],
  ];

  function actor(t) {
    let x = 0, z = 0.15, ry = Math.PI / 2, pose = stand, shiver = 0.15, face = 'frown', alarm = 0;
    if (t < 9) { // walking in deep snow, slowing as the wind grows
      const d = t < 6 ? t * 0.55 : 3.3 + 0.55 * 3 * (((t - 6) / 3) - 0.5 * ((t - 6) / 3) ** 2);
      x = -5.0 + d; pose = walk(d, 1 - ease((t - 8) / 1), 0.12 + 0.18 * ease((t - 3) / 4));
      pose.sx[1] -= 1.1 * ease((t - 4.5) / 1) * (1 - ease((t - 8) / 1)); pose.ex[1] -= 1.0 * ease((t - 4.5) / 1) * (1 - ease((t - 8) / 1));
      shiver = 0.2 + 0.3 * ease((t - 5) / 3);
    } else if (t < 15) { // freezing
      x = -5 + 4.125; ry = Math.PI / 2 - 1.25 * ease((t - 9) / 1.2);
      pose = keys(t, [[9, stand], [10.3, hug], [12.3, P({ ...hug, hx: 0.45, tor: 0.3 })], [14, hug], [15, stand]]); shiver = 1;
    } else if (t < 22.5) { // walk, trip, fall, lie, get up
      ry = Math.PI / 2 - 1.25 * (1 - ease((t - 15) / 0.8));
      const d = clamp(t - 15.4, 0, 1.6) * 0.5; x = -0.875 + d + 0.45 * ease((t - 17) / 0.7);
      if (t < 17) { pose = walk(d, ease((t - 15.4) / 0.4), 0.28); }
      else pose = keys(t, [[17, walk(0.8, 1, 0.28)], [17.3, flail], [17.75, prone], [19.4, P({ ...prone, hx: -0.15 })], [20.4, pushup], [21.4, kneel], [22.5, stand]]);
      shiver = 0.5; alarm = t > 17 && t < 18.4 ? 1 : 0; if (alarm) face = 'gasp';
    } else if (t < 31) { // build the shelter
      const d = clamp(t - 22.5, 0, 2.6) * 0.6; x = 0.0 + d; pose = walk(d, ease((t - 22.5) / 0.4) * (1 - ease((t - 24.7) / 0.5)), 0.2);
      ry = Math.PI / 2 + 0.55 * ease((t - 25) / 0.8); x = Math.min(x, 1.45);
      if (t > 25.1) {
        const w = Math.sin((t - 25.1) * 4.2);
        const lift = P({ ...kneel, tor: 0.05, sx: [-2.0, -2.0], ex: [-0.5, -0.5], hx: -0.2 });
        pose = mix(keys(t, [[25.1, stand], [26, kneel], [31, kneel]]), lift, ease((t - 26) / 0.5) * (0.5 + 0.5 * w));
      }
      shiver = 0.35;
    } else if (t < 37) { // crawl in and curl up
      const k = ease((t - 31) / 2.4); x = 1.45 + 1.05 * k; z = 0.15 - 0.2 * ease((t - 33.4) / 1);
      ry = Math.PI / 2 + 0.55 * (1 - ease((t - 31) / 0.6)) - (Math.PI / 2 - 0.55) * ease((t - 33.2) / 1.2);
      const step = P({ ...crawl, sx: [-1.5 + 0.4 * Math.sin(t * 6), -1.5 - 0.4 * Math.sin(t * 6)], hip: [-1.45 - 0.25 * Math.sin(t * 6), -1.45 + 0.25 * Math.sin(t * 6)] });
      pose = keys(t, [[31, kneel], [31.7, step], [33.1, step], [34.4, curl], [37, curl]]);
      shiver = t > 34 ? 0.9 : 0.3;
    } else { // rescue: stand, walk out, wave
      const d = clamp(t - 38.6, 0, 2.2) * 0.62; x = 2.5 + d; z = -0.05 + 0.5 * ease((t - 39.9) / 0.9);
      ry = 0.55 + (Math.PI / 2 - 0.55) * ease((t - 38.2) / 0.8) - 1.25 * ease((t - 40.9) / 0.8);
      pose = keys(t, [[37, curl], [37.8, kneel], [38.6, stand]]);
      if (t > 38.6) pose = mix(walk(d, 1 - ease((t - 40.6) / 0.5), 0.06), stand, 0);
      if (t > 41) { const w = P({ ...wave, ex: [-0.15, -0.35 - 0.5 * Math.sin(t * 9)], sz: [-0.05, 2.4 + 0.25 * Math.sin(t * 9)] }); pose = mix(stand, w, ease((t - 41) / 0.6)); }
      shiver = 0.1; face = t > 40 ? 'smile' : 'frown';
    }
    return { x, z, ry, pose, shiver, face, alarm };
  }

  const v = new T.Vector3();
  function apply(t) {
    const a = actor(t), p = a.pose;
    const q = a.shiver * Math.sin(t * 58) * 0.022, q2 = a.shiver * Math.sin(t * 47 + 1) * 0.03;
    E.root.position.set(a.x + q * 0.25, 0, a.z); E.root.rotation.y = a.ry;
    E.tilt.rotation.x = p.fall; E.tilt.position.set(0, 0, 0);
    E.torso.rotation.set(p.tor + q, 0, p.tz + q2); E.head.rotation.set(p.hx + q2 + Math.sin(t * 1.7) * 0.02, p.hy, q);
    ['l', 'r'].forEach((k, i) => {
      E.arm[k].sh.rotation.set(p.sx[i] + q, 0, p.sz[i]); E.arm[k].el.rotation.set(p.ex[i] + q2, 0, p.ez[i]);
      E.leg[k].hip.rotation.x = p.hip[i] + q * 0.5; E.leg[k].kn.rotation.x = p.kn[i] + q2 * 0.5; E.leg[k].an.rotation.x = p.an[i];
    });
    E.scarfTail.rotation.set(-0.25 * (0.5 + 0.5 * Math.sin(t * 9)) * (t < 37 ? 1 : 0.2), 0, 0.12 * Math.sin(t * 7));
    // keep the lowest point of the body on the snow
    E.root.updateMatrixWorld(true);
    let low = Infinity; for (const [o, r] of E.marks) low = Math.min(low, o.getWorldPosition(v).y - r);
    E.root.position.y = -low - 0.012;
    // face
    const blink = (t % 3.3) < 0.12 ? 0.12 : (t > 34.6 && t < 37 ? 0.3 + 0.2 * Math.sin(t * 2) : 1);
    E.eyes.forEach(e => e.scale.set(a.alarm ? 1.18 : 1, a.alarm ? 1.18 : blink, 1));
    E.brows.forEach((b, i) => { const s = i ? 1 : -1; b.rotation.z = a.face === 'smile' ? 0.05 * s : -0.3 * s; b.position.y = 0.297 + (a.alarm ? 0.014 : 0); });
    E.frown.visible = a.face === 'frown'; E.smile.visible = a.face === 'smile'; E.gasp.visible = a.face === 'gasp';
    E.root.updateMatrixWorld(true);
    return a;
  }

  function camera(t, a) { // calm cameras: one slow move per scene
    const k = (s, e) => ease((t - s) / (e - s));
    let pos, look;
    if (t < 9) { pos = [-3.0 + t * 0.19, 1.25, 5.2 - t * 0.14]; look = [a.x * 0.6 - 0.9, 0.8, 0]; }
    else if (t < 15) { const u = k(9, 15); pos = [a.x + 0.35, 1.3, 3.5 - 1.5 * u]; look = [a.x, 0.95 + 0.08 * u, 0.1]; }
    else if (t < 22.5) { pos = [0.1, 1.35, 4.3 - 0.4 * k(15, 22.5)]; look = [0.0, 0.62, 0]; }
    else if (t < 31) { pos = [0.6 + 0.8 * k(22.5, 31), 1.55, 4.8 - 0.5 * k(22.5, 31)]; look = [1.75, 0.68, -0.2]; }
    else if (t < 37) { const u = k(31, 37); pos = [2.95, 1.15 - 0.2 * u, 3.7 - 1.2 * u]; look = [2.45, 0.55, -0.1]; }
    else { const u = k(37, 44); pos = [3.2 + 0.9 * u, 1.2 + 0.25 * u, 4.0 + 0.4 * u]; look = [3.4 + 0.9 * u, 0.78, -0.1]; }
    cam.position.set(...pos); cam.lookAt(...look);
  }

  window.renderAt = function (t) {
    const a = apply(t); camera(t, a);
    const storm = t < 37 ? 0.35 + 0.65 * ease((t - 1) / 8) : 1 - 0.92 * ease((t - 37) / 2.5);
    const night = ease((t - 30) / 3) * (1 - ease((t - 36.6) / 1.2)), dawn = ease((t - 37) / 3);
    const sky = new T.Color(0x93a6bd).lerp(new T.Color(0x222e47), night).lerp(new T.Color(0xf3c9a0), dawn * 0.75);
    scene.background = sky; scene.fog.color.copy(sky); scene.fog.density = 0.028 + 0.06 * storm;
    hemi.intensity = 0.78 - 0.4 * night - 0.2 * dawn; sun.intensity = 0.55 - 0.35 * night + 0.05 * dawn; sun.color.set(dawn > 0.5 ? 0xffd9a8 : 0xdfe8ff);
    const n = Math.floor(N * (0.08 + 0.92 * storm)), wind = 0.6 + 3.4 * storm;
    for (let i = 0; i < N; i++) {
      const w = (x, L) => ((x % L) + L) % L;
      sp[i * 3] = w(rnd(i, 7) * 16 - t * wind * (0.7 + rnd(i, 8) * 0.6), 16) - 8 + 1.2;
      sp[i * 3 + 1] = i < n ? w(rnd(i, 9) * 4 - t * (0.35 + rnd(i, 10) * 0.5) + Math.sin(t * 2 + i) * 0.05, 4) : -5;
      sp[i * 3 + 2] = rnd(i, 11) * 9 - 5 + Math.sin(t * 1.3 + i) * 0.1;
    }
    sg.attributes.position.needsUpdate = true;
    // shelter grows while he works; fire after it is done
    const built = t < 22.5 ? 0 : ease((t - 25.6) / 5.2);
    shelter.visible = t >= 22.5;
    pieces.forEach((m, i) => { const k = ease(built * (pieces.length + 2) - i); m.visible = k > 0.01; m.scale.setScalar(k); });
    camp.visible = t > 33.6; const fl = 0.85 + 0.15 * Math.sin(t * 17) * Math.sin(t * 29);
    flames.forEach((f, i) => f.scale.set(1, fl + 0.12 * Math.sin(t * 13 + i * 2), 1));
    fire.position.set(SX + 0.55, 0.3, 0.45); fire.intensity = t > 33.6 ? 1.7 * fl * ease((t - 33.6) / 1) * (1 - 0.7 * dawn) : 0;
    beacon.visible = t > 37.3; lamp.position.y = 1.1 + Math.sin(t * 2) * 0.05; beam.position.y = lamp.position.y; lamp.scale.setScalar(1 + 0.25 * Math.sin(t * 8));
    // footprints behind him while he walks
    prints.forEach((p, i) => { const px = -5 + i * 0.31 + 0.05; p.position.set(px, 0.006, 0.15 + (i % 2 ? 0.09 : -0.09)); p.visible = t < 15 ? px < a.x - 0.12 : px < -1.0; });
    // breath
    const mouth = E.mouth.getWorldPosition(new T.Vector3()), fwd = new T.Vector3(Math.sin(a.ry), 0, Math.cos(a.ry));
    breath.forEach((s, i) => { const u = ((t * 0.55 + i * 0.045) % 1) / 0.55; s.visible = u < 1 && t < 37 && E.tilt.rotation.x < 0.8;
      s.position.copy(mouth).addScaledVector(fwd, 0.08 + u * 0.3).add(new T.Vector3(-u * 0.15 * storm, u * 0.09 + i * 0.008, 0));
      s.scale.setScalar(0.05 + u * 0.17); s.material.opacity = 0.55 * (1 - u); });
    // captions
    const seg = SEG.find(s => t >= s[0] && t < s[1]) || SEG[SEG.length - 1];
    const fade = Math.min(1, (t - seg[0]) / 0.4, (seg[1] - t) / 0.4);
    const day = document.getElementById('day'), cap = document.getElementById('cap');
    day.textContent = seg[2]; day.style.opacity = seg[2] ? fade : 0; cap.textContent = seg[3]; cap.style.opacity = t > seg[0] + 0.5 ? fade : 0;
    document.getElementById('black').style.opacity = Math.max(1 - t / 0.6, (t - (DUR - 0.8)) / 0.8, 0);
    ren.render(scene, cam);
  };
  window.DUR = DUR;
})();
