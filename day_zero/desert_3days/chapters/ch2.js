const SCENE = (() => CHAPTER(2, 'Stay or Walk', {
  c2_n1: { cam: [[-3.4, 1.6, 3.6], [-3.0, 1.5, 3.2]], look: [[.4, .9, .2]], fov: 40, run(t) { world(t, 'noon', { sunk: 1 });
    act(nadia, .2, .8, PI / 2, { brow: .2, mouth: 'line', handR: V(.16, .42, .3), pitch: -.05, look: [.3, 0] }, t); act(sami, -.7, .7, PI / 2.3, { brow: .3 }, t); } },
  c2_nadia1: { cam: [[3.4, 1.5, 3.7]], look: [[.8, 1.15, .6]], fov: 36, run(t) { world(t, 'noon', { sunk: 1 });
    act(nadia, 1.1, .8, .65, { brow: -.3, mouth: 'open', talk: true, handL: V(-.45, .3, .2) }, t); } },
  c2_n2: { cam: [[0, 7.5, 9], [0, 9.5, 11]], look: [[1, 0, -.5]], fov: 46, key: 'STAY WITH THE <em>CAR</em>', run(t, u) { world(t, 'noon', { sunk: 1 });
    go(nadia, [[t - u * 6, 2.4, 1.4], [t + (1 - u) * 6, 5.6, 2.6, PI / 2]], t, { brow: .2 }); act(sami, 2.0, .9, PI / 2, { brow: .4 }, t); } },
  c2_n3: { cam: [[1.4, 1.2, 3.6], [1.0, 1.1, 3.0]], look: [[0, .7, 0]], fov: 38, run(t) { world(t, 'noon', { sunk: 1, bottles: 2 }); shade(t, { mouth: 'smile', brow: -.2 }, { mouth: 'line' }); } },
  c2_n4: { cam: [[6.6, 2.6, 5.0], [6.0, 2.9, 4.6]], look: [[2.6, .4, .2]], fov: 44, key: 'HOOD UP. BIG <em>X</em>', run(t, u) { world(t, 'noon', { sunk: 1, hood: Math.min(1, u * 4), rocks: Math.floor(u * 22) });
    act(nadia, 2.55, .55, PI / 2 + .25, { mode: 'kneel', lean: .5 + .2 * Math.sin(t * 4), handR: V(.14, -.2, .55), handL: V(-.14, -.2, .55), pitch: .4 }, t);
    go(sami, [[t - u * 8, 2.6, 2.6], [t + (1 - u) * 8, 3.6, 2.1]], t, { handR: V(.1, .2, .34), handL: V(-.1, .2, .34), mouth: 'smile' }); } },
  c2_n5: { cam: [[-2.6, 1.3, 2.8]], look: [[0, .6, .1]], fov: 36, run(t) { world(t, 'noon', { sunk: 1, hood: 1, rocks: 18, bottles: 2 }); shade(t, { brow: 0 }, { brow: .1, mouth: 'line', look: [1, 0] }); } },
  c2_n6: { cam: [[0, 1.5, 6.4], [0, 2.4, 8.2]], look: [[0, .8, -1], [0, 1.2, -2]], fov: 42, key: 'SAVE YOUR <em>STRENGTH</em>', run(t) { world(t, 'noon', { sunk: 1, hood: 1, rocks: 18, bottles: 2 }); shade(t, { eyes: 'closed' }, { eyes: 'closed', mouth: 'line' }); } },
}))();
