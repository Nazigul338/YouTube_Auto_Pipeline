'use strict';
// What If 2D кыймылдаткычы: жука контурлуу каармандар, фондор, камера, эффекттер. Баары canvas'та.
const W = 1920, H = 1080, INK = '#2a1c28';
const lerp = (a, b, k) => a + (b - a) * k;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ease = k => { k = clamp(k); return k * k * (3 - 2 * k); };
const back = k => { k = clamp(k); const c = 1.9; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };
const rnd = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

function path(g, fill, fn, lw = 3.5, stroke = INK) {
  g.beginPath(); fn(g);
  if (fill) { g.fillStyle = fill; g.fill(); }
  if (lw) { g.lineWidth = lw; g.strokeStyle = stroke; g.lineJoin = g.lineCap = 'round'; g.stroke(); }
}
const ell = (g, x, y, rx, ry, fill, lw, stroke, rot = 0) => path(g, fill, c => c.ellipse(x, y, Math.abs(rx), Math.abs(ry), rot, 0, 7), lw, stroke);
const rect = (g, x, y, w, h, r, fill, lw, stroke) => path(g, fill, c => c.roundRect(x, y, w, h, r), lw, stroke);
const poly = (g, pts, fill, lw, stroke) => path(g, fill, c => { pts.forEach((p, i) => i ? c.lineTo(...p) : c.moveTo(...p)); c.closePath(); }, lw, stroke);
const line = (g, pts, lw, stroke) => path(g, null, c => pts.forEach((p, i) => i ? c.lineTo(...p) : c.moveTo(...p)), lw, stroke);
// калың «колбаса» — контуру бар буттар/колдор
function limb(g, pts, w, color) { line(g, pts, w + 7, INK); line(g, pts, w, color); }

// ------------------------------------------------------------------ каармандар
const CAST = {
  juno:   { skin: '#c98a62', hair: '#4a2250', style: 'braids', hat: 'straw', top: '#e2a81f', bib: '#eeb52c', legs: '#1f8a86', shoes: '#6b4226', h: .86 },
  dad:    { skin: '#c08259', hair: '#33202c', style: 'short', beard: true, top: '#3f6fb5', legs: '#4a4458', shoes: '#3a2a22', h: 1.2, wide: 1.2 },
  nim:    { skin: '#f0c4a0', hair: '#c9522b', style: 'bob', glasses: true, top: '#3f9e62', legs: '#3b4a7a', shoes: '#e8e2d5', h: .88 },
  ticket: { skin: '#e8b793', hair: '#e8e6ea', style: 'sides', stache: true, hat: 'cap', top: '#7a4a58', legs: '#3d3a46', shoes: '#2c2420', h: 1.05 },
  lind:   { skin: '#d9a078', hair: '#5a4a44', style: 'sides', glasses: true, tie: true, top: '#8c9a6a', legs: '#514a3e', shoes: '#2c2420', h: 1.14 },
  petrova:{ skin: '#f2c9ae', hair: '#bdb8c4', style: 'bun', shawl: '#b4485e', top: '#6a5a8c', legs: '#4c4466', shoes: '#2c2420', h: .96, wide: 1.1 },
  baker:  { skin: '#a86a48', hair: '#201418', style: 'short', stache: true, hat: 'chef', top: '#f4efe6', legs: '#6b6478', shoes: '#2c2420', h: 1.1, wide: 1.3 },
  lina:   { skin: '#e0a47e', hair: '#2b2a48', style: 'bun', glasses: true, top: '#2f8a9a', legs: '#384060', shoes: '#4a2a22', h: 1.08 },
  man1:   { skin: '#eabf9c', hair: '#8a5a2a', style: 'short', top: '#9a5a3a', legs: '#404a5a', shoes: '#2c2420', h: 1.14, wide: 1.1 },
  woman1: { skin: '#8f5a40', hair: '#1c1218', style: 'bob', top: '#d0603c', legs: '#4a3a5a', shoes: '#2c2420', h: 1.06 },
};

// Эки муундуу кол: ийинден алаканга чейин (чыканак эсептелет)
function ik(sx, sy, hx, hy, a, b, bend) {
  let dx = hx - sx, dy = hy - sy, d = Math.hypot(dx, dy) || 1;
  const m = a + b - 1;
  if (d > m) { hx = sx + dx / d * m; hy = sy + dy / d * m; dx = hx - sx; dy = hy - sy; d = m; }
  const l = (a * a - b * b + d * d) / (2 * d), q = Math.sqrt(Math.max(a * a - l * l, 0));
  return [[sx, sy], [sx + dx / d * l - dy / d * q * bend, sy + dy / d * l + dx / d * q * bend], [hx, hy]];
}

const POSES = { // [сол алакан, оң алакан] — ийинге салыштырмалуу
  idle: [[-28, 118], [28, 118]], hips: [[-2, 90], [2, 90]], wave: [[-28, 118], [86, -66]],
  give: [[-28, 118], [112, 30]], hold: [[34, 52], [-34, 52]], lift: [[-22, -132], [22, -132]],
  push: [[96, -4], [128, 18]], up: [[-74, -108], [74, -108]], cheek: [[-28, 118], [-14, -46]],
  write: [[30, 76], [-4, 66]], reach: [[-28, 118], [124, -14]], chest: [[-28, 118], [-30, 30]],
  cover: [[62, -44], [-62, -44]], point: [[-28, 118], [126, 26]], heave: [[52, 62], [-20, 66]],
  bowl: [[46, 46], [-46, 46]], jar: [[52, 28], [-52, 28]], offer: [[92, 36], [70, 44]], shrug: [[-92, 34], [92, 34]],
};

