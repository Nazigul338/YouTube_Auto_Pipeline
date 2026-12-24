// "A Man Trapped in a Snowstorm for 5 Days" - 2D, frame = pure function of time.
(function () {
  const L = '#17131a';
  const rnd = (i, k = 0) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
  const lerp = (a, b, k) => a + (b - a) * k;
  const mixc = (a, b, k) => '#' + [1, 3, 5].map(i => Math.round(lerp(parseInt(a.substr(i, 2), 16), parseInt(b.substr(i, 2), 16), k)).toString(16).padStart(2, '0')).join('');
  let SC = [], DUR = 0;
  window.setup = (script, durations) => {
    let t = 0.4;
    SC = script.map(s => { const d = durations[s.id] + (s.id === 'ask' ? 2.6 : 1.1); const o = { ...s, t0: t, d, speech: durations[s.id] }; t += d; return o; });
    SC[0].t0 = 0; SC[0].d += 0.4; DUR = t;
    return { dur: DUR, starts: SC.map(s => [s.id, +(s.t0 + (s.id === 'hook' ? 0.4 : 0.35)).toFixed(3)]) };
  };

  const pine = (x, y, h, c, snow) => {
    let s = `<path d="M${x - 6} ${y} h12 v${-h * 0.2} h-12 Z" fill="#4a352b"/>`;
    for (let k = 0; k < 3; k++) {
      const w = h * (0.3 - k * 0.065), b = y - h * (0.14 + k * 0.25), top = b - h * 0.4;
      s += `<path d="M${x - w} ${b} L${x} ${top} L${x + w} ${b} Q${x} ${b - h * 0.06} ${x - w} ${b} Z" fill="${c}" stroke="${L}" stroke-width="3" stroke-linejoin="round"/>`;
      s += `<path d="M${x - w * 0.45} ${top + h * 0.18} L${x} ${top} L${x + w * 0.45} ${top + h * 0.18} l${-w * 0.2} -5 l${-w * 0.25} 8 l${-w * 0.25} -8 Z" fill="${snow}"/>`;
    }
    return s;
  };
  const world = (sc, t, p) => { // sky, mountains, two forest layers, ground
    const night = sc.night, dawn = sc.dawn, storm = sc.storm;
    const tint = c => mixc(mixc(mixc(c, '#c3ced9', storm * 0.45), '#10182b', night * 0.72), '#ffd9b0', dawn * 0.22);
    let s = `<rect x="-800" y="-600" width="2900" height="1900" fill="${tint(mixc('#a9cbe8', '#f6c9a2', dawn))}"/>`;
    if (dawn > 0) s += `<circle cx="1010" cy="${250 - dawn * 40}" r="62" fill="#fff0bd" opacity="${dawn}"/>`;
    if (night > 0.5) for (let i = 0; i < 40; i++) s += `<circle cx="${rnd(i, 1) * 1280}" cy="${rnd(i, 2) * 260}" r="${1 + rnd(i, 3) * 1.6}" fill="#fff" opacity="${0.5 * night}"/>`;
    s += `<path d="M-400 470 L-80 230 L150 390 L420 180 L700 400 L930 250 L1180 390 L1400 220 L1800 470 Z" fill="${tint('#8fa8c4')}"/>`;
    s += `<path d="M420 180 l-62 52 l30 -8 l26 20 l24 -18 l40 14 Z M-80 230 l-50 40 l30 -4 l22 14 l28 -16 l26 8 Z M930 250 l-46 36 l28 -6 l20 16 l20 -16 l34 8 Z M1400 220 l-50 46 l30 -8 l22 14 l24 -20 l30 12 Z" fill="${tint('#eef4fb')}"/>`;
    for (const [n, par, y, h, c] of [[22, 0.25, 500, 190, '#5f7f86'], [13, 0.55, 560, 290, '#35584f']]) {
      const span = n * 130;
      for (let i = 0; i < n; i++) {
        const x = ((i * 130 + rnd(i, n) * 80 - p.scroll * par) % span + span) % span - 300;
        s += pine(x, y + rnd(i, n + 1) * 24, h * (0.72 + rnd(i, n + 2) * 0.55), tint(c), tint('#f2f7fd'));
      }
    }
    s += `<path d="M-800 566 Q-200 540 320 572 T1280 560 T2100 570 V1300 H-800 Z" fill="${tint('#f6f9fd')}" stroke="${L}" stroke-width="4"/>`;
    for (let i = 0; i < 26; i++) { const x = ((i * 97 + rnd(i, 9) * 60 - p.scroll) % 2500 + 2500) % 2500 - 600, y = 620 + rnd(i, 10) * 150; s += `<path d="M${x} ${y} q34 -14 76 0" fill="none" stroke="${tint('#c9d8ea')}" stroke-width="5" stroke-linecap="round"/>`; }
    return { s, tint };
  };
  const snowfall = (t, storm, scroll) => {
    let s = '';
    const n = Math.floor(50 + storm * 420);
    for (let i = 0; i < n; i++) {
      const v = 60 + rnd(i, 4) * 120, wind = 30 + storm * (380 + rnd(i, 5) * 260);
      const x = (((rnd(i, 6) * 1500 - t * wind - scroll) % 1500) + 1500) % 1500 - 100, y = (rnd(i, 7) * 780 + t * v + Math.sin(t * 2 + i) * 8) % 780 - 30;
      const r = 1.5 + rnd(i, 8) * 3.2;
      s += storm > 0.55 && i % 3 === 0 ? `<path d="M${x} ${y} l${r * 9} ${-r * 2}" stroke="#fff" stroke-width="${r * 0.8}" stroke-linecap="round" opacity=".75"/>` : `<circle cx="${x}" cy="${y}" r="${r}" fill="#fff" opacity=".9"/>`;
    }
    return s;
  };
  const stick = (a, b, w, c = '#7a5236') => `<path d="M${a} L${b}" stroke="${L}" stroke-width="${w + 8}" stroke-linecap="round"/><path d="M${a} L${b}" stroke="${c}" stroke-width="${w}" stroke-linecap="round"/>`;
  const shelter = (k, tint) => { // fallen pine as the ridge, boughs leaning on it, snow on top; k 0..1
    let s = stick('690 604', '705 420', 24, tint('#5a3d2c')) + stick('655 432', '1085 452', 30, tint('#6b4730'));
    for (let i = 0; i < 10; i++) {
      if (k * 13 < i) break;
      const x = 730 + i * 37;
      s += stick(`${x + 34} 604`, `${x - 6} 436`, 11, tint(i % 2 ? '#35584f' : '#7a5236'));
      for (let j = 1; j < 4; j++) s += `<path d="M${x - 6 + j * 10 - 17} ${436 + j * 42 + 16} l17 -20 l17 20" fill="none" stroke="${tint('#35584f')}" stroke-width="7" stroke-linecap="round"/>`;
    }
    const sn = ease((k - 0.7) / 0.3);
    if (sn > 0) s += `<path d="M668 440 Q720 ${440 - 62 * sn} 800 ${436 - 26 * sn} Q880 ${440 - 70 * sn} 960 ${438 - 30 * sn} Q1060 ${440 - 56 * sn} 1110 458 Q1040 478 960 462 Q880 484 800 462 Q730 476 668 440 Z" fill="${tint('#fbfdff')}" stroke="${L}" stroke-width="5" opacity="${sn}"/>`;
    return s;
  };
  const boughs = (k, tint) => { let s = ''; for (let i = 0; i < 16 * k; i++) { const x = 745 + i * 19, y = 596 + (i % 3) * 5; s += `<path d="M${x} ${y} l62 -10 M${x + 14} ${y - 2} l10 -17 M${x + 30} ${y - 5} l12 -16 M${x + 24} ${y - 4} l13 10" fill="none" stroke="${tint(i % 2 ? '#35584f' : '#48705f')}" stroke-width="7" stroke-linecap="round"/>`; } return s; };
  const fire = (x, y, k, t) => {
    if (k <= 0) return stick(`${x - 36} ${y}`, `${x + 30} ${y - 12}`, 11) + stick(`${x - 30} ${y - 12}`, `${x + 36} ${y}`, 11);
    let s = `<circle cx="${x}" cy="${y - 30}" r="${150 * k + 8 * Math.sin(t * 13)}" fill="url(#glow)"/>`;
    s += stick(`${x - 36} ${y}`, `${x + 30} ${y - 12}`, 11) + stick(`${x - 30} ${y - 12}`, `${x + 36} ${y}`, 11);
    [['#e8531f', 1], ['#ffa31f', 0.7], ['#ffe47a', 0.42]].forEach(([c, m], i) => {
      const h = 84 * k * m * (1 + 0.14 * Math.sin(t * 11 + i * 2) + 0.08 * Math.sin(t * 23 + i)), w = 34 * m * Math.sqrt(k), lean = Math.sin(t * 7 + i) * 7;
      s += `<path d="M${x} ${y - 6} C${x - w * 1.5} ${y - 10} ${x - w} ${y - h * 0.5} ${x + lean} ${y - 6 - h} C${x + w * 0.5} ${y - h * 0.6} ${x + w * 1.6} ${y - 14} ${x} ${y - 6} Z" fill="${c}" stroke="${L}" stroke-width="${i ? 0 : 4}"/>`;
    });
    return s;
  };
  const flagpole = (x, k, t) => { // his red scarf as a signal
    let s = stick(`${x} 620`, `${x + 8} 300`, 13);
    if (k > 0) { const w = 150 * k, a = Math.sin(t * 7) * 14, b = Math.sin(t * 7 + 2) * 16;
      s += `<path d="M${x + 8} 306 Q${x + w * 0.5} ${296 + a} ${x + w} ${318 + b} L${x + w - 22} ${336 + b} L${x + w - 4} ${356 + b} Q${x + w * 0.5} ${348 + a} ${x + 6} 366 Z" fill="#a9342b" stroke="${L}" stroke-width="5" stroke-linejoin="round"/>`; }
    return s;
  };
  const who = (x, y, k, pose, extra = {}) => `<g transform="translate(${x} ${y}) scale(${extra.flip ? -k : k} ${k}) rotate(${extra.rot || 0})">${hero({ ...pose, noScarf: extra.noScarf })}</g>`;
  const wrap = (text, n = 46) => { const out = ['']; for (const w of text.split(' ')) { if ((out[out.length - 1] + ' ' + w).trim().length > n) out.push(w); else out[out.length - 1] = (out[out.length - 1] + ' ' + w).trim(); } return out; };

  // every scene: returns {storm,night,dawn,scroll,cam:[x,y,zoom], back(tint), front(tint)}
  const scenes = {
    hook: (u, t, d) => ({ storm: 0.9, scroll: 0, cam: [640, lerp(285, 400, ease(u * 1.2 - 0.2)), lerp(1.8, 1.05, ease(u * 1.2 - 0.2))], front: () => who(640, 610, 1.3, POSES.stand('determined')) }),
    walk: (u, t) => ({ storm: 0.08, scroll: t * 120, cam: [640, 405, 1.03 + 0.05 * u], front: () => who(560, 610, 1.15, POSES.walk(t, 'happy')) }),
    white: (u, t) => { const k = ease((u - 0.45) / 0.2); return { storm: 0.15 + 0.85 * ease(u / 0.75), scroll: Math.min(u, 0.5) * 520, cam: [640, lerp(405, 330, k), 1.05 + 0.35 * k],
      front: () => who(620, 610, 1.15, u < 0.5 ? POSES.walk(t) : POSES.stand('surprised')) + (u > 0.5 && u < 0.85 ? `<text x="720" y="250" font-size="66" font-weight="900" fill="#a9342b" stroke="#fff" stroke-width="3">!!!</text>` : '') }; },
    run: (u, t) => ({ storm: 1, scroll: t * 430, cam: [640, 410, 1.06], front: () => who(600, 610, 1.15, POSES.run(t, 'worried')) }),
    fall: (u, t, d) => { const sec = u * d, f = ease((sec - 0.9) / 0.55);
      return { storm: 0.9, scroll: Math.min(sec, 0.9) * 420, cam: [710, 465, 1.12 + 0.14 * ease((sec - 1.4) / 1)],
        front: (tint) => { const p = sec < 0.9 ? POSES.run(t, 'worried') : { ...POSES.run(0.16, 'surprised') };
          let s = who(600 + 130 * f, 610 + 14 * f, 1.15, p, { rot: 80 * f });
          if (sec > 1.35) { const q = clamp((sec - 1.35) / 0.8); for (let i = 0; i < 16; i++) s += `<circle cx="${800 + (rnd(i, 20) - 0.5) * 300 * q}" cy="${600 - rnd(i, 21) * 130 * q * (1.6 - q)}" r="${16 * (1 - q) * (0.4 + rnd(i, 22))}" fill="#fff" stroke="${L}" stroke-width="2"/>`; }
          return s + `<path d="M560 622 Q760 590 1020 624 V660 H560 Z" fill="${tint('#f6f9fd')}" opacity="${f}"/>`; } }; },
    down: (u, t) => ({ storm: 0.75, scroll: 0, cam: [640, 455 - 30 * ease(u), 1.3 + 0.35 * ease(u)], front: (tint) => who(620, 604, 1.15, POSES.sit(t)) + `<path d="M470 618 Q640 592 850 620 V660 H470 Z" fill="${tint('#f6f9fd')}"/>` }),
    stop: (u, t, d) => ({ storm: 0.75 - 0.3 * u, scroll: 0, cam: [650, 285, 1.4 + 0.45 * ease(u * 1.2)], front: () => who(640, 610, 1.15, u < 0.25 ? POSES.hug(t) : POSES.stand('determined')) }),
    build: (u, t) => ({ storm: 0.45, scroll: 0, cam: [760, 440, 1.08 + 0.06 * u], back: tint => shelter(ease(u / 0.92), tint), front: () => who(560, 612, 1.1, POSES.reach(t)) }),
    bed: (u, t) => ({ storm: 0.5, scroll: 0, cam: [850, 500, 1.4 + 0.12 * u], back: tint => shelter(1, tint) + boughs(ease(u / 0.7), tint),
      front: () => u < 0.66 ? who(720, 606, 0.95, POSES.kneel(t)) : who(860, 586, 0.95, POSES.sit(t, 'determined')) }),
    fire: (u, t) => { const k = ease((u - 0.55) / 0.35); return { storm: 0.3, night: 0.35 + 0.3 * u, scroll: 0, cam: [740, 500, 1.35 + 0.1 * u], back: tint => shelter(1, tint) + boughs(1, tint),
      front: () => who(620, 610, 1.0, POSES.kneel(t, k > 0.5 ? 'happy' : 'determined')) + fire(790, 614, k, t) }; },
    night: (u, t) => ({ storm: 0.85, night: 0.88, scroll: 0, cam: [830, 495, 1.35 + 0.3 * ease(u)], back: tint => shelter(1, tint) + boughs(1, tint),
      front: () => who(870 + Math.sin(t * 45) * 1.4, 586, 0.95, POSES.sit(t, u > 0.75 ? 'determined' : 'worried'), { flip: true }) + fire(730, 614, 0.6 - 0.2 * u, t) }),
    flag: (u, t) => { const tied = ease((u - 0.4) / 0.2); return { storm: 0.3, scroll: 500, cam: [650, 420, 1.1], back: () => flagpole(720, tied, t),
      front: () => who(u < 0.62 ? 630 : 630 - 170 * ease((u - 0.62) / 0.3), 612, 1.1, u < 0.62 ? POSES.reach(t) : u < 0.92 ? POSES.walk(t) : POSES.stand(), { noScarf: u > 0.4, flip: u >= 0.62 && u < 0.92 }) }; },
    calm: (u, t) => ({ storm: 0.05 * (1 - u), dawn: ease(u * 1.4), scroll: 500, cam: [650, lerp(350, 405, ease(u)), 1.3 - 0.24 * ease(u)], back: () => flagpole(720, 1, t * 0.35),
      front: () => who(560, 612, 1.1, POSES.stand(u > 0.45 ? 'happy' : 'worried'), { noScarf: true }) }),
    seen: (u, t) => { const z = ease((u - 0.3) / 0.6); return { storm: 0, dawn: 1, scroll: 500, cam: [640 + 40 * z, 405, 1.12 - 0.1 * ease(u * 2)],
      back: () => flagpole(720, 1, t * 0.6), front: (tint) => {
        let s = who(560, 612, 1.1, POSES.lantern(t), { noScarf: true });
        for (let i = 0; i < 3; i++) { const x = 1260 - 190 * z + i * 66, y = 548 + i * 9 + Math.abs(Math.sin(t * 5 + i)) * -6;
          s += `<circle cx="${x}" cy="${y - 34}" r="${28 + 5 * Math.sin(t * 6 + i)}" fill="url(#glow)"/><path d="M${x} ${y - 30} v30 l-8 22 M${x} ${y} l9 22" stroke="${L}" stroke-width="8" fill="none" stroke-linecap="round"/><circle cx="${x}" cy="${y - 40}" r="11" fill="#ffd35c" stroke="${L}" stroke-width="4"/><path d="M${x - 10} ${y - 30} h20 v26 h-20 Z" fill="#c2412d" stroke="${L}" stroke-width="4"/>`; }
        return s; } }; },
    end: (u, t) => ({ storm: 0, dawn: 1, scroll: 500, cam: [580, 290, 1.65 + 0.2 * ease(u)], front: () => who(560, 612, 1.1, POSES.stand(u > 0.45 ? 'happy' : 'determined'), { noScarf: true }) }),
    ask: (u, t) => ({ storm: 0.1, dawn: 0.6, scroll: 500 + t * 120, cam: [640, 395, 1.0], front: () => who(520, 612, 1.1, POSES.walk(t), { noScarf: true }) }),
  };

  window.frame = t => {
    let i = SC.findIndex(s => t < s.t0 + s.d); if (i < 0) i = SC.length - 1;
    const S = SC[i], sec = t - S.t0, u = clamp(sec / S.d);
    const sc = { night: 0, dawn: 0, back: null, ...scenes[S.id](u, t, S.d) };
    const w = world(sc, t, sc);
    const [cx, cy, z] = sc.cam;
    let s = `<g transform="translate(640 360) scale(${z}) translate(${-cx} ${-cy})">${w.s}${sc.back ? sc.back(w.tint) : ''}${sc.front(w.tint)}</g>`;
    if (sc.night > 0) s += `<rect width="1280" height="720" fill="#0b1230" opacity="${sc.night * 0.22}"/>`;
    s += snowfall(t, sc.storm, sc.scroll);
    if (sc.storm > 0.6) s += `<rect width="1280" height="720" fill="#e8eef5" opacity="${(sc.storm - 0.6) * 0.45 * (1 - sc.night)}"/>`;
    const txt = (x, y, size, str, a = 'middle', extra = '') => `<text x="${x}" y="${y}" font-size="${size}" font-weight="800" text-anchor="${a}" fill="#fff" stroke="${L}" stroke-width="${size * 0.2}" stroke-linejoin="round" paint-order="stroke" ${extra}>${str}</text>`;
    if (S.day) s += txt(48, 84, 54, S.day, 'start');
    s += txt(1252, 36, 17, 'Fictional story', 'end');
    if (sec > 0.3 && sec < 0.45 + S.speech + 0.4) { const lines = wrap(S.text); lines.forEach((l, k) => s += txt(640, 672 - (lines.length - 1 - k) * 46, 36, l.replace(/'/g, '’'))); }
    if (S.id === 'ask' && sec > 1.2) s += txt(900, 210, 46, 'DAY ZERO STORIES', 'middle', `opacity="${ease((sec - 1.2) / 0.6)}"`);
    const fade = Math.max(1 - sec / 0.22, (sec - (S.d - 0.22)) / 0.22, 0) * (i === 0 && sec < 0.3 ? 0 : 1);
    if (fade > 0) s += `<rect width="1280" height="720" fill="#0d0b10" opacity="${clamp(fade)}"/>`;
    document.getElementById('s').innerHTML = svg(1280, 720, `<g font-family="'DejaVu Sans', Arial, sans-serif">${s}</g>`);
  };
})();
