const SCENE = (() => {
  const boy = Kit.actor('Boy', 'narrator', { top: '#2f9e6b', bottom: '#2f4570', shoe: '#e4483d', hood: '#278a5c' });
  const skin = '#b8754a', add = faceOf(boy, { skin, eye: 1.3, blush: .2, nose: .045 });
  // curly black hair
  for (let i = 0; i < 70; i++) { const a = i * 2.39996, r = Math.sqrt((i + .5) / 70) * 1.28, x = .34 * Math.sin(r) * Math.cos(a), z = .34 * Math.sin(r) * Math.sin(a) - .04, y = .34 * Math.cos(r); if (z > .17 && y < .25) continue; add(new T.SphereGeometry(.095, 12, 10), '#211b2c', x, y + .02, z); }
  for (const x of [-.355, .355]) add(new T.SphereGeometry(.07, 14, 10), skin, x, -.02, 0);
  // half-closed lids: a skin-coloured cap over the top half of each eye, slightly bigger than the white
  boy.F.eyes.forEach(e => { const lid = new T.Mesh(new T.SphereGeometry(.057, 24, 12, 0, PI * 2, 0, PI / 2), boy.head.children[0].material); lid.scale.set(2.42, 1.74, 1.75); lid.position.set(0, .012, -.018); e.add(lid); const br = part(new T.CapsuleGeometry ? new T.CapsuleGeometry(.014, .13, 4, 8) : new T.BoxGeometry(.16, .028, .02), '#15110f', null); br.rotation.z = PI / 2; br.position.set(0, .118, .062); e.add(br);
    const line = new T.Mesh(new T.TorusGeometry(.136, .008, 8, 28, PI), new T.MeshBasicMaterial({ color: '#15110f' })); line.rotation.x = PI / 2; line.scale.set(1, .72, 1); line.position.set(0, .012, -.018); e.add(line); });
  // hoodie details ride on the torso, sneaker soles on the feet
  const T0 = boy.P.torso, add2 = (par, geo, col, x, y, z, s = 's') => { const m = part(geo, col, s); m.position.set(x, y, z); par.add(m); return m; };
  for (const x of [-.05, .05]) { add2(T0, new T.CylinderGeometry(.008, .008, .16, 8), '#ffffff', x, .1, .17, null); add2(T0, new T.SphereGeometry(.014, 8, 6), '#ffffff', x, .015, .172, null); }
  const pk = add2(T0, new T.BoxGeometry(.2, .12, .03), '#278a5c', 0, -.13, .155);
  for (const s of ['L', 'R']) { add2(boy.P['foot' + s], new T.BoxGeometry(.15, .025, .26), '#ffffff', 0, -.035, .01, null); const toe = add2(boy.P['foot' + s], new T.SphereGeometry(.07, 16, 10), '#e4483d', 0, 0, .09); toe.scale.set(1, .7, .9); }
  const S = Kit.outdoor('town', 900, { sky: ['#6fc0f5', '#b8e2ff', '#eaf6ff'], ground: '#d9b98c', groundSize: 80 });
  const G = S.g; Kit.light(S, 'day');
  // shop with striped awning
  bx(G, 3.2, 2.9, .4, '#6db7a4', -2.0, 1.45, -2.4, 'm'); bx(G, 1.5, 1.25, .1, '#f9e2a6', -2.55, 1.15, -2.15); for (const y of [.95, 1.42]) { bx(G, 1.34, .05, .14, '#8a5a3a', -2.55, y - .16, -2.1); for (let i = 0; i < 8; i++) bx(G, .1, .28, .1, ['#d9594c', '#4f86c6', '#e2a93b', '#6b9e4a', '#9a62b0'][(i + (y > 1 ? 2 : 0)) % 5], -3.1 + i * .16, y, -2.08); }
  bx(G, .8, 1.85, .1, '#8a5a3a', -1.05, .93, -2.15); bx(G, .56, .75, .05, '#cfeaf5', -1.05, 1.35, -2.08); solid(G, new T.SphereGeometry(.045, 10, 8), '#f3c94b', -.78, .85, -2.08);
  for (let i = 0; i < 10; i++) { const a = bx(G, .32, .12, .7, i % 2 ? '#ffffff' : '#3d6fb6', -3.44 + i * .32, 2.3, -1.9); a.rotation.x = .45; }
  for (const [x, w, h, col, roof, z] of [[1.3, 1.3, 2.0, '#f4cf8a', '#b4553f', -3.6], [2.9, 1.5, 1.6, '#e79a8c', '#7a5aa6', -3.1]]) { bx(G, w, h, .6, col, x, h / 2, z, 'm'); const rf = solid(G, new T.ConeGeometry(w * .78, .75, 4), roof, x, h + .36, z, 'm'); rf.rotation.y = PI / 4; for (const dx of [-.3, .3]) for (let y = .55; y < h - .2; y += .7) bx(G, .28, .34, .04, '#eaf7ff', x + dx, y, z + .32); }
  for (const [x, z] of [[.35, -2.9], [4.2, -2.4], [-4.3, -1.5]]) { cyl(G, .07, 1.0, '#8a5a3a', x, .5, z); for (const [dx, dy, r] of [[0, 1.35, .45], [-.26, 1.1, .3], [.28, 1.12, .3]]) solid(G, new T.SphereGeometry(r, 18, 14), '#55a84b', x + dx, dy, z); }
  bx(G, 8, .03, 1.6, '#8d8fa3', 2.4, .02, 1.6).position.set(5.3, .02, .2); for (let i = 0; i < 6; i++) bx(G, .5, .02, .09, '#f4f2ea', 2.0 + i * .8, .05, .2);
  return { n: 7, title: '', bars: false, cues: [], dur: 9, keys: [],
    update(t) { Kit.reset();
      const turn = PI * 2 * ramp(t, 2.2, 5.6), wave = ramp(t, 6.0, 6.5) * (1 - ramp(t, 8.0, 8.5));
      putIn(boy, 'town', 0, 0, turn, 'stand', 0); boy.g.position.y = GROUND.stand;
      pose(boy, { mode: 'stand', brow: -.1, mouth: wave > .3 ? 'smile' : 'line', handL: V(-.3, .16, .2), handR: V(lerp(.3, .5, wave), lerp(.16, .72, wave), .2).add(V(.07 * wave * Math.sin(t * 9), 0, 0)), look: [.25 * Math.sin(t * .9), .05], blink: false, bob: .008 * Math.sin(t * 2.4) }, t);
      const w = (k, a, b) => { boy.P[k].scale.set(a, 1, b); }; w('torso', 1.5, 1.2); boy.P.pelvis.scale.set(1.36, .86, 1.15);
      for (const [s, x] of [['L', -.035], ['R', .035]]) { w('thigh' + s, 1.3, 1.3); w('shin' + s, 1.38, 1.38); boy.P['foot' + s].scale.set(1.3, 1.3, 1.25); for (const k of ['thigh', 'shin', 'foot']) boy.P[k + s].position.x += x; }
      boy.head.scale.setScalar(1.12); boy.F.brows.forEach(b => { b.visible = false; }); boy.F.hl.forEach(b => { b.visible = false; }); },
    shots: [{ t0: 0, t1: 9, set: 'town', cam: [[0, 1.3, 4.1]], look: [[0, 1.02, 0]], fov: 38 }] };
})();