/** p: {x, y (таман), s, pose, face, look, mouth 0..1, lean, flip, t, sit, hatOff} */
function person(g, id, p) {
  const c = CAST[id], t = p.t || 0, s = (p.s || 1.6) * c.h, wide = c.wide || 1;
  const seed = id.length * 7.3 + id.charCodeAt(0);
  const breathe = Math.sin(t * 2.3 + seed) * 2.2;
  const kid = c.h < 1;
  g.save(); g.translate(p.x, p.y); g.scale(s * (p.flip ? -1 : 1), s);
  if (p.shadow !== false) ell(g, 0, 2, 74 * wide, 14, 'rgba(30,10,40,.22)', 0);
  const hipY = p.sit ? -70 : -128, lean = (p.lean || 0) * .01745;
  // буттар
  if (p.sit) {
    for (const d of [-1, 1]) { limb(g, [[d * 24, hipY], [d * 58, hipY + 6], [d * 56, -8]], 30 * wide, c.legs); ell(g, d * 62, -6, 27, 13, c.shoes); }
  } else {
    const step = p.walk ? Math.sin(t * 8) * 22 : 0;
    for (const d of [-1, 1]) { limb(g, [[d * 24 * wide, hipY], [d * 27 * wide + d * step, -66], [d * 28 * wide + d * step * 1.4, -12]], 31 * wide, c.legs); ell(g, d * 34 * wide + d * step * 1.4, -8, 28, 14, c.shoes); }
  }
  g.translate(0, hipY); g.rotate(lean); g.translate(0, -hipY);
  const shY = hipY - 112 + breathe;
  // артындагы чач (өрүм)
  const headY = shY - 92 + breathe * .4;
  if (c.style === 'bob') rect(g, -86, headY - 76, 172, 156, 66, c.hair);
  // дене
  poly(g, [[-46 * wide, shY], [46 * wide, shY], [54 * wide, hipY + 12], [-54 * wide, hipY + 12]], c.top, 4);
  if (c.bib) {
    poly(g, [[-30, shY + 44], [30, shY + 44], [50, hipY + 10], [-50, hipY + 10]], c.bib, 3);
    line(g, [[-30, shY + 46], [-38, shY + 2]], 11, c.bib); line(g, [[30, shY + 46], [38, shY + 2]], 11, c.bib);
    ell(g, -22, shY + 54, 5, 5, '#7a4a14', 2); ell(g, 22, shY + 54, 5, 5, '#7a4a14', 2);
    rect(g, -18, shY + 74, 36, 24, 6, null, 2.5);
  }
  if (c.tie) poly(g, [[0, shY + 6], [12, shY + 24], [5, shY + 82], [0, shY + 92], [-5, shY + 82], [-12, shY + 24]], '#a43c48', 2.5);
  if (c.shawl) poly(g, [[-58, shY - 2], [58, shY - 2], [0, shY + 72]], c.shawl, 4);
  if (c.hat === 'chef') rect(g, -36, shY + 30, 72, 96, 8, '#fffdf8', 3);
  // баш
  g.save(); g.translate(0, headY + 70); g.rotate((p.tilt || 0) * .01745 + Math.sin(t * 1.1 + seed) * .018); g.translate(0, -(headY + 70));
  const hr = kid ? 78 : 68;
  if (c.style === 'braids') for (const d of [-1, 1]) {
    const sw = Math.sin(t * 2.6 + d) * 3 + (p.sway || 0) * d;
    for (let i = 0; i < 6; i++) ell(g, d * (68 + i * 3.5) + sw * i * .35, headY + 6 + i * 24, 17 - i * .8, 16, c.hair, 3);
    rect(g, d * 88 - 11 + sw * 2, headY + 146, 22, 13, 5, '#d8383f', 2.5);
  }
  if (c.style === 'bun') ell(g, 0, headY - hr - 8, 36, 30, c.hair);
  for (const d of [-1, 1]) ell(g, d * hr * .98, headY + 8, 13, 17, c.skin);
  ell(g, 0, headY, hr, hr * 1.02, c.skin, 4);
  face(g, c, headY, p, t, seed, kid);
  // алдыңкы чач
  if (c.style === 'braids' || c.style === 'bob' || c.style === 'bun' || c.style === 'short')
    path(g, c.hair, q => { q.moveTo(-hr - 2, headY - 2); q.bezierCurveTo(-hr - 6, headY - hr - 26, hr + 6, headY - hr - 26, hr + 2, headY - 2);
      q.bezierCurveTo(hr - 20, headY - 34, 24, headY - 48, 8, headY - 56); q.bezierCurveTo(-12, headY - 36, -48, headY - 34, -hr - 2, headY - 2); }, 3.5);
  if (c.style === 'sides') for (const d of [-1, 1]) ell(g, d * (hr - 8), headY - 26, 18, 30, c.hair, 3, INK, d * .35);
  if (c.hat === 'straw' && !p.hatOff) {
    ell(g, 0, headY - 56, 124, 27, '#f1cf73', 4);
    path(g, '#f6d985', q => { q.moveTo(-70, headY - 62); q.bezierCurveTo(-68, headY - 140, 68, headY - 140, 70, headY - 62); q.closePath(); }, 4);
    path(g, '#d8383f', q => { q.moveTo(-70, headY - 62); q.quadraticCurveTo(0, headY - 48, 70, headY - 62); q.lineTo(66, headY - 80); q.quadraticCurveTo(0, headY - 68, -66, headY - 80); q.closePath(); }, 3);
    ell(g, 56, headY - 86, 24, 11, '#4ca850', 3, INK, -.7); line(g, [[44, headY - 76], [68, headY - 96]], 2, INK);
  }
  if (c.hat === 'cap') { path(g, '#3b4a6a', q => q.arc(0, headY - 42, 58, Math.PI, 0), 4); rect(g, -62, headY - 48, 124, 14, 7, '#2a3450'); }
  if (c.hat === 'chef') { for (const [x, y, r] of [[-36, -96, 30], [36, -96, 30], [0, -114, 38]]) ell(g, x, headY + y, r, r, '#fffdf8'); rect(g, -46, headY - 88, 92, 34, 6, '#fffdf8'); }
  g.restore();
  // колдор
  if (p.arms !== false) {
    const pose = POSES[p.pose || 'idle'], pose2 = p.pose2 ? POSES[p.pose2] : null, k = ease(p.k || 0);
    [-1, 1].forEach((d, i) => {
      let hx = pose[i][0], hy = pose[i][1];
      if (pose2) { hx = lerp(hx, pose2[i][0], k); hy = lerp(hy, pose2[i][1], k); }
      const sx = d * 44 * wide, sy = shY + 18;
      const jitter = p.shake ? Math.sin(t * 43 + i) * 3 : Math.sin(t * 2.1 + i * 2 + seed) * 2.5;
      const pts = ik(sx, sy, sx + hx + (p.shake ? jitter : 0), sy + hy + jitter, 66, 62, d === -1 ? 1 : -1);
      limb(g, pts, 23 * wide, c.top);
      const [x, y] = pts[2];
      ell(g, x, y, 16, 16, c.skin, 3.5); ell(g, x - d * 12, y - 6, 7, 6, c.skin, 2.5);
    });
  }
  g.restore();
}

