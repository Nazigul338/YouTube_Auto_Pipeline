const SCENE = (() => {
  const w = (t, o = {}) => world(t, Object.assign({ beam: 1, sacks: true, rolls: 1, dust: 6 }, o));
  const M2 = (t, p = {}) => M(t, Object.assign({ eyes: 'closed', lean: -.1, pitch: .25 }, p));
  const hit = (t, p = {}, on = true) => { knocker(t, p, on); inHand(leo, spoon, .02, .08, 'handL'); };
  return CHAPTER(6, 'The Answer', [
    ['wideL', t => { w(t, { phone: true }); M2(t); Lp(t, { handR: V(.2, .45, .42), pitch: .25 }); showPhone(leo); }, '<em>6%</em>'],
    ['floor', t => { w(t); const b = .5; M2(t); Lp(t, { pitch: .5, look: [-1, -1] }); bottle.position.set(0, 0, .75); bottle.scale.setScalar(1.15); }, 'HALF A <em>BOTTLE</em>'],
    ['cuL', t => { w(t); M2(t); Lp(t, Object.assign({ brow: .7, yaw: -.55, handL: V(-.5, .4, .15) }, say)); }],
    ['cuM', t => { w(t); M2(t, Object.assign({ brow: .5, pitch: .15 }, say)); Lp(t, { yaw: -.5 }); }],
    ['two', t => { w(t); M2(t); Lp(t, Object.assign({ yaw: -.55, brow: .6, handL: V(-.55, .35, .15) }, say)); }],
    ['cuM', t => { w(t); M(t, Object.assign({ brow: 0, pitch: .05 }, say)); Lp(t, { yaw: -.5, mouth: 'smile' }); }],
    ['pipe', t => { w(t); hit(t, { brow: -.2 }); }, 'USE A <em>SPOON</em>'],
    [{ cam: [[-.5, 1.0, 2.6], [-.7, .98, 2.3]], look: [[-1.45, .9, .45]], fov: 34 }, (t, u) => { w(t); hit(t, u < .5 ? { eyes: 'closed', pitch: .45, mouth: 'frown' } : { brow: -.5, mouth: 'line' }, u > .5); }, 'ROUND <em>31</em>'],
    ['pipeUp', t => { w(t); hit(t, { pitch: -.45, mouth: 'open' }, false); if (Math.sin(t * 7) > 0) knockRings(t, 2.0); }, 'THE PIPE <em>ANSWERED</em>'],
    ['pipeUp', t => { w(t); hit(t, { pitch: -.45, mouth: 'open', brow: .3 }, false); knockRings(t, 2.4); }],
    ['pipe', t => { w(t); M(t, { yaw: -.6, mouth: 'line' }); hit(t, Object.assign({ yaw: 1.2, brow: .4 }, say), false); }],
    ['wide', t => { w(t); M(t, { yaw: -.5 }); hit(t, { pitch: -.3 }, t % 1.8 < .9); }],
    ['ceil', (t, u) => { w(t, { light: 'dark', dust: 30 }); M(t, { pitch: -.45, mouth: 'open' }); hit(t, { pitch: -.45 }, false); knockRings(t, 2.6); }],
    ['pipeUp', t => { w(t); hit(t, Object.assign({ pitch: -.45, brow: .3 }, say), false); }],
    [{ cam: [[-.2, 1.4, 3.6], [-.5, 1.3, 3.2]], look: [[-1.3, .85, .3]], fov: 38 }, t => { w(t); M(t, { mouth: 'smile', yaw: -.5 }); hit(t, { handR: V(.02, .68, .22), brow: -.1 }); }, 'TAP SO THEY CAN <em>FOLLOW</em>'],
  ], 1.8);
})();
