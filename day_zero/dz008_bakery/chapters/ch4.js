const SCENE = (() => {
  const w = (t, o = {}) => world(t, Object.assign({ dust: 20, rolls: 2 }, o));
  const both = (t, mp = {}, lp = {}) => { M(t, mp); Lp(t, lp); };
  const scared = { brow: .7, mouth: 'open', handL: V(-.3, .6, .15), handR: V(.3, .6, .15), pitch: -.25 };
  const crawl = (t, u, p = {}) => Lp(t, Object.assign({ mode: 'kneel', lean: .7, pitch: -.3, handL: V(-.15, .05, .55 + .12 * Math.sin(t * 8)), handR: V(.15, .05, .55 - .12 * Math.sin(t * 8)), brow: .7, mouth: 'open' }, p), .7 + .75 * u, .5, 1.2);
  return CHAPTER(4, 'The Aftershock', [
    ['wideR', (t, u) => { w(t, { shake: u > .55 ? .045 : 0, dust: u > .55 ? 70 : 10 }); both(t, { eyes: u > .55 ? 'open' : 'closed' }, u > .55 ? scared : { eyes: 'closed' }); }, '<em>AFTERSHOCK</em>'],
    ['ceil', t => { w(t, { shake: .05, dust: 70 }); both(t, { pitch: -.4 }, scared); }],
    ['cuL', t => { w(t, { shake: .035, dust: 70 }); both(t, {}, Object.assign({}, scared, say)); }],
    ['beam', (t, u) => { w(t, { shake: .02, dust: 50 }); M(t, { yaw: .8 }); crawl(t, u * .7); }],
    ['cuM', t => { w(t, { shake: .012, dust: 45 }); M(t, Object.assign({ brow: -.4, yaw: .6, handR: V(.6, .45, .25) }, say)); crawl(t, .7); }],
    [{ cam: [[0, 1.05, 3.0]], look: [[1.25, .7, .45]], fov: 36 }, t => { w(t, { shake: .02, dust: 45 }); M(t, { yaw: .8 }); crawl(t, .7, Object.assign({ yaw: -1.3 }, say)); }],
    ['twoL', t => { w(t, { shake: .01 }); M(t, Object.assign({ yaw: .7, brow: -.2, handR: V(.45, .7, .15) }, say)); crawl(t, .7, { yaw: -1.2, mouth: 'line' }); }, 'BACK TO <em>COVER</em>'],
    ['beam', t => { w(t, { shake: .008 }); crawl(t, .7, { handL: V(-.15, .05, .55), handR: V(.15, .05, .55), mouth: 'line' }); }],
    [{ cam: [[1.0, 1.2, 3.8], [1.05, 1.15, 3.4]], look: [[1.2, .65, .4]], fov: 36 }, t => { w(t, { shake: .008 }); crawl(t, .7, { eyes: 'closed', mouth: 'line', pitch: .1 }); }],
    ['beam', (t, u) => { w(t); both(t, { yaw: .5 }, { handR: V(.02, .68, .22) }); const d = track([[t - u * 4, 1.4, .5], [t + (1 - u) * 4, .66, .2]], t); Lp(t, { mode: 'kneel', brow: .4, handR: V(.02, .68, .22) }, d.x, d.z, -.4); }],
    ['beam', (t, u) => { w(t, { beam: ease(u * 2.4), shake: u < .42 ? .05 : 0, dust: 70 }); both(t, { yaw: .5, brow: .5, mouth: 'open' }, { yaw: .9, brow: .7, mouth: 'open' }); }, 'THE <em>GAP</em> IS GONE'],
    ['cuL', t => { w(t, { beam: 1 }); both(t, {}, { yaw: .9, brow: .6, mouth: 'open', look: [1, 0] }); }],
    [{ cam: [[-.4, 1.15, 2.8]], look: [[.6, .95, .2]], fov: 34 }, t => { w(t, { beam: 1 }); both(t, {}, Object.assign({ yaw: .6, brow: .4 }, say)); }],
    ['cuM', t => { w(t, { beam: 1 }); both(t, Object.assign({ brow: -.15, yaw: .4, mouth: 'smile' }, say), {}); }],
    ['pipe', t => { w(t, { beam: 1 }); M(t, { yaw: -.6 }); knocker(t, { brow: .6, handL: V(-.14 + .04 * Math.sin(t * 31), .3 + .05 * Math.sin(t * 27), .36) }); }],
  ], 1.6);
})();