function face(g, c, hy, p, t, seed, kid) {
  const f = p.face || 'neutral';
  const lx = clamp((p.look || [0, 0])[0], -1, 1), ly = clamp((p.look || [0, 0])[1], -1, 1);
  const blink = ((t + seed) % 3.7) < .12;
  const big = f === 'shock' ? 1.2 : f === 'worried' || f === 'sad' ? 1.05 : 1;
  const ex = 29, ey = hy + 2, rx = (kid ? 19 : 14) * big, ry = (kid ? 24 : 18) * big;
  const closed = blink || f === 'closed' || f === 'joy';
  for (const d of [-1, 1]) {
    const x = d * ex + lx * 5;
    if (closed) line(g, f === 'joy' ? [[x - rx, ey + 4], [x, ey - 9], [x + rx, ey + 4]] : [[x - rx, ey], [x, ey + 7], [x + rx, ey]], 5, INK);
    else {
      ell(g, x, ey + ly * 3, rx, ry, '#fff', 3.5);
      const pr = f === 'shock' ? rx * .34 : f === 'blank' ? rx * .4 : rx * .62;
      ell(g, x + lx * rx * .34, ey + ly * ry * .34, pr, pr * 1.12, INK, 0);
      if (f !== 'blank') ell(g, x + lx * rx * .34 - pr * .3, ey + ly * ry * .34 - pr * .42, pr * .32, pr * .32, '#fff', 0);
      const lid = f === 'determined' ? .34 : f === 'sad' || f === 'soft' ? .26 : f === 'blank' ? .18 : 0;
      if (lid) { g.save(); g.beginPath(); g.ellipse(x, ey + ly * 3, rx + 2, ry + 2, 0, 0, 7); g.clip();
        const tilt = (f === 'determined' ? 1 : -1) * d * 7;
        poly(g, [[x - rx - 6, ey - ry - 8], [x + rx + 6, ey - ry - 8], [x + rx + 6, ey - ry + lid * ry * 2 - tilt], [x - rx - 6, ey - ry + lid * ry * 2 + tilt]], c.skin, 4); g.restore(); }
    }
    const br = { sad: -11, worried: -12, cry: -13, soft: -5, determined: 11, angry: 11 }[f] || 0;
    const up = f === 'shock' ? 13 : f === 'joy' || f === 'smile' ? 5 : f === 'curious' && d > 0 ? 11 : 0;
    line(g, [[d * (ex + 17), ey - ry - 9 - up - br * .45], [d * (ex - 13), ey - ry - 9 - up + br * .55]], 6, c.hair === '#e8e6ea' ? '#9a96a2' : c.hair);
  }
  if (c.glasses) { for (const d of [-1, 1]) ell(g, d * ex + lx * 5, ey, rx + 9, ry + 5, 'rgba(255,255,255,.12)', 4); line(g, [[-ex + rx + 9, ey], [ex - rx - 9, ey]], 4, INK); }
  for (const d of [-1, 1]) ell(g, d * 45, hy + 28, 13, 8, 'rgba(220,80,80,.28)', 0);
  line(g, [[-2 + lx * 6, hy + 18], [5 + lx * 6, hy + 24], [-1 + lx * 6, hy + 27]], 2.5, 'rgba(60,20,30,.55)');
  const my = hy + 44, mx = lx * 5, o = p.mouth || 0;
  if (c.beard) path(g, c.hair, q => { q.moveTo(-64, hy + 14); q.bezierCurveTo(-58, hy + 98, 58, hy + 98, 64, hy + 14); q.bezierCurveTo(34, hy + 44, -34, hy + 44, -64, hy + 14); }, 3);
  if (o > .12) { ell(g, mx, my + 3, 13 + o * 4, 4 + o * 14, '#5a1a26', 3.5); ell(g, mx, my + 7 + o * 8, 8, 3 + o * 3, '#d4606a', 0); }
  else if (f === 'smile' || f === 'joy') path(g, '#7a2430', q => { q.moveTo(mx - 22, my - 3); q.quadraticCurveTo(mx, my + 27, mx + 22, my - 3); q.quadraticCurveTo(mx, my + 5, mx - 22, my - 3); }, 3.5);
  else if (f === 'shock') ell(g, mx, my + 5, 10, 14, '#5a1a26', 3.5);
  else if (f === 'sad' || f === 'cry' || f === 'worried') path(g, null, q => { q.moveTo(mx - 15, my + 8); q.quadraticCurveTo(mx, my - 7, mx + 15, my + 8); }, 4.5);
  else if (f === 'determined') line(g, [[mx - 14, my + 3], [mx + 14, my + 1]], 4.5, INK);
  else if (f === 'blank' || f === 'curious') line(g, [[mx - 10, my + 2], [mx + 10, my + 2]], 4.5, INK);
  else path(g, null, q => { q.moveTo(mx - 15, my); q.quadraticCurveTo(mx, my + 11, mx + 15, my); }, 4.5);
  if (c.stache) path(g, c.hair, q => { q.moveTo(mx - 34, my - 2); q.quadraticCurveTo(mx, my - 24, mx + 34, my - 2); q.quadraticCurveTo(mx, my - 8, mx - 34, my - 2); }, 3);
  if (p.tear) for (const d of p.tear > 1 ? [-1, 1] : [1]) { const k = (t * .55 + (d > 0 ? .4 : 0)) % 1;
    path(g, '#9fe0ff', q => { const x = d * 44, y = hy + 20 + k * 48; q.moveTo(x, y - 12); q.quadraticCurveTo(x + 10, y + 4, x, y + 8); q.quadraticCurveTo(x - 10, y + 4, x, y - 12); }, 2); }
}

