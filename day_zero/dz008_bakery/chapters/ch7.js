const SCENE = (() => {
  const open = (t, o = {}) => world(t, Object.assign({ light: 'open', beam: 1, rolls: 1, dust: 35 }, o));
  const up = (t, mp = {}, lp = {}) => { M(t, Object.assign({ pitch: -.35, brow: .1, mouth: 'open', yaw: -.35 }, mp)); Lp(t, Object.assign({ pitch: -.35, brow: -.1, mouth: 'smile', yaw: -.6 }, lp)); };
  const rescuer = (t, p = {}) => act(dana, 'bakery', -1.55, .75, .9, Object.assign({ mode: 'kneel', brow: .1, handR: V(.2, .3, .45) }, p), t);
  const street = (t, o = {}) => { world(t, { light: 'open' }); act(mom, 'street', 1.5, .8, -.5, Object.assign({ handR: V(.1, .45, .38), brow: .5, mouth: 'open' }, o.mom), t);
    momPhone.position.copy(S.worldToLocal(wpos(mom.P.handR))).add(V(0, .08, .05));
    act(leo, 'street', .3, .9, .5, Object.assign({ mouth: 'smile', brow: 0 }, o.leo), t); act(marta, 'street', -1.2, .9, .2, Object.assign({ mode: 'chair', mouth: 'smile' }, o.marta), t); act(dana, 'street', -2.5, .7, .5, Object.assign({ mouth: 'smile' }, o.dana), t); };
  const sc = (cam, look, fov = 40) => ({ set: 'street', cam, look, fov });
  const hat = part(new T.SphereGeometry(.2, 18, 12, 0, PI * 2, 0, PI / 2), '#f4d21f', 's'); dana.head.add(hat); hat.position.y = .14; hat.scale.set(1.5, 1.15, 1.5);
  return CHAPTER(7, 'Daylight', [
    ['ceil', (t, u) => { open(t, { fallen: true }); up(t); }, '5 MORE <em>HOURS</em>'],
    ['pipe', (t, u) => { open(t); up(t); rescuer(t, { handL: V(-.2, .5 + .2 * Math.sin(t * 3), .45), handR: V(.2, .5 - .2 * Math.sin(t * 3), .45) }); }],
    [{ cam: [[-.4, 1.35, 3.2]], look: [[-1.35, 1.0, .6]], fov: 34 }, t => { open(t); up(t); rescuer(t, Object.assign({ mouth: 'smile' }, say)); }],
    ['cuM', t => { open(t); up(t, Object.assign({ mouth: 'smile', pitch: -.1, yaw: -.5 }, say)); rescuer(t); }],
    [sc([[2.8, 1.8, 4.6], [2.2, 1.7, 4.2]], [[.6, 1.1, .6]]), t => { street(t, { leo: { handR: V(.4, .25, .3) } }); }, 'MESSAGE <em>ARRIVED</em>'],
    [sc([[0, 2.0, 7.0], [0, 1.9, 6.2]], [[0, 1.0, 0]], 42), t => street(t), 'A TABLE. A SHIRT. A <em>PIPE</em>'],
    [sc([[-3.4, 1.8, 4.4]], [[0, 1.1, .5]]), t => street(t, { mom: { handR: V(.3, .1, .2), mouth: 'smile', brow: 0 } }), 'DROP. COVER. <em>HOLD ON</em>'],
    [sc([[-.2, 1.5, 4.0], [-.4, 1.45, 3.6]], [[-.5, 1.0, .9]], 38), t => street(t, { marta: { yaw: .4 }, leo: { yaw: -.5 } }), 'NO FLAME. <em>TAP</em> AND WAIT'],
    [sc([[0, 2.2, 6.6], [0, 5.5, 13]], [[0, 1.0, 0], [0, 1.8, -3]], 44), t => street(t, { leo: { handR: V(.35, .6 + .06 * Math.sin(t * 6), .2) }, mom: { handR: V(.3, .1, .2), mouth: 'smile', brow: 0 } }), 'THE NEXT <em>SMALL</em> THING'],
  ], 3);
})();
