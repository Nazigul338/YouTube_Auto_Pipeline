const SCENE = (() => {
  const day2 = { sunk: 1, hood: 1, rocks: 18 };
  const huddle = (t, a = {}, b = {}) => { act(nadia, -.2, .15, .25, Object.assign({ mode: 'floor', brow: .4, handR: V(.5, .28, .15) }, a), t); act(sami, .36, .2, -.3, Object.assign({ mode: 'floor', brow: .55, mouth: 'frown', handR: V(.12, .25, .28), handL: V(-.12, .25, .28) }, b), t); };
  return CHAPTER(3, 'The Lake That Was Not', {
    c3_n1: { cam: [[-5, 3.4, 8], [-3.4, 2.2, 6]], look: [[0, 1.6, -2]], fov: 46, run(t) { world(t, 'night', day2); huddle(t); } },
    c3_sami1: { cam: [[1.5, 1.0, 2.2]], look: [[.3, .66, .2]], fov: 33, run(t) { world(t, 'night', day2); huddle(t, { yaw: .5 }, { talk: true, yaw: -.35 }); } },
    c3_nadia1: { cam: [[-1.3, 1.2, 2.4]], look: [[0, .72, .15]], fov: 34, run(t) { world(t, 'night', day2); huddle(t, { talk: true, mouth: 'open', yaw: .55, brow: .2 }, { yaw: -.4, mouth: 'line' }); } },
    c3_n2: { cam: [[1.2, 1.1, 3.6], [.9, .95, 3.0]], look: [[0, .55, .4]], fov: 38, key: '1 BOTTLE <em>LEFT</em>', run(t, u) { world(t, 'noon', Object.assign({ bottles: 2 }, day2));
      const k = ease(Math.min(1, u * 2.2)); bottles[0].rotation.z = -PI / 2 * k; bottles[0].position.y = .065 * k; shade(t, { pitch: .4, look: [0, -1] }, { eyes: 'closed' }); } },
    c3_n3: { cam: [[-2.4, 2.1, 3.6], [-1.6, 2.0, 2.8]], look: [[5, .2, -5]], fov: 40, run(t, u) { world(t, 'noon', Object.assign({ lake: .95 * ease(u * 1.5) * (.85 + .15 * Math.sin(t * 9)) }, day2));
      act(sami, .4, .8, 2.25, { brow: -.1, mouth: 'open', handR: V(.2, .55, .5) }, t); } },
    c3_sami2: { cam: [[3.0, 1.15, 2.4]], look: [[0, .9, .6]], fov: 38, run(t) { world(t, 'noon', Object.assign({ lake: .9 }, day2));
      act(sami, .5, .8, .95, { brow: -.2, mouth: 'open', talk: true, handL: V(-.45, .5, .1), bob: Math.abs(Math.sin(t * 9)) * .04 }, t); act(nadia, -1.0, .2, 1.2, { brow: .5, mouth: 'frown' }, t); } },
    c3_n4: { cam: [[0, 3.4, 5], [0, 4.0, 6]], look: [[8, 0, -6]], fov: 40, key: 'IT IS A <em>MIRAGE</em>', run(t, u) { world(t, 'noon', Object.assign({ lake: .92 * (1 - ease(u * 1.1)) * (.8 + .2 * Math.sin(t * 13)) }, day2)); } },
    c3_n5: { cam: [[.2, 1.0, 4.0], [.1, .85, 2.8]], look: [[.05, .62, .5]], fov: 38, run(t) { world(t, 'noon', day2);
      act(nadia, -.3, .6, .25, { mode: 'kneel', brow: .1, mouth: 'smile', handR: V(.52, .18, .12), yaw: .5 }, t); act(sami, .36, .65, -.3, { brow: .4, mouth: 'line', handL: V(-.45, .02, .1), yaw: -.45 }, t); } },
  });
})();