function dog(g, x, y, s, t, mood = 'happy') {
  g.save(); g.translate(x, y); g.scale(s, s);
  const hop = mood === 'happy' ? Math.abs(Math.sin(t * 7)) * 18 : 0;
  ell(g, 0, 2, 80, 12, 'rgba(30,10,40,.22)', 0); g.translate(0, mood === 'sleep' ? 24 : -hop);
  if (mood !== 'sleep') { for (const lx of [-52, -22, 24, 52]) limb(g, [[lx, -54], [lx, -10]], 17, '#c8813c');
    limb(g, [[-66, -76], [-100 + Math.sin(t * 14) * 14, -122]], 12, '#c8813c'); }
  ell(g, 0, -66, 82, 45, '#d8924a'); ell(g, 14, -52, 40, 24, '#f3dcb8', 0);
  const hx = 72, hy = mood === 'sleep' ? -48 : -114;
  ell(g, hx, hy, 46, 42, '#d8924a'); ell(g, hx + 26, hy + 12, 30, 22, '#f3dcb8');
  ell(g, hx + 46, hy + 3, 11, 8, INK, 0);
  ell(g, hx - 34, hy + 2, 18, 36, '#8a5226', 3.5, INK, .3);
  if (mood === 'sleep') line(g, [[hx - 4, hy - 8], [hx + 8, hy - 3], [hx + 20, hy - 8]], 4, INK);
  else { ell(g, hx + 8, hy - 10, 8, 10, INK, 0); ell(g, hx + 5, hy - 14, 3, 3, '#fff', 0); }
  if (mood === 'happy') ell(g, hx + 30, hy + 36, 10, 17, '#e26a78', 3);
  g.restore();
}

function cow(g, x, y, s, t) {
  g.save(); g.translate(x, y); g.scale(s, s);
  for (const lx of [-80, -40, 40, 80]) limb(g, [[lx, -80], [lx, -10]], 26, '#f4f0ea');
  ell(g, 0, -112, 130, 72, '#f4f0ea'); ell(g, -40, -128, 44, 34, '#3a2e34', 0); ell(g, 50, -92, 34, 26, '#3a2e34', 0);
  const hx = 140, hy = -158 + Math.sin(t * 1.6) * 4;
  ell(g, hx, hy, 50, 54, '#f4f0ea'); ell(g, hx + 6, hy + 30, 42, 28, '#eeb0b0');
  for (const d of [-1, 1]) { ell(g, hx + d * 56, hy - 18, 24, 12, '#3a2e34', 3, INK, d * .4); poly(g, [[hx + d * 18, hy - 48], [hx + d * 34, hy - 84], [hx + d * 40, hy - 42]], '#e8d8a8', 3);
    ell(g, hx + d * 20, hy - 12, 8, 10, INK, 0); ell(g, hx + 6 + d * 16, hy + 30, 6, 8, '#7a3a44', 0); }
  line(g, [[hx - 22, hy - 30], [hx - 4, hy - 24]], 5, INK); line(g, [[hx + 22, hy - 30], [hx + 4, hy - 24]], 5, INK);
  g.restore();
}

function van(g, x, y, s, ang) {
  g.save(); g.translate(x, y); g.rotate(ang); g.scale(s, s);
  rect(g, -190, -190, 290, 150, 22, '#f3e6c8', 5);
  path(g, '#e0533f', q => { q.moveTo(100, -150); q.lineTo(160, -150); q.quadraticCurveTo(210, -110, 212, -90); q.lineTo(214, -40); q.lineTo(100, -40); q.closePath(); }, 5);
  rect(g, 114, -138, 58, 46, 8, '#bfe6f5'); ell(g, -45, -115, 52, 34, '#d99a44', 4); line(g, [[-70, -120], [-56, -130]], 5, '#f6cf8a'); line(g, [[-40, -122], [-26, -132]], 5, '#f6cf8a');
  for (const wx of [-112, 138]) { ell(g, wx, -36, 42, 42, '#2c2630', 5); ell(g, wx, -36, 17, 17, '#b8b4c0', 3); }
  g.restore();
}

