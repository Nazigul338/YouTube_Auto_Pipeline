const SCENE = (() => {
  const w = (t, o = {}) => world(t, Object.assign({ beam: 1, sacks: true, rolls: 2, dust: 8 }, o));
  const close = (t, mp = {}, lp = {}) => { M(t, Object.assign({ handL: V(-.1, .4, .22), handR: V(.1, .4, .22) }, mp), -.42); Lp(t, Object.assign({ handL: V(-.1, .4, .22), handR: V(.1, .4, .22) }, lp), .46); };
  const warmCu = { cam: [[.3, 1.1, 2.5], [.2, 1.08, 2.25]], look: [[-.35, .92, .2]], fov: 34 }, leoCu = { cam: [[-.3, 1.12, 2.5], [-.2, 1.1, 2.3]], look: [[.45, .98, .2]], fov: 34 };
  const memo = (t, hand) => close(t, Object.assign({ pitch: .1, brow: .3, handR: V(.15, hand, .35) }, say), { yaw: -.5 });
  return CHAPTER(5, "Marta's Story", [
    ['wide', t => { w(t); const s = .006 * Math.sin(t * 24); M(t, { bob: s }, -.62); Lp(t, { bob: -s, brow: .5 }, .66); }, 'THE <em>COLD</em>'],
    ['twoL', (t, u) => { w(t); M(t, {}, -.62 + .2 * ease(u)); Lp(t, {}, .66 - .2 * ease(u)); }, 'STAY <em>CLOSE</em>'],
    [leoCu, t => { w(t); close(t, {}, Object.assign({ yaw: -.5, brow: .6 }, say)); }],
    [warmCu, t => { w(t); close(t, Object.assign({ yaw: .45, mouth: 'smile', brow: .1 }, say), {}); }],
    [leoCu, t => { w(t); close(t, { yaw: .4 }, Object.assign({ yaw: -.45, brow: .1 }, say)); }],
    [warmCu, t => { w(t); memo(t, .4); }],
    [{ cam: [[-1.5, 1.25, 2.7]], look: [[-.3, .85, .2]], fov: 34 }, t => { w(t); memo(t, .55); }],
    [warmCu, t => { w(t); close(t, Object.assign({ brow: 0, mouth: 'smile', handR: V(.2, .55, .4) }, say), {}); }, 'THE NEXT <em>SMALL</em> THING'],
    [leoCu, t => { w(t); close(t, {}, { pitch: .35, look: [0, -1], brow: .4 }); }],
    [{ cam: [[.45, 2.3, 2.8]], look: [[.35, .45, .25]], fov: 36 }, t => { w(t); close(t, { eyes: 'closed' }, { pitch: .45, brow: .5, mouth: 'frown' }); }],
    [{ cam: [[1.7, 1.0, 2.2]], look: [[.35, .85, .2]], fov: 34 }, t => { w(t); close(t, {}, { pitch: -.1, brow: .3, look: [-1, 0] }); }],
    [{ cam: [[0, 1.0, 3.4], [0, 1.05, 2.9]], look: [[0, .85, .2]], fov: 36 }, t => { w(t); close(t, { mouth: 'smile', yaw: .3 }, { pitch: -.1, brow: -.1 }); }],
    [warmCu, t => { w(t); close(t, Object.assign({ yaw: .5, brow: -.2 }, say), {}); }],
    ['pipe', (t, u) => { w(t); M(t, { yaw: -.6 }, -.42); const x = .46 - 1.96 * ease(u * 1.5); Lp(t, { mode: 'kneel', handL: V(-.3, .35, .45) }, x, .45, -2.0); }],
    ['pipeUp', t => { w(t); M(t, {}, -.42); knocker(t, { brow: -.3, mouth: 'line' }); }, 'KNOCK <em>AGAIN</em>'],
  ], 1.8);
})();
