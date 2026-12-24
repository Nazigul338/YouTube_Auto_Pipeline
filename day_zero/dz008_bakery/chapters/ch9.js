const SCENE = { n: 9, title: '', bars: false, cues: [], dur: 1, keys: [],
  update(t) { world(0, { light: 'open', fallen: true });
    act(marta, 'street', -1.2, 0, .15, { mouth: 'smile', blink: false }, 0); act(leo, 'street', -.4, 0, .05, { mouth: 'open', brow: .5, blink: false }, 0);
    act(dana, 'street', .45, 0, -.05, { mouth: 'smile', blink: false }, 0); act(mom, 'street', 1.3, 0, -.15, { mouth: 'line', brow: .3, blink: false }, 0); },
  shots: [{ t0: 0, t1: 9, set: 'street', cam: [[0, 1.45, 3.9]], look: [[0, 1.15, 0]], fov: 40 }],
};