// ------------------------------------------------------------------ фондор (бир жолу тартылып, кэште турат)
function sky(g, a, b) { const q = g.createLinearGradient(0, 0, 0, H); q.addColorStop(0, a); q.addColorStop(1, b); g.fillStyle = q; g.fillRect(-300, -200, W + 600, H + 400); }
function glow(g, x, y, r, col) { const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, col); q.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); }
function hill(g, y, amp, col, phase) { path(g, col, q => { q.moveTo(-300, H + 200); for (let x = -300; x <= W + 300; x += 60) q.lineTo(x, y + Math.sin(x * .0031 + phase) * amp + Math.sin(x * .0077 + phase * 2) * amp * .4); q.lineTo(W + 300, H + 200); }, 0); }
function tree(g, x, y, s, col = '#2f9a6a') { rect(g, x - 14 * s, y - 120 * s, 28 * s, 130 * s, 6, '#7a4a34', 0); for (const [dx, dy, r] of [[0, -190, 90], [-62, -138, 66], [62, -142, 68], [0, -128, 74]]) ell(g, x + dx * s, y + dy * s, r * s, r * s, col, 0); ell(g, x - 26 * s, y - 214 * s, 44 * s, 30 * s, 'rgba(255,255,200,.22)', 0); }
function house(g, x, y, w, h, wall, roof, lit) { rect(g, x, y - h, w, h, 6, wall, 3); poly(g, [[x - 24, y - h + 4], [x + w / 2, y - h - w * .42], [x + w + 24, y - h + 4]], roof, 3); for (const fx of [.18, .62]) rect(g, x + w * fx, y - h * .68, w * .2, h * .28, 5, lit ? '#ffd86a' : '#9fd4ee', 3); }
function cloud(g, x, y, s, col = 'rgba(255,255,255,.92)') { for (const [dx, dy, r] of [[0, 0, 60], [66, 12, 46], [-68, 16, 44], [14, -28, 46]]) ell(g, x + dx * s, y + dy * s, r * s, r * s * .8, col, 0); }
function floor(g, y, col, seam) { rect(g, -300, y, W + 600, H - y + 250, 0, col, 0); for (let x = -300; x < W + 300; x += 150) line(g, [[x + (x - W / 2) * .02, y], [x + (x - W / 2) * .42, H + 200]], 3, seam); line(g, [[-300, y], [W + 300, y]], 5, seam); }
function window_(g, x, y, w, h, a, b, rainy) { rect(g, x - 16, y - 16, w + 32, h + 32, 10, '#8a5a3c', 4); const q = g.createLinearGradient(0, y, 0, y + h); q.addColorStop(0, a); q.addColorStop(1, b); g.fillStyle = q; g.fillRect(x, y, w, h); if (rainy) for (let i = 0; i < 90; i++) line(g, [[x + rnd(i) * w, y + rnd(i + 3) * (h - 30)], [x + rnd(i) * w - 7, y + rnd(i + 3) * (h - 30) + 26]], 2, 'rgba(220,240,255,.55)'); line(g, [[x + w / 2, y], [x + w / 2, y + h]], 10, '#8a5a3c'); line(g, [[x, y + h / 2], [x + w, y + h / 2]], 10, '#8a5a3c'); }
function lamp(g, x, y) { line(g, [[x, -200], [x, y]], 6, '#3a2a30'); path(g, '#e8a23a', q => q.arc(x, y + 56, 68, Math.PI, 0), 4); ell(g, x, y + 58, 26, 16, '#fff3b8', 0); glow(g, x, y + 110, 430, 'rgba(255,214,120,.36)'); }

function kitchenBase(g, wallA, wallB, winA, winB, rainy) {
  sky(g, wallA, wallB); for (let x = -200; x < W + 200; x += 96) rect(g, x, -200, 40, 1000, 0, 'rgba(255,255,255,.07)', 0);
  window_(g, 1210, 170, 420, 330, winA, winB, rainy);
  rect(g, 1150, 590, 640, 230, 10, '#5f8f86', 4); rect(g, 1130, 560, 680, 36, 8, '#e9d3a8', 4);
  for (const x of [1180, 1390, 1600]) { rect(g, x, 620, 170, 180, 8, '#6ea398', 3); ell(g, x + 85, 660, 9, 9, '#f2c64e', 2); }
  ell(g, 1330, 540, 56, 34, '#d8554a', 4); line(g, [[1330, 508], [1330, 486]], 10, INK); rect(g, 1560, 480, 60, 80, 10, '#7fb8d8', 3); rect(g, 1650, 500, 50, 60, 10, '#f0b84a', 3);
  floor(g, 815, '#c9905a', '#a86c3e');
}
// Эшиктин кашеги: бой өлчөгөн сызыктар
function doorframe(g, x, n = 26, hi = 0) {
  rect(g, x - 150, 120, 300, 700, 6, '#6a4230', 4); rect(g, x - 118, 150, 236, 672, 4, '#f3e3c3', 4);
  for (let i = 0; i < n; i++) { const y = 790 - i * (330 / n) - rnd(i) * 5; line(g, [[x - 112, y], [x - 70 + rnd(i + 9) * 26, y - 2]], 3, i < hi ? '#d8383f' : '#4a3a5a'); if (i % 2 === 0) { g.fillStyle = '#4a3a5a'; g.font = 'italic 15px serif'; g.fillText(`${(i % 12) + 1}.${14 + (i >> 2)}`, x - 40 + rnd(i) * 30, y + 4); } }
}

