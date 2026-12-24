// 2D vector rig drawn after the creator's own reference sheet (thick outlines, flat cel shading).
(function () {
  const K = { line: '#17131a', skin: '#fcedd3', skin2: '#eed6b4', hair: '#262122', hair2: '#453b3b', red: '#a9342b', red2: '#7e241f',
    navy: '#3b4357', navy2: '#2b3142', pants: '#38353a', olive: '#8b7848', olive2: '#6b5b35', fur: '#b08a62', fur2: '#8b6845', boot: '#3b2b24', glove: '#2a2629', steel: '#b9bec6', wood: '#8a5a34' };
  const W = 5.5;
  const path = (d, fill, w = W, extra = '') => `<path d="${d}" fill="${fill}" stroke="${K.line}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round" ${extra}/>`;
  const stroke = (d, c, w) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"/>`;
  const limb = (pts, color, w) => { const d = 'M' + pts.map(p => p.join(' ')).join(' L'); return stroke(d, K.line, w + W * 2) + stroke(d, color, w); };
  const at = (p, deg, len) => [p[0] + Math.sin(deg * Math.PI / 180) * len, p[1] + Math.cos(deg * Math.PI / 180) * len]; // 0 = down, + = forward

  function head(face, sway) {
    let s = '';
    // headband tails behind the head
    s += path(`M-62 -18 C-95 -20 -112 ${-2 + sway} -140 ${-8 + sway * 1.6} L-122 ${8 + sway} L-134 ${22 + sway} C-105 ${20 + sway} -85 8 -60 0 Z`, K.red);
    s += path(`M-62 -8 C-84 14 -88 ${34 - sway} -116 ${52 - sway} L-92 ${50 - sway} L-90 ${68 - sway} C-70 ${46 - sway} -66 24 -50 8 Z`, K.red2);
    // back hair
    s += path('M-70 40 L-88 30 L-74 18 L-100 -4 L-78 -10 L-102 -46 L-72 -44 L-82 -82 L-50 -68 L-44 -104 L-16 -80 L4 -110 L18 -82 L52 -98 L48 -74 L82 -70 L66 -52 L90 -30 L68 -30 L78 4 L60 -6 L-40 10 L-52 46 L-58 30 Z', K.hair);
    // face
    s += path('M-58 -20 C-66 30 -44 68 4 70 C48 70 72 36 68 -8 C66 -44 40 -58 6 -58 C-30 -58 -54 -46 -58 -20 Z', K.skin);
    s += `<path d="M-52 24 C-40 56 -12 68 14 68 C-14 56 -34 40 -40 8 Z" fill="${K.skin2}"/>`;
    // eyes, brows, mouth
    const eye = (x, y, ry) => `<ellipse cx="${x}" cy="${y}" rx="6.5" ry="${ry}" fill="${K.line}"/>`;
    const L = -4, R = 40, E = 12;
    if (face.blink) s += stroke(`M${L - 9} ${E} L${L + 9} ${E} M${R - 8} ${E} L${R + 8} ${E}`, K.line, 5);
    else if (face.name === 'happy') s += stroke(`M${L - 11} ${E + 5} Q${L} ${E - 9} ${L + 11} ${E + 5} M${R - 10} ${E + 5} Q${R} ${E - 9} ${R + 10} ${E + 5}`, K.line, 5.5);
    else s += eye(L, E, face.name === 'surprised' ? 13 : 11) + eye(R, E, face.name === 'surprised' ? 13 : 11);
    const brow = { determined: [-10, -2, -2, -10], angry: [-14, 1, 1, -14], surprised: [-20, -24, -24, -20], worried: [-2, -12, -12, -2], happy: [-12, -16, -16, -12] }[face.name];
    s += stroke(`M${L - 16} ${brow[0]} L${L + 12} ${brow[1]} M${R - 12} ${brow[2]} L${R + 14} ${brow[3]}`, K.line, 7);
    if (face.name === 'surprised') s += `<ellipse cx="20" cy="45" rx="10" ry="12" fill="#5c2320" stroke="${K.line}" stroke-width="4"/>`;
    else if (face.name === 'angry') s += path('M2 38 Q22 32 42 36 Q36 60 20 58 Q6 56 2 38 Z', '#5c2320', 4) + `<path d="M8 40 Q22 36 37 39 L35 44 L10 45 Z" fill="#fff"/>`;
    else if (face.name === 'happy') s += path('M2 36 Q22 42 42 34 Q34 62 18 60 Q6 56 2 36 Z', '#5c2320', 4) + `<path d="M11 52 Q21 45 31 52 Q21 60 11 52 Z" fill="#e06a5c"/>`;
    else s += stroke(face.name === 'worried' ? 'M8 46 Q20 38 32 45' : 'M7 44 Q21 39 36 43', K.line, 5);
    // scar and stubble
    s += stroke('M-42 40 L-24 24', K.red2, 5) + stroke('M-39 29 L-33 36 M-31 24 L-27 30', K.red2, 2.5);
    s += stroke('M-8 58 l3 7 M2 60 l2 7 M12 60 l1 7', K.skin2, 2.5);
    // headband
    s += path('M-64 -36 C-20 -58 40 -56 72 -30 L70 -8 C40 -34 -18 -36 -62 -10 Z', K.red);
    s += stroke('M-50 -30 C-30 -38 -10 -42 14 -41', K.red2, 4);
    // fringe
    s += path('M-64 -36 L-72 -66 L-50 -62 L-46 -90 L-20 -70 L-4 -98 L12 -72 L40 -88 L42 -68 L72 -62 L60 -52 L76 -34 C50 -52 30 -54 10 -55 L4 -34 L-8 -52 L-22 -28 L-30 -51 C-44 -48 -54 -44 -64 -36 Z', K.hair);
    s += path('M-60 -22 L-48 -30 L-52 2 L-42 -8 L-50 28 C-62 14 -66 -6 -60 -22 Z', K.hair, 4);
    s += stroke('M-40 -72 L-30 -62 M0 -82 L8 -68 M34 -74 L32 -64', K.hair2, 4);
    if (face.name === 'worried') s += path('M-27 24 q-9 15 0 19 q9 -3 0 -19 Z', '#cfe9f7', 3);
    return s;
  }

  // o: {face, sway, lean, bob, legs:[[thigh,knee],[thigh,knee]], arms:[[upper,elbow],[upper,elbow]], prop, breath}  0 = far side, 1 = near side
  window.hero = function (o) {
    const hip = [0, -150 + (o.bob || 0)], lean = o.lean || 0;
    const leg = (i) => {
      const h = [hip[0] + (i ? 17 : -17), hip[1]], [a, b] = o.legs[i], k = at(h, a, 68), f = at(k, b, 66);
      let s = limb([h, k, f], K.pants, 29);
      s += path(`M${(h[0] + k[0]) / 2 - 13} ${(h[1] + k[1]) / 2 + 6} l19 -3 l2 22 l-19 3 Z`, K.pants, 3.5);
      s += `<g transform="translate(${f[0]} ${f[1]}) rotate(${-b * 0.35})">` + path('M-18 -20 L17 -20 L17 -2 C36 0 42 10 40 21 L-18 21 Z', K.boot) + stroke('M-18 12 L40 12 M-4 -10 L10 -6 M-4 0 L10 3', K.line, 3) + '</g>';
      return s;
    };
    const sh = (i) => at([hip[0] + (i ? 26 : -30), hip[1]], 180 - lean, 84);
    const arm = (i) => {
      const s0 = sh(i), [a, b] = o.arms[i], el = at(s0, a, 52), hd = at(el, b, 48);
      let s = limb([s0, el, hd], i ? K.navy : K.navy2, 27);
      s += limb([at(el, b, 34), hd], K.glove, 25) + `<circle cx="${at(el, b, 52)[0]}" cy="${at(el, b, 52)[1]}" r="17" fill="${K.glove}" stroke="${K.line}" stroke-width="${W}"/>`;
      return { s, hand: at(el, b, 52), dir: b };
    };
    const far = arm(0), near = arm(1);
    let s = `<ellipse cx="6" cy="4" rx="78" ry="10" fill="#000" opacity=".14"/>`;
    s += far.s + leg(0) + leg(1);
    s += `<g transform="rotate(${lean} ${hip[0]} ${hip[1]})"><g transform="translate(${hip[0]} ${hip[1]})">`;
    // backpack and bedroll
    s += path('M-78 -104 C-92 -80 -92 -30 -80 -6 L-36 -6 L-30 -100 C-44 -114 -64 -116 -78 -104 Z', K.olive);
    s += path('M-86 -58 L-60 -60 L-58 -20 L-84 -22 Z', K.olive2, 4) + stroke('M-84 -46 L-60 -48', K.line, 3);
    s += path('M-92 -128 C-60 -140 -40 -134 -32 -120 L-38 -96 C-54 -108 -76 -106 -94 -102 Z', K.olive2) + `<circle cx="-89" cy="-115" r="15" fill="${K.olive}" stroke="${K.line}" stroke-width="4"/>` + stroke('M-89 -115 m-6 0 a6 6 0 1 1 6 6', K.line, 3);
    // jacket
    s += path('M-44 -100 C-20 -112 22 -112 42 -98 C52 -66 48 -28 46 10 C14 18 -18 18 -46 10 C-48 -30 -52 -68 -44 -100 Z', K.navy);
    s += `<path d="M-44 -96 C-50 -60 -46 -20 -44 8 L-22 12 C-30 -30 -28 -70 -22 -100 Z" fill="${K.navy2}"/>`;
    s += stroke('M16 -84 L14 14', K.steel, 4) + path('M-30 -30 l30 2 l-1 27 l-30 -2 Z', K.navy, 3.5) + path('M22 -30 l22 -2 l1 26 l-22 2 Z', K.navy, 3.5) + stroke('M-30 -21 L0 -19 M22 -21 L44 -23', K.line, 3);
    s += path('M-46 -2 C-14 8 18 8 47 -2 L47 11 C16 21 -18 21 -47 11 Z', K.navy2, 4);
    // straps
    s += limb([[-30, -100], [-22, -62], [-38, -34]], K.olive, 11) + path('M-32 -68 h17 v15 h-17 Z', K.steel, 3);
    // fur collar: thick, sticking out past the scarf on the back shoulder
    let fur = 'M-70 -86';
    [[-76, -104], [-66, -118], [-50, -124], [-34, -122], [-18, -116], [6, -110], [30, -112], [46, -100], [40, -88], [18, -92], [-4, -90], [-22, -80], [-34, -68], [-52, -72], [-62, -74], [-70, -86]].forEach(p => fur += ` Q${p[0] - 6} ${p[1] - 7} ${p[0]} ${p[1]}`);
    s += path(fur + ' Z', K.fur, 4.5) + stroke('M-62 -96 l8 -7 M-48 -108 l8 -6 M-52 -86 l7 -6 M-34 -100 l6 -5', K.fur2, 3.5);
    // scarf
    if (!o.noScarf) s += path('M-34 -112 C-6 -96 26 -96 48 -114 L50 -92 L22 -46 L16 -66 C-4 -76 -24 -86 -34 -112 Z', K.red) + stroke('M-22 -96 C0 -82 22 -82 42 -96 M14 -68 L30 -88', K.red2, 4.5);
    s += `<g transform="translate(2 -175) rotate(${-lean * 0.55 + (o.tilt || 0)})">${head(o.face, o.sway || 0)}</g>`;
    s += '</g></g>';
    s += near.s;
    const [hx, hy] = near.hand;
    if (o.prop === 'axe') s += `<g transform="translate(${hx} ${hy}) rotate(${near.dir * -1 + 90})">` + limb([[-42, 0], [52, 0]], K.wood, 9) + path('M40 -6 L62 -8 C76 2 76 24 66 34 L44 26 L48 6 L40 6 Z', K.steel) + '</g>';
    if (o.prop === 'lantern') s += `<circle cx="${hx}" cy="${hy + 38}" r="62" fill="url(#glow)"/>` + stroke(`M${hx - 17} ${hy + 22} Q${hx} ${hy - 8} ${hx + 17} ${hy + 22}`, K.line, 5) + path(`M${hx - 18} ${hy + 22} h36 l-5 8 h-26 Z M${hx - 14} ${hy + 30} h28 l4 30 h-36 Z`, '#ffd35c', 4) + path(`M${hx - 20} ${hy + 60} h40 v9 h-40 Z`, K.glove, 4);
    if (o.prop === 'map') s += path(`M${hx - 22} ${hy - 52} l34 8 l30 -10 l34 8 l-6 70 l-30 -6 l-32 10 l-34 -8 Z`, '#e8cf9c', 4.5) + stroke(`M${hx + 12} ${hy - 44} l-4 68 M${hx + 42} ${hy - 54} l-4 70 M${hx - 12} ${hy - 20} q30 14 76 -4`, '#a88756', 2.5) + `<circle cx="${hx - 12}" cy="${hy - 2}" r="15" fill="${K.glove}" stroke="${K.line}" stroke-width="${W}"/>`;
    return s;
  };
  window.heroHead = head;

  const F = (name, blink) => ({ name, blink });
  window.POSES = {
    stand: (face = 'determined') => ({ face: F(face), legs: [[-9, -4], [10, 5]], arms: [[-14, -4], [12, 6]] }),
    walk: (t, face = 'determined') => { const s = Math.sin(t * 6), c = Math.cos(t * 6); return { face: F(face, t % 3 < 0.12), lean: 5, bob: -Math.abs(c) * 7, sway: Math.sin(t * 9) * 6,
      legs: [[-30 * s, -30 * s - 45 * Math.max(0, -c)], [30 * s, 30 * s - 45 * Math.max(0, c)]], arms: [[28 * s - 6, 28 * s + 18], [-28 * s, -28 * s + 26]] }; },
    run: (t, face = 'determined') => { const s = Math.sin(t * 10), c = Math.cos(t * 10); return { face: F(face), lean: 17, bob: -Math.abs(c) * 16 - 8, sway: Math.sin(t * 17) * 11,
      legs: [[-52 * s + 6, -52 * s - 40 - 45 * Math.max(0, -c)], [52 * s + 6, 52 * s - 40 - 45 * Math.max(0, c)]], arms: [[55 * s - 5, 55 * s + 80], [-55 * s - 5, -55 * s + 80]] }; },
    chop: (t) => { const u = (t % 1.3) / 1.3, k = u < 0.6 ? u / 0.6 : u < 0.75 ? 1 - (u - 0.6) / 0.15 : 0, a = 35 + 110 * k; return { face: F(k > 0.5 ? 'determined' : 'angry'), lean: 16 - 14 * k, bob: 10, sway: 5 * Math.sin(t * 8), prop: 'axe',
      legs: [[-28, -8], [34, 0]], arms: [[a - 18, a + 8], [a - 4, a + 20]] }; },
    lantern: (t) => ({ face: F('determined', t % 3 < 0.12), sway: Math.sin(t * 3) * 5, prop: 'lantern', legs: [[-10, -4], [12, 4]], arms: [[-14, -4], [68 + Math.sin(t * 2) * 3, 108]] }),
    hug: (t, face = 'worried') => ({ face: F(face, t % 2.9 < 0.14), lean: 9, tilt: 5, sway: Math.sin(t * 3) * 4, legs: [[-6, -8], [9, -3]], arms: [[46, 132], [34, 128]] }),
    sit: (t, face = 'worried') => ({ face: F(face, t % 2.7 < 0.14), bob: 114, lean: -4, tilt: 6, sway: Math.sin(t * 3) * 4, legs: [[100, 12], [112, 26]], arms: [[18, 62], [38, 96]] }),
    kneel: (t, face = 'determined') => ({ face: F(face, t % 3.1 < 0.13), bob: 62, lean: 12, sway: Math.sin(t * 2) * 3, legs: [[10, -88], [78, 0]], arms: [[30, 84 + Math.sin(t * 9) * 7], [42, 92 - Math.sin(t * 9) * 7]] }),
    reach: (t, face = 'determined') => { const s = Math.sin(t * 3.4); return { face: F(face, t % 3 < 0.12), lean: 8 + 6 * s, bob: 4 + 4 * s, sway: s * 4, legs: [[-16, -6], [20, 2]], arms: [[62 + 22 * s, 96 + 26 * s], [48 + 26 * s, 80 + 30 * s]] }; },
    map: (t) => ({ face: F('determined', t % 2.6 < 0.14), tilt: 7, sway: Math.sin(t * 3) * 5, prop: 'map', legs: [[-9, -3], [10, 4]], arms: [[28, 92], [22, 104]] }),
  };
  window.svg = (w, h, body) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><defs><radialGradient id="glow"><stop offset="0" stop-color="#ffd35c" stop-opacity=".75"/><stop offset="1" stop-color="#ffd35c" stop-opacity="0"/></radialGradient></defs>${body}</svg>`;
})();
