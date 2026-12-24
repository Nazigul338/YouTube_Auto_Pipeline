const SCENE = (() => {
  const drive = t => { const x = -14 + t * 2.6; return x; };
  return CHAPTER(1, 'The Shortcut', {
    c1_n1: { cam: [[2.6, .7, 3.4], [1.6, 1.0, 4.6]], look: [[0, .9, -.6]], fov: 42, key: 'ONLY <em>2 BOTTLES</em>', run(t, u) { world(t, 'noon', { sunk: 1, bottles: 2, hood: 0 }); shade(t); } },
    c1_n2: { cam: [[0, 2.0, 7.5], [0, 1.9, 7]], look: [[0, 1, -1]], fov: 42, run(t, u) { world(t, 'noon', { carX: -6 + u * 7 }); } },
    c1_sami1: { cam: [[2.4, 1.45, 3.3]], look: [[-.1, 1.1, .3]], fov: 36, run(t) { world(t, 'noon', { carX: -2.6 });
      act(sami, .25, .45, -.1, { mode: 'stand', brow: .4, mouth: 'open', talk: true, handR: V(.34, .2, .25), pitch: -.1 }, t); act(nadia, -.6, .35, .55, { mouth: 'smile', handL: V(-.2, .1, .3) }, t); } },
    c1_n3: { cam: [[-4.6, 1.2, 3.2], [-3.6, .9, 2.6]], look: [[-1, .5, -.6]], fov: 42, run(t, u) { world(t, 'noon', { sunk: Math.min(1, u * 1.6), carX: Math.sin(t * 24) * .03 * (1 - u) });
      for (let i = 0; i < 14; i++) if (u < .7) { const d = Kit.sand[i]; d.visible = true; const q = (t * 2 + i * .13) % 1; d.position.set(-1.1 - q * 1.6 + 300, .15 + Math.sin(q * PI) * .5 * (1 + i % 3 * .3), -1 + (i % 2 ? .8 : -.8) + (i % 5) * .04); d.scale.setScalar(1 - q); } } },
    c1_nadia1: { cam: [[.6, 1.45, 3.0]], look: [[-.9, 1.15, .2]], fov: 34, run(t) { world(t, 'noon', { sunk: 1 });
      act(nadia, -.9, .25, .25, { brow: -.45, mouth: 'open', talk: true, handL: V(-.2, .72, .14), handR: V(.2, .72, .14), lean: .08 + .05 * Math.sin(t * 9) }, t); } },
    c1_n4: { cam: [[0, 1.0, 5.2], [0, 3.6, 9]], look: [[0, 1.3, -1], [0, 1.6, -3]], fov: 46, key: 'NO SIGNAL', run(t) { world(t, 'noon', { sunk: 1 });
      act(nadia, -.5, .55, 0, { handR: V(.22, .8, .3), pitch: -.3, brow: .4, mouth: 'frown' }, t); Kit.phoneIn(nadia); act(sami, .6, .7, -.3, { brow: .5, mouth: 'frown', handR: V(.14, .55, .25), pitch: -.35 }, t); } },
  });
})();