const BG = {
  kiosk(g) { sky(g, '#3d5b8f', '#8fb0c8'); cloud(g, 300, 120, 2.2, 'rgba(60,70,110,.75)'); cloud(g, 1400, 90, 2.6, 'rgba(60,70,110,.75)'); hill(g, 700, 50, '#3f6f70', 1); house(g, 80, 820, 300, 240, '#c98f70', '#7a3f55', true); house(g, 1550, 830, 270, 280, '#d8b070', '#4f5f8a', true); floor(g, 830, '#5c6580', '#4a5270');
    rect(g, 940, 260, 540, 580, 14, '#c8523f', 5); rect(g, 990, 380, 440, 270, 10, '#ffe7a8', 5); rect(g, 960, 650, 500, 46, 8, '#8a3a32', 4); for (let i = 0; i < 9; i++) poly(g, [[920 + i * 65, 260], [985 + i * 65, 260], [985 + i * 65, 330], [952 + i * 65, 352], [920 + i * 65, 330]], i % 2 ? '#f6efe0' : '#2f7a8a', 3);
    rect(g, 1070, 170, 280, 76, 14, '#f6efe0', 4); g.fillStyle = INK; g.font = '900 46px sans-serif'; g.textAlign = 'center'; g.fillText('TICKETS', 1210, 224); g.textAlign = 'left'; glow(g, 1210, 500, 420, 'rgba(255,210,110,.35)'); },
  road(g) { sky(g, '#4fb4f0', '#cdeeff'); cloud(g, 320, 170, 1.4); cloud(g, 1500, 120, 1.1); hill(g, 560, 70, '#6fc0a0', 2); hill(g, 650, 40, '#43a878', 4); for (const [x, s] of [[120, 1.3], [330, .9], [1600, 1], [1820, 1.4]]) tree(g, x, 760, s); floor(g, 760, '#b9936a', '#a47e58'); house(g, 1180, 760, 260, 200, '#f0d8a8', '#c8523f'); },
  kitchen(g) { kitchenBase(g, '#f2b36a', '#f7d9a0', '#6a86c8', '#c8d8f0', true); doorframe(g, 520); lamp(g, 1000, 120); },
  kitchenDawn(g) { kitchenBase(g, '#d98a86', '#f6c89a', '#ff9a72', '#ffe0a0'); doorframe(g, 520); glow(g, 1420, 340, 760, 'rgba(255,190,110,.35)'); },
  kitchenMorning(g) { kitchenBase(g, '#8fd0c4', '#dff0c8', '#4fb4f0', '#d8f2ff'); doorframe(g, 300, 27); glow(g, 1420, 340, 800, 'rgba(255,240,170,.35)'); },
  door(g) { sky(g, '#c9824a', '#e8b478'); doorframe(g, 960, 34); glow(g, 960, 420, 800, 'rgba(255,230,170,.25)'); floor(g, 815, '#a86c3e', '#8a5230'); },
  gym(g) { sky(g, '#7fc4d8', '#c8e8e0'); for (let x = 100; x < W; x += 420) window_(g, x, 90, 260, 170, '#bfe8ff', '#eefaff'); floor(g, 780, '#d9a055', '#b87e3a'); ell(g, 960, 960, 320, 80, null, 6, '#f6efe0');
    rect(g, 1180, 310, 460, 490, 10, '#57708f', 5); rect(g, 1200, 330, 420, 450, 4, '#2e3a50', 3); for (const y of [450, 590, 720]) line(g, [[1200, y], [1620, y]], 8, '#57708f'); for (const [x, y, c] of [[1270, 420, '#e86a4a'], [1420, 425, '#f2c64e'], [1340, 560, '#5ab070'], [1520, 690, '#e86a4a']]) ell(g, x, y, 34, 34, c, 3); },
  school(g) { sky(g, '#9ad0d8', '#e8f0d8'); for (let x = 80; x < 1900; x += 150) { rect(g, x, 250, 135, 560, 8, x % 300 > 150 ? '#4f7fae' : '#5a8fc0', 4); for (let i = 0; i < 4; i++) line(g, [[x + 36, 300 + i * 18], [x + 100, 300 + i * 18]], 5, '#2f4f74'); ell(g, x + 108, 540, 8, 8, '#f2c64e', 2); } floor(g, 810, '#c8b490', '#a89470'); },
  yard(g) { sky(g, '#62c0f0', '#d8f4ff'); cloud(g, 1380, 160, 1.3); hill(g, 600, 50, '#55b080', 3); house(g, 130, 800, 420, 330, '#f0c890', '#8a4a6a'); house(g, 1380, 800, 380, 300, '#a8c8e0', '#4a6a8a'); rect(g, 196, 640, 92, 160, 6, '#7a4a34', 4); floor(g, 800, '#7ac070', '#6ab060'); for (let x = 620; x < 1340; x += 62) rect(g, x, 690, 34, 140, 8, '#f6efe0', 3); line(g, [[600, 730], [1360, 730]], 14, '#f6efe0'); },
  ditch(g) { sky(g, '#54b8f4', '#e0f4ff'); cloud(g, 420, 140, 1.5); hill(g, 520, 90, '#72c4a8', 1); hill(g, 640, 60, '#46a870', 5); for (const x of [180, 1750]) tree(g, x, 760, 1.2); floor(g, 770, '#b9936a', '#a47e58'); ell(g, 1150, 900, 420, 80, '#7a5a3e', 5); },
  shelter(g) { sky(g, '#f7a35c', '#ffe0a8'); cloud(g, 300, 160, 1.2, 'rgba(255,240,220,.9)'); hill(g, 640, 50, '#6a9a70', 2); for (const x of [220, 500, 1550]) house(g, x, 800, 240, 220, '#e8c098', '#a0485a'); floor(g, 800, '#8a7a80', '#746670'); },
  field(g) { sky(g, '#4aaef0', '#d8f2ff'); cloud(g, 1500, 180, 1.6); cloud(g, 500, 120, 1); hill(g, 580, 70, '#8ad070', 0); hill(g, 700, 40, '#5cb85c', 2); floor(g, 780, '#6aa848', '#5c983e'); ell(g, 1100, 900, 360, 75, '#6e4c30', 5); ell(g, 1040, 888, 150, 30, '#8a6440', 0); },
  wall(g) { sky(g, '#3a2a6a', '#f48a62'); for (let i = 0; i < 70; i++) ell(g, rnd(i) * W, rnd(i + 5) * 380, 2 + rnd(i + 2) * 2, 2 + rnd(i + 2) * 2, '#fff', 0); glow(g, 1500, 640, 520, 'rgba(255,170,90,.55)'); hill(g, 640, 60, '#4a3a6a', 4); for (let i = 0; i < 16; i++) house(g, -100 + i * 140 + rnd(i) * 40, 760 + rnd(i + 8) * 60, 90, 80 + rnd(i) * 60, '#3a2a50', '#2a1c40', rnd(i + 3) > .3); floor(g, 830, '#2e2244', '#241a38'); rect(g, -300, 770, W + 600, 90, 8, '#8a6a70', 5); for (let x = -300; x < W + 300; x += 190) line(g, [[x, 775], [x, 855]], 4, '#5a4450'); },
  bedroom(g) { sky(g, '#1f2456', '#3a3a7a'); window_(g, 260, 150, 380, 320, '#141a48', '#35407a'); ell(g, 500, 240, 52, 52, '#fdf3c0', 0); glow(g, 500, 240, 190, 'rgba(255,240,180,.35)'); rect(g, 1360, 200, 360, 430, 8, '#5a3a5a', 4); for (let i = 0; i < 18; i++) rect(g, 1385 + (i % 6) * 52, 225 + ((i / 6) | 0) * 135, 38, 105, 4, ['#d8554a', '#4f9f8a', '#e8b04a'][i % 3], 3); floor(g, 800, '#5a3f50', '#45303e'); glow(g, 1050, 560, 620, 'rgba(255,200,110,.5)'); },
  desk(g) { sky(g, '#6a4230', '#8a5a3c'); for (let y = 0; y < H; y += 180) line(g, [[-300, y], [W + 300, y + 30]], 4, '#5a3626'); glow(g, 960, 420, 1000, 'rgba(255,220,140,.42)'); },
  soup(g) { kitchenBase(g, '#e89a5a', '#f6cf90', '#1f2456', '#3a4a8a'); lamp(g, 960, 110); },
  mill(g) { sky(g, '#1a2240', '#3f5a78'); for (let i = 0; i < 5; i++) cloud(g, i * 480, 90 + rnd(i) * 80, 2.8, 'rgba(25,30,60,.85)'); hill(g, 620, 60, '#1f3a48', 2); rect(g, 720, 260, 560, 560, 6, '#7a4a44', 5); poly(g, [[680, 268], [1000, 40], [1320, 268]], '#3a2a40', 5); for (const [x, y] of [[800, 340], [1100, 340], [800, 520], [1100, 520]]) rect(g, x, y, 100, 110, 6, '#ffc860', 4); rect(g, 950, 650, 100, 170, 6, '#3a2420', 4); ell(g, 620, 680, 170, 170, null, 24, '#5a3a30'); for (let a = 0; a < 8; a++) line(g, [[620, 680], [620 + Math.cos(a * .785) * 170, 680 + Math.sin(a * .785) * 170]], 10, '#5a3a30'); rect(g, -300, 800, W + 600, 500, 0, '#2a5a72', 0); },
  millIn(g) { sky(g, '#2a1c30', '#4a3448'); for (let x = -100; x < W + 200; x += 230) { rect(g, x, -100, 60, 900, 6, '#5a3a30', 4); line(g, [[x + 60, 120], [x + 230, 300]], 26, '#4a2e28'); } window_(g, 1400, 130, 300, 240, '#202a50', '#4a6080', true); for (const [x, y] of [[180, 690], [340, 720], [1700, 700]]) { ell(g, x, y, 100, 90, '#cdb288', 4); line(g, [[x - 30, y - 80], [x + 30, y - 80]], 14, '#8a6a48'); } floor(g, 760, '#6a4434', '#503024'); glow(g, 960, 520, 700, 'rgba(255,190,100,.28)'); },
  library(g) { sky(g, '#3a5a5a', '#5a7a70'); for (let r = 0; r < 4; r++) { rect(g, -100, 120 + r * 190, W + 200, 22, 4, '#6a4230', 3); for (let x = -80, i = 0; x < W + 80; x += 46, i++) rect(g, x, 142 + r * 190 + rnd(i + r) * 40, 34, 148 - rnd(i + r) * 40, 4, ['#d8554a', '#4f9f8a', '#e8b04a', '#6a7ac0', '#b06aa0'][(i * 3 + r) % 5], 2); } floor(g, 860, '#8a5a3c', '#6a4230'); lamp(g, 960, 60); },
  burst(g) { const q = g.createRadialGradient(960, 560, 60, 960, 560, 1200); q.addColorStop(0, '#fff0a0'); q.addColorStop(1, '#f2733f'); g.fillStyle = q; g.fillRect(-300, -200, W + 600, H + 400); for (let a = 0; a < 24; a += 2) poly(g, [[960, 560], [960 + Math.cos(a * .2618) * 1800, 560 + Math.sin(a * .2618) * 1800], [960 + Math.cos((a + 1) * .2618) * 1800, 560 + Math.sin((a + 1) * .2618) * 1800]], 'rgba(255,255,255,.14)', 0); },
  dark(g) { sky(g, '#140c1e', '#2a1a38'); glow(g, 960, 540, 800, 'rgba(120,90,190,.3)'); },
};
const bgCache = {};
function background(name) {
  if (bgCache[name]) return bgCache[name];
  const mk = () => { const c = document.createElement('canvas'); c.width = W + 600; c.height = H + 400; const g = c.getContext('2d'); g.translate(300, 200); return [c, g]; };
  const [a, ga] = mk(); BG[name](ga);
  const [b, gb] = mk(); gb.setTransform(1, 0, 0, 1, 0, 0); gb.filter = name === 'door' || name === 'desk' ? 'none' : 'blur(2.6px)'; gb.drawImage(a, 0, 0);
  return (bgCache[name] = b);
}

