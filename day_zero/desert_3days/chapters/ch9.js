const SCENE = { n: 9, title: '', bars: false, cues: [], dur: 1, keys: [],
  update(t) { world(t, 'noon', { sunk: 1, hood: 1, carX: -1.2 });
    act(nadia, .35, 1.3, -.15, { brow: .55, mouth: 'open', handR: V(.3, .22, .4), lean: .05, look: [-.2, 0], blink: false }, t);
    act(sami, 1.1, 1.75, -.4, { blink: false, brow: .65, mouth: 'frown', handL: V(-.14, .4, .25), pitch: -.1 }, t);
    const b = bottles[0]; b.visible = true; b.position.copy(G.worldToLocal(wpos(nadia.P.handR))).add(V(0, -.06, .06)); b.scale.setScalar(1.25); },
  shots: [{ t0: 0, t1: 9, set: 'desert', cam: [[.15, 1.15, 4.3]], look: [[-.05, 1.25, .5]], fov: 36 }],
};
