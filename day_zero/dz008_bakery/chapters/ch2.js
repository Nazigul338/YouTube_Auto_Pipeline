const SCENE = (() => {
  const w = (t, o = {}) => world(t, Object.assign({ dust: 40, tray: false }, o));
  const both = (t, mp = {}, lp = {}) => { M(t, mp); Lp(t, lp); };
  const cough = t => ({ lean: .25 + .12 * Math.max(0, Math.sin(t * 9)), handR: V(.05, .72, .22), eyes: 'closed', mouth: 'open' });
  const cover = { handR: V(.02, .68, .22), brow: .2 };
  return CHAPTER(2, 'In the Dark', [
    ['wide', t => { w(t, { dust: 70 }); both(t, cough(t), cough(t + .4)); }],
    ['cuL', t => { w(t); both(t, {}, Object.assign({ brow: .7, yaw: -.5 }, say)); }],
    ['cuM', t => { w(t); both(t, Object.assign({ yaw: .35, handR: V(.1, .5, .3) }, say), cough(t)); }, 'COVER YOUR <em>MOUTH</em>'],
    ['low', t => { w(t, { dust: 70 }); both(t, cover, cover); }],
    ['cuL', t => { w(t, { phone: false }); both(t, {}, Object.assign({ handR: V(.3, .4, .35), yaw: -.4 }, say)); inHand(leo, matchbox); }],
    [{ cam: [[-.2, 1.2, 2.9]], look: [[-.45, .9, .2]], fov: 36 }, t => { w(t); both(t, Object.assign({ brow: -.5, yaw: .45, handR: V(.6, .45, .3) }, say), { brow: .5 }); inHand(leo, matchbox); }, 'NO <em>FLAME</em>'],
    [{ cam: [[1.0, 1.2, 2.2], [1.05, 1.15, 1.9]], look: [[.75, .8, .35]], fov: 34 }, t => { w(t); both(t, {}, { handR: V(.28, .42, .42), brow: .6, mouth: 'open', pitch: .35, look: [0, -1] }); inHand(leo, matchbox); }],
    [{ cam: [[.5, 1.5, 2.4]], look: [[.6, .2, .55]], fov: 36 }, (t, u) => { w(t); const k = ease(u * 1.4); both(t, {}, { handR: V(.28, .42 - .42 * k, .42), lean: .25 * k, pitch: .35 }); inHand(leo, matchbox, .02 - .02 * k); }],
    ['two', t => { w(t, { phone: true }); both(t, { look: [1, 0] }, { handR: V(.14, .5, .42), pitch: .15 }); showPhone(leo); }, '<em>38%</em>. NO SIGNAL'],
    ['cuL', t => { w(t, { phone: true }); both(t, {}, Object.assign({ handR: V(.2, .4, .42), brow: .6, yaw: -.3 }, say)); showPhone(leo); }],
    ['cuM', t => { w(t, { phone: true }); both(t, Object.assign({ brow: -.1, yaw: .45, mouth: 'smile' }, say), {}); }],
    ['cuL', t => { w(t, { phone: true }); both(t, {}, Object.assign({ pitch: .35, look: [0, -1], brow: .5 }, say)); showPhone(leo); }],
    ['wideR', t => { w(t, { phone: true }); both(t, { pitch: .25 }, { pitch: .4, handR: V(.14, .38, .42) }); showPhone(leo); }],
    [{ cam: [[-1.6, 1.3, 3.3]], look: [[0, .8, .15]], fov: 38 }, t => { w(t, { phone: true }); both(t, Object.assign({ brow: .1, yaw: .5, handR: V(.45, .3, .25) }, say), { yaw: -.45 }); showPhone(leo); }],
    [{ cam: [[.95, 1.45, 1.9], [.85, 1.35, 1.65]], look: [[.6, .85, .5]], fov: 34 }, t => { w(t, { phone: true }); both(t, {}, { handR: V(.16, .5, .45), handL: V(-.02, .42, .45), pitch: .35 }); showPhone(leo); }, '<em>TEXT</em>, DO NOT CALL'],
    ['two', t => { w(t, { phone: true }); both(t, { mouth: 'smile', brow: 0 }, { handR: V(.2, .55, .45) }); showPhone(leo); }],
    ['wide', (t, u) => { w(t, { phone: u < .55 }); both(t, {}, { handR: V(.2, .4, .4), pitch: .2 }); if (u < .55) showPhone(leo); else inHand(leo, phone); }, 'SAVE THE <em>BATTERY</em>'],
  ]);
})();