// ------------------------------------------------------------------ эффекттер жана графика
function rain(g, t, n = 260, alpha = .5) { for (let i = 0; i < n; i++) { const x = (rnd(i) * (W + 400) - t * 260 * (1 + rnd(i + 2))) % (W + 400), y = (rnd(i + 7) * H + t * (1400 + rnd(i) * 600)) % (H + 80) - 40; const xx = x < -200 ? x + W + 400 : x; line(g, [[xx, y], [xx - 9, y + 38]], 2 + rnd(i + 4) * 1.6, `rgba(210,232,255,${alpha})`); } }
function motes(g, t, col = 'rgba(255,240,190,.55)') { for (let i = 0; i < 46; i++) ell(g, (rnd(i) * W + Math.sin(t * .5 + i) * 60) % W, (rnd(i + 1) * H - t * (8 + rnd(i) * 16) + H * 20) % H, 2 + rnd(i + 2) * 4, 2 + rnd(i + 2) * 4, col, 0); }
function water(g, t, level) { for (const [off, col] of [[0, 'rgba(50,120,150,.82)'], [34, 'rgba(30,85,120,.86)']]) path(g, col, q => { q.moveTo(-300, H + 300); for (let x = -300; x <= W + 300; x += 40) q.lineTo(x, level + off + Math.sin(x * .012 + t * 3 + off) * 14); q.lineTo(W + 300, H + 300); }, 0); for (let i = 0; i < 14; i++) line(g, [[(rnd(i) * W + t * 90) % W, level + 40 + rnd(i + 3) * 200], [(rnd(i) * W + t * 90) % W + 70, level + 40 + rnd(i + 3) * 200]], 4, 'rgba(210,240,255,.5)'); }
function beam(g, y, ang) { g.save(); g.translate(1060, y); g.rotate(ang); rect(g, -520, -52, 1040, 104, 14, '#8a5a34', 6); for (let i = 0; i < 9; i++) line(g, [[-480 + i * 110, -20 + rnd(i) * 40], [-420 + i * 110, -16 + rnd(i) * 40]], 4, '#5a3620'); for (const d of [-1, 1]) ell(g, d * 500, 0, 30, 46, '#b07c48', 4); g.restore(); }
function branch(g, x, y, ang) { g.save(); g.translate(x, y); g.rotate(ang); limb(g, [[-260, 0], [260, -10]], 58, '#8a5a34'); limb(g, [[-90, -8], [-180, -110]], 24, '#8a5a34'); limb(g, [[60, -12], [140, -130]], 28, '#8a5a34'); for (const [lx, ly] of [[-190, -130], [-150, -100], [150, -146], [110, -118], [268, -20]]) ell(g, lx, ly, 46, 26, '#4ca850', 3, INK, .5); g.restore(); }

