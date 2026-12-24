const SCENE = (() => {
  const base = { sunk: 1, hood: 1, rocks: 18 };
  const flashOn = t => { mirror.visible = true; const p = wpos(nadia.P.handR); mirror.position.copy(p).add(V(0, .08, .05)); mirror.rotation.set(PI / 2 - .5, 0, 0);
    if (Math.sin(t * 9) > 0) { flash.visible = true; flash.position.copy(mirror.position); flash.scale.setScalar(.7 + .5 * Math.sin(t * 9)); } };
  const up = (t, p = {}) => act(nadia, .2, 1.1, .35, Object.assign({ handR: V(.24, .78, .25), pitch: -.4, brow: -.3, mouth: 'line' }, p), t);
  const kid = (t, p = {}) => act(sami, 1.15, 1.2, -.2, Object.assign({ handR: V(.3, .75 + .15 * Math.sin(t * 10), .15), mouth: 'open', pitch: -.4, bob: Math.abs(Math.sin(t * 8)) * .06 }, p), t);
  return CHAPTER(4, 'The Signal', {
    c4_n1: { cam: [[-1.6, .8, 4.2], [-1.2, .7, 3.8]], look: [[0, 1.5, -1], [1, 2.6, -4]], fov: 48, run(t, u) { world(t, 'dawn', Object.assign({ plane: [-12 + u * 9, 7, -14] }, base));
      act(nadia, -.3, .4, .3, { pitch: -.5, brow: -.1, mouth: 'open' }, t); act(sami, .6, .55, -.1, { pitch: -.6, mouth: 'open', brow: .1 }, t); } },
    c4_n2: { cam: [[1.9, 1.3, 3.6], [1.5, 1.35, 3.0]], look: [[.25, 1.25, 1]], fov: 36, run(t) { world(t, 'dawn', base); up(t, { pitch: -.1, look: [.4, .4] }); mirror.visible = true; mirror.position.copy(wpos(nadia.P.handR)).add(V(0, .08, .05)); mirror.rotation.set(PI / 2 - .5, 0, 0); } },
    c4_n3: { cam: [[.6, 1.7, 3.4]], look: [[.45, 1.5, 1]], fov: 34, key: '<em>FLASH</em> THE SKY', run(t) { world(t, 'dawn', base); up(t); flashOn(t); } },
    c4_n4: { cam: [[-2.6, .6, 4.6]], look: [[1.5, 3.4, -5]], fov: 52, run(t, u) { const a = ease(u); world(t, 'dawn', Object.assign({ plane: [-3 + u * 7, 7 - 2.2 * a, -14 + 6 * a], planeRy: -.9 * a, planeRz: .55 * Math.sin(a * PI) }, base)); up(t, { mouth: 'open' }); kid(t); flashOn(t); } },
    c4_ortiz1: { cam: [[.4, 1.5, 5.4], [.2, 1.4, 4.6]], look: [[.2, .95, .4]], fov: 40, run(t) { world(t, 'dawn', Object.assign({ truck: -4.2 }, base));
      act(ortiz, -1.25, 1.0, .9, { talk: true, mouth: 'smile', brow: -.1, handR: V(.25, .15, .42) }, t); act(nadia, .2, 1.05, -.95, { mouth: 'smile', brow: .25, handL: V(-.15, .2, .3) }, t); act(sami, .95, 1.3, -.8, { mouth: 'smile' }, t); bottles[0].visible = true; bottles[0].position.copy(G.worldToLocal(wpos(sami.P.handR))).add(V(0, -.05, .05)); } },
    c4_n5: { cam: [[0, 1.6, 6], [0, 2.4, 7.5]], look: [[0, 1, -1]], fov: 42, key: 'TELL SOMEONE YOUR <em>ROUTE</em>', run(t, u) { world(t, 'dawn', Object.assign({ truck: -3.4 + u * 1.2 }, base));
      act(ortiz, 1.9, .9, -.3, { mouth: 'smile' }, t); act(nadia, .2, 1.0, 0, { mouth: 'smile', brow: -.1, handR: V(.45, .2, .15) }, t); act(sami, .85, 1.05, 0, { mouth: 'smile', handL: V(-.4, .05, .1) }, t); } },
    c4_n6: { cam: [[0, 2.4, 7.5], [0, 7, 15]], look: [[0, 1, -2], [0, 2, -6]], fov: 46, key: 'DAY ZERO <em>STORIES</em>', run(t) { world(t, 'dawn', Object.assign({ truck: -3 }, base));
      act(ortiz, 1.9, .9, -.3, { mouth: 'smile' }, t); act(nadia, .2, 1.0, 0, { mouth: 'smile', handR: V(.3, .7 + .06 * Math.sin(t * 7), .2) }, t); act(sami, .85, 1.05, 0, { mouth: 'smile', handR: V(.3, .7 + .06 * Math.sin(t * 7 + 1), .2) }, t); } },
  }, 3);
})();
