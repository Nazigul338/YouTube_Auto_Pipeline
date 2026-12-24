const SCENE = (() => {
  const trapped = t => { M(t, { brow: .4 }); Lp(t, { brow: .5, mouth: 'frown' }); };
  const work = (t, mp = {}, lp = {}) => { act(marta, 'bakery', 1.9, -.85, .3, Object.assign({ mode: 'stand', mouth: 'smile', handR: V(.18, .3 + .08 * Math.sin(t * 5), .35), handL: V(-.18, .3 - .08 * Math.sin(t * 5), .35) }, mp), t);
    act(leo, 'bakery', -1.75, .7, .5, Object.assign({ mode: 'stand', brow: .1, mouth: 'line' }, lp), t); };
  const warm = (t, o = {}) => world(t, Object.assign({ light: 'warm' }, o));
  return CHAPTER(1, 'Ten Past Four', [
    ['two', t => { world(t, { phone: true, dust: 30 }); trapped(t); showPhone(leo); }, '<em>40 HOURS</em> UNDER'],
    ['pipe', t => { world(t, { dust: 25 }); M(t); knocker(t); }],
    ['wide', t => { warm(t); work(t); }, '<em>4:10</em> A.M.'],
    [{ cam: [[1.0, 1.7, 2.9], [1.4, 1.65, 2.6]], look: [[2.0, 1.2, -1.2]], fov: 40 }, t => { warm(t); work(t, {}, {}); }, '31 YEARS'],
    [{ cam: [[1.7, 1.75, 2.0]], look: [[1.9, 1.45, -.9]], fov: 34 }, t => { warm(t); work(t, Object.assign({ brow: -.3, yaw: -.5, handR: V(.35, .5, .3) }, say)); }],
    [{ cam: [[-1.0, 1.75, 3.2]], look: [[-1.75, 1.35, .7]], fov: 34 }, t => { warm(t); work(t, {}, Object.assign({ pitch: .1, brow: .2, eyes: 'closed' }, say)); }],
    [{ cam: [[-3.6, 1.9, 4.4], [-2.8, 1.8, 3.9]], look: [[-.6, 1.0, 0]], fov: 42 }, (t, u) => { warm(t); work(t); const r = track([[t - u * 6, -3.6, 1.2], [t + (1 - u) * 6, -1.7, .7]], t); act(leo, 'bakery', r.x, r.z, r.ry, { mode: r.moving ? 'walk' : 'stand', walk: r.phase, brow: .15 }, t); }, '3 WEEKS IN'],
    ['wideR', t => { warm(t); work(t, { brow: -.35, handR: V(.4, .45, .2) }, { brow: .3, mouth: 'frown', pitch: .3, handL: V(-.14, .15, .2) }); }],
    [{ cam: [[1.0, 1.9, 3.4]], look: [[1.2, 1.35, -.2]], fov: 38 }, (t, u) => { warm(t); work(t, say, {}); act(leo, 'bakery', 1.0, .75, PI - .5, { mode: 'stand', handR: V(.2, .3, .4), handL: V(-.2, .3, .4) }, t); }],
    [{ cam: [[.35, 2.1, 1.7], [.2, 1.95, 1.35]], look: [[0, 1.5, .2]], fov: 34 }, t => { warm(t, { rattle: true, tray: false }); work(t); }, 'THE <em>SPOONS</em>'],
    [{ cam: [[-.6, 1.8, 3.4]], look: [[-1.6, 1.4, .6]], fov: 36 }, t => { warm(t, { rattle: true, shake: .006 }); act(leo, 'bakery', -1.6, .7, .3, Object.assign({ mode: 'stand', brow: .35, yaw: .5 * Math.sin(t * 2) }, say), t); }],
    [{ cam: [[1.2, 1.7, 2.6]], look: [[1.8, 1.45, -.9]], fov: 34 }, t => { warm(t, { rattle: true, shake: .012 }); work(t, Object.assign({ brow: .1, yaw: -.3 }, say)); }],
    ['wide', (t, u) => { warm(t, { rattle: true, shake: .06, dust: 70 }); work(t, { brow: .5, mouth: 'open', handL: V(-.4, .5, .2), handR: V(.4, .5, .2) }, { brow: .6, mouth: 'open', handL: V(-.45, .55, .1), handR: V(.45, .55, .1), lean: .15 * Math.sin(t * 7) }); }, '<em>EARTHQUAKE</em>'],
    ['wideL', (t, u) => { warm(t, { shake: .05, dust: 70 }); const x = -1.7 - u * .9; act(leo, 'bakery', x, .4, -PI / 2, Object.assign({ mode: 'walk', walk: t * 11, brow: .6 }, say), t); act(marta, 'bakery', .4, .6, -1.2, { mode: 'stand', handL: V(-.4, .4, .4), mouth: 'open', brow: .4 }, t); }],
    ['two', t => { warm(t, { shake: .05, dust: 70, tray: false }); act(marta, 'bakery', .1, .6, -1.1, Object.assign({ mode: 'kneel', brow: -.5, handL: V(-.45, .25, .35) }, say), t); act(leo, 'bakery', -1.5, .4, .9, { mode: 'stand', brow: .6, mouth: 'open' }, t); }, '<em>DROP</em> NOW'],
    ['twoL', (t, u) => { warm(t, { shake: .045, dust: 70, tray: false }); M(t, { mode: 'kneel', handR: V(.55, .25, .15), brow: -.3 }, -.4, .2, .4); act(leo, 'bakery', -1.4 + 1.7 * ease(u * 1.6), .25, 1.0, { mode: u < .6 ? 'walk' : 'kneel', walk: t * 9, brow: .5, mouth: 'open', lean: .3 }, t); }],
    [{ cam: [[1.1, .95, 3.4], [.8, .9, 3.0]], look: [[0, .7, .2]], fov: 40 }, t => { warm(t, { shake: .045, dust: 70, tray: false }); M(t, { mode: 'floor', handL: V(-.5, .55, -.1), brow: .1, lean: .2, pitch: .15 }); Lp(t, { mode: 'floor', handR: V(.52, .45, .1), handL: V(-.2, .45, .25), lean: .2, pitch: .15, brow: .6 }); }, 'DROP. COVER. <em>HOLD ON</em>'],
    ['ceil', (t, u) => { world(t, { light: u < .8 ? 'warm' : 'dark', fallen: false, falling: ease(u * 1.15), shake: .06 * (1 - u * .7), dust: 70, tray: false }); trapped(t); }],
  ], 1.6);
})();