function label(g, text, x, y, size, fill = '#ffd21f', k = 1, rot = -2) {
  if (k <= 0) return; g.save(); g.translate(x, y); g.rotate(rot * .01745); const s = back(k); g.scale(s, s);
  g.font = `900 ${size}px "DejaVu Sans", sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
  g.lineWidth = size * .28; g.strokeStyle = INK; g.strokeText(text, 0, 0); g.fillStyle = fill; g.fillText(text, 0, 0); g.restore();
}
function card(g, x, y, w, h, k, fn) { if (k <= 0) return; g.save(); g.translate(x + w / 2, y + h / 2); const s = back(k); g.scale(s, s); g.translate(-w / 2, -h / 2); g.shadowColor = 'rgba(20,5,30,.4)'; g.shadowBlur = 24; g.shadowOffsetY = 10; rect(g, 0, 0, w, h, 28, '#fffaf0', 0); g.shadowColor = 'transparent'; rect(g, 0, 0, w, h, 28, null, 5); fn(g); g.restore(); }
function text_(g, s, x, y, size, col = INK, align = 'left', weight = 800) { g.font = `${weight} ${size}px "DejaVu Sans", sans-serif`; g.fillStyle = col; g.textAlign = align; g.textBaseline = 'middle'; g.fillText(s, x, y); g.textAlign = 'left'; }
// «эстегенден чыкты» билдирүүсү (menin_montaj 25-message-banner ыргагында, өзүбүз тарткан)
function forgot(g, who, k, y = 120) { if (k <= 0) return; card(g, 610, y, 700, 128, Math.min(k * 3, 1), q => { ell(q, 72, 64, 40, 40, '#e0533f', 4); text_(q, '−1', 72, 66, 38, '#fff', 'center', 900); text_(q, who, 134, 46, 36); text_(q, 'no longer remembers you', 134, 90, 27, '#6a5a70', 'left', 600); }); }
// дептердин барагы (menin_montaj 19-checklist ыргагында)
function notebook(g, rows, x = 450, y = 110, w = 1020) {
  g.save(); g.shadowColor = 'rgba(20,5,30,.45)'; g.shadowBlur = 40; g.shadowOffsetY = 18; rect(g, x, y, w, 860, 20, '#fbf4df', 0); g.restore(); rect(g, x, y, w, 860, 20, null, 6);
  for (let i = 0; i < 10; i++) { line(g, [[x + 30, y + 150 + i * 72], [x + w - 30, y + 150 + i * 72]], 3, '#a8c4e0'); } line(g, [[x + 120, y + 10], [x + 120, y + 850]], 4, '#e8909a');
  for (let i = 0; i < 12; i++) ell(g, x + 4, y + 60 + i * 66, 20, 11, '#c8c4d0', 4);
  text_(g, 'WHAT I LIFTED  →  WHO I LOST', x + 150, y + 92, 40, '#3a2a6a', 'left', 900);
  rows.forEach(([a, b, k], i) => { if (k <= 0) return; const yy = y + 190 + i * 115; g.save(); g.beginPath(); g.rect(x, yy - 50, w * clamp(k * 1.6), 100); g.clip(); text_(g, a, x + 160, yy, 46, '#2a3a7a', 'left', 700); text_(g, '→', x + 500, yy, 46, '#2a3a7a'); text_(g, b, x + 590, yy, 46, '#c0303a', 'left', 800); if (k > .8) line(g, [[x + 588, yy + 4], [x + 600 + g.measureText(b).width * clamp((k - .8) * 5), yy - 6]], 6, '#c0303a'); g.restore(); });
}
