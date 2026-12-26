'use strict';
// Убакыт, камера, өтүүлөр, сөздөгөндө ооз.
let DATA, LIST;
const norm = s => s.toLowerCase().replace(/[^a-z0-9' ]/g, '');
// Диктордун сөздөрү: кыскартуулар жазылышы ар башка болушу мүмкүн
const FIX = { "that's": 'that is', "i'm": 'i am', "you've": 'you have', "it's": 'it is', "don't": 'do not', "can't": 'cannot', "i've": 'i have', "isn't": 'is not', "he's": 'he is', "doesn't": 'does not' };
function flat(words) { const out = []; for (const [w, a, b] of words) { const x = norm(w); (FIX[x] || x).split(' ').forEach(p => out.push([p, a, b])); } return out; }
const QUOTES = [ // [бөлүм, башы, аягы, ким]
  [0, 'first time riding', 'he asks', 'ticket'], [0, 'it is me', 'you say', 'juno'], [0, 'sure it is', 'you do not connect', 'ticket'], [0, 'still short', 'he says', 'dad'], [0, 'still growing', 'allegedly', 'juno'], [0, 'allegedly', 'there are', 'dad'],
  [2, 'did you see', 'and then', 'woman1'], [2, 'what girl', 'you are the', 'man1'], [3, 'look says', 'says nim', 'nim'], [3, 'take it', 'you both', 'nim'], [3, 'and it is moving', 'you say', 'juno'], [3, 'no fever', 'he says', 'dad'], [3, 'just nonsense', 'you do not lift', 'dad'],
  [4, 'how many names', 'he asks', 'dad'], [4, 'do', 'you know how', 'juno'], [4, 'you know how', 'three', 'dad'], [4, 'three', 'am i', 'juno'], [4, 'am i the', 'you do not answer', 'dad'], [4, 'then leave it', 'he says', 'dad'], [4, 'leave it i would', 'it is the most', 'dad'], [4, 'who is that', 'the third', 'nim'], [4, 'thank you miss', null, 'dad'],
  [5, 'i do not know', 'he says at last', 'dad'], [5, 'and his voice', 'you nod', null], [5, 'i am sorry', 'you nod', 'dad'], [5, 'but somebody', 'he says has', 'dad'], [5, 'has been measuring', 'stand here', 'dad'], [5, 'stand here', 'you stand', 'dad'], [5, 'still short', 'still growing', 'dad'], [5, 'still growing', 'allegedly', 'juno'], [5, 'allegedly', 'he says and', 'dad'],
  [6, 'cannot do it', 'you say', 'juno'], [6, 'too strong', 'and your dad', 'juno']];
let SPANS = [], CUT = [];
function find(sec, phrase, from = 0) {
  const w = sec, p = phrase.split(' ');
  for (let i = from; i <= w.length - p.length; i++) if (p.every((x, j) => w[i + j][0] === x)) return i;
  return -1;
}
function init(data) {
  DATA = data; const secs = data.words.map(flat), cursor = secs.map(() => 0), missing = [];
  LIST = SHOTS.map(s => { const [sec, phrase] = [+s.at.split(':')[0], s.at.slice(s.at.indexOf(':') + 1)]; const i = find(secs[sec], phrase, cursor[sec]); if (i < 0) { missing.push(s.at); return null; } cursor[sec] = i + 1; return { ...s, sec, t0: secs[sec][i][1] - .12 }; }).filter(Boolean);
  LIST[0].t0 = 0;
  LIST.forEach((s, i) => s.t1 = i + 1 < LIST.length ? LIST[i + 1].t0 : data.end);
  const qc = secs.map(() => 0);
  for (const [sec, a, b, who] of QUOTES) { if (!who) continue; const w = secs[sec], i = find(w, a, 0); if (i < 0) { missing.push('q ' + sec + ':' + a); continue; } const j = b ? find(w, b, i + 1) : w.length; for (let k = i; k < (j < 0 ? Math.min(i + 4, w.length) : j); k++) SPANS.push([w[k][1], w[k][2], who]); }
  return { missing, shots: LIST.map(s => ({ at: s.at, t0: s.t0, t1: s.t1, sec: s.sec, bg: s.bg, sfx: s.sfx || [] })), end: data.end };
}
const main = () => document.getElementById('c').getContext('2d');
let buf, bg2;
function frame(t) {
  let i = LIST.findIndex(s => t < s.t1); if (i < 0) i = LIST.length - 1;
  const s = LIST[i], u = t - s.t0, dur = s.t1 - s.t0, k = clamp(u / dur);
  window.SPEAK = null;
  for (const [a, b, who] of SPANS) if (t >= a && t <= b) { window.SPEAK = { who, open: .25 + .75 * Math.abs(Math.sin((t - a) * 17)) }; break; }
  if (!buf) { buf = document.createElement('canvas'); buf.width = W; buf.height = H; }
  const g = buf.getContext('2d');
  const c = s.cam || [960, 540, 1.02, 960, 540, 1.08];
  const e = ease(clamp(u / Math.min(dur, 9)));
  let cx = lerp(c[0], c[3], e), cy = lerp(c[1], c[4], e), z = lerp(c[2], c[5], e);
  // узун кадр: 3 секунддан кийин кескин жакындатуу (ритм)
  if (dur > 3.6) { const n = Math.floor(u / 2.7); if (n % 2 === 1) { const p = back((u - n * 2.7) / .22); z *= 1 + .13 * p; cy -= 26 * p; } }
  const prev = LIST[i - 1], changed = prev && prev.bg !== s.bg;
  const wk = changed ? 1 - clamp(u / .2) : 0, dir = i % 2 ? 1 : -1;
  const snap = !changed && u < .22 ? (1 - u / .22) * .09 : 0;
  let shx = 0, shy = 0; const su = u - (s.shakeAt || 0);
  if (s.shake && su > 0 && su < .9) { const a = (1 - su / .9) * 26 * s.shake; shx = Math.sin(t * 91) * a; shy = Math.cos(t * 77) * a; }
  const tilt = Math.sin(i * 2.4) * .008 * (1 - e * .6);
  z *= 1 + snap + wk * .12;
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.translate(W / 2 + shx + wk * wk * dir * 420, H / 2 + shy); g.rotate(tilt); g.scale(z, z); g.translate(-cx, -cy);
  g.drawImage(background(s.bg), -300, -200);
  s.draw(g, t, u, k);
  if (!/dark|desk|burst/.test(s.bg)) motes(g, t, /mill/.test(s.bg) ? 'rgba(180,210,255,.3)' : 'rgba(255,240,190,.45)');
  const out = main(); out.setTransform(1, 0, 0, 1, 0, 0); out.globalAlpha = 1; out.filter = 'none';
  out.drawImage(buf, 0, 0);
  if (wk > .02) { for (let n = 1; n <= 4; n++) { out.globalAlpha = .22; out.drawImage(buf, -dir * n * wk * 60, 0); out.drawImage(buf, dir * n * wk * 30, 0); } out.globalAlpha = 1; }
  const v = out.createRadialGradient(960, 540, 560, 960, 540, 1180); v.addColorStop(0, 'rgba(20,5,35,0)'); v.addColorStop(1, 'rgba(20,5,35,.34)'); out.fillStyle = v; out.fillRect(0, 0, W, H);
  // бөлүмдөр арасында жана аягында караңгылатуу
  const next = LIST[i + 1];
  let dark = 0;
  if (next && next.sec !== s.sec) dark = clamp((u - (dur - .45)) / .45);
  if (prev && prev.sec !== s.sec) dark = Math.max(dark, 1 - clamp(u / .45));
  if (!next) dark = clamp((t - (DATA.end - 1.6)) / 1.4);
  if (dark) { out.fillStyle = `rgba(10,5,18,${dark})`; out.fillRect(0, 0, W, H); }
}
