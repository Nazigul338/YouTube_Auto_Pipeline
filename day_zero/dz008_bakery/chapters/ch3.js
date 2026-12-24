const SCENE = (() => {
  const w = (t, o = {}) => world(t, Object.assign({ dust: 14, tray: false }, o));
  const both = (t, mp = {}, lp = {}) => { M(t, mp); Lp(t, lp); };
  const ank = { pitch: .45, lean: .3, handR: V(.2, .15, .45), handL: V(-.05, .15, .45), brow: .4, mouth: 'frown' };
  return CHAPTER(3, 'The Pipe', [
    ['wideL', t => { w(t); both(t, { eyes: 'closed' }, { pitch: .3 }); }],
    ['floor', t => { w(t); both(t, ank, { pitch: .4, look: [-1, -1] }); }, 'HER <em>ANKLE</em>'],
    ['cuL', t => { w(t); both(t, {}, Object.assign({ brow: -.2, yaw: .6, handR: V(.55, .45, .1) }, say)); }],
    ['cuM', t => { w(t); both(t, Object.assign({ brow: .5, yaw: .4 }, say), { yaw: .5 }); }],
    [{ cam: [[-.2, .7, 3.2], [.1, .6, 3.0]], look: [[1.9, .9, -.2], [2.0, 1.9, -.4]], fov: 46 }, t => { w(t); both(t, {}, { yaw: .7, pitch: -.35, mouth: 'open' }); }],
    ['two', t => { w(t); both(t, {}, { brow: .2, pitch: .15, handR: V(.2, .1, .3) }); }, 'DO <em>NOT</em> DIG'],
    ['cuM', t => { w(t); both(t, Object.assign({ yaw: -.55, brow: -.2, handL: V(-.6, .5, .15) }, say), {}); }, 'FIND THE <em>PIPE</em>'],
    ['pipe', (t, u) => { w(t); M(t, { yaw: -.6 }); Lp(t, { mode: 'kneel', handL: V(-.25, .3 + .2 * Math.sin(u * 7), .45), brow: .1 }, -1.5 * ease(u) + .66 * (1 - ease(u)), .45, -2.0); }],
    ['pipeUp', t => { w(t); M(t); knocker(t, {}, true); }, '3 KNOCKS. <em>WAIT</em>'],
    [{ cam: [[-.3, 1.25, 3.0]], look: [[-1.35, .9, .35]], fov: 36 }, t => { w(t); M(t, { yaw: -.6 }); knocker(t, Object.assign({ yaw: 1.1 }, say), false); }],
    ['cuM', t => { w(t); both(t, Object.assign({ brow: .1, yaw: -.45, handR: V(.25, .55, .3) }, say), {}); }, 'METAL <em>CARRIES</em>'],
    ['pipe', t => { w(t); knocker(t, { brow: -.3 }); }],
    ['wide', t => { w(t); M(t, { look: [-1, 1], pitch: -.2 }); knocker(t, { pitch: -.35, yaw: -.3 }, false); }],
    ['pipeUp', t => { w(t); knocker(t); }],
    [{ cam: [[-1.1, 1.9, 3.4]], look: [[-1.2, .6, .3]], fov: 38 }, t => { w(t); M(t, { eyes: 'closed' }); knocker(t, { mouth: 'open', talk: false }); }],
    ['floor', (t, u) => { w(t, { tray: true, rolls: 6 }); both(t, { handR: V(.45, .2, .35), pitch: .4 }, { pitch: .4, look: [-1, -1] }); }, '1 BOTTLE. A FEW <em>ROLLS</em>'],
    ['cuL', t => { w(t, { tray: true, rolls: 3 }); both(t, { mouth: 'smile' }, Object.assign({ yaw: -.45, brow: .2, handR: V(.15, .45, .4) }, say)); }],
    ['cuM', t => { w(t, { tray: true, rolls: 3 }); both(t, Object.assign({ mouth: 'smile', brow: -.15, yaw: .5, handR: V(.25, .5, .4) }, say), {}); }],
    ['two', t => { w(t, { tray: true, rolls: 3 }); const b = Math.abs(Math.sin(t * 8)); both(t, { mouth: 'smile', yaw: .4 }, { mouth: 'smile', brow: -.2, eyes: 'closed', bob: b * .03, yaw: -.3 }); }],
  ], 1.6);
})();
