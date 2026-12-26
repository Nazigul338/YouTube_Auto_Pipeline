'use strict';
// node thumb.js <out.jpg> — WI-10 обложкасы (1280×720): тынч чоң каарман, бүдөмүктөлүп жоголуп бараткан катар.
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  await p.setContent('<canvas id="c" width="1280" height="720"></canvas>');
  await p.addScriptTag({ content: fs.readFileSync(path.join(__dirname, 'engine.js'), 'utf8') });
  const url = await p.evaluate(() => {
    const c = document.getElementById('c'), g = c.getContext('2d');
    const sky = g.createLinearGradient(0, 0, 0, 720); sky.addColorStop(0, '#0b62d6'); sky.addColorStop(1, '#63d3ff'); g.fillStyle = sky; g.fillRect(0, 0, 1280, 720);
    g.fillStyle = 'rgba(255,255,255,.16)'; for (let i = 0; i < 18; i++) { const a = i * Math.PI / 9; g.beginPath(); g.moveTo(330, 420); g.arc(330, 420, 1500, a, a + .17); g.fill(); }
    // жаның менен бир катар, алыстаган сайын кичирейип өчөт
    const draw = (id, x, y, s, o, alpha, rim) => {
      const l = document.createElement('canvas'); l.width = 1280; l.height = 720; const q = l.getContext('2d'); person(q, id, { x, y, s, t: 1, shadow: false, ...o });
      const w = document.createElement('canvas'); w.width = 1280; w.height = 720; const r = w.getContext('2d');
      for (let k = 0; k < 16; k++) r.drawImage(l, Math.cos(k * .393) * rim, Math.sin(k * .393) * rim);
      r.globalCompositeOperation = 'source-in'; r.fillStyle = '#fff'; r.fillRect(0, 0, 1280, 720);
      r.globalCompositeOperation = 'source-over'; r.drawImage(l, 0, 0);
      g.globalAlpha = alpha; g.drawImage(w, 0, 0); g.globalAlpha = 1;
    };
    draw('lina', 1195, 970, 1.15, { face: 'blank' }, .3, 6);
    draw('nim', 1055, 990, 1.45, { face: 'blank' }, .55, 7);
    draw('dad', 850, 1180, 1.85, { face: 'blank', look: [-1, 0] }, 1, 9);
    draw('juno', 300, 1090, 3.0, { face: 'sad', look: [.9, 0], tear: 1 }, 1, 11);
    const word = (s, x, y, size, c1, c2, rot) => { g.save(); g.translate(x, y); g.rotate(rot); g.font = `900 ${size}px sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.lineWidth = size * .24; g.strokeStyle = '#140a22'; g.strokeText(s, 0, 0); const gr = g.createLinearGradient(0, -size / 2, 0, size / 2); gr.addColorStop(0, c1); gr.addColorStop(1, c2); g.fillStyle = gr; g.fillText(s, 0, 0); g.restore(); };
    word('DAD', 800, 105, 150, '#fff27a', '#ffb000', -.04);
    word('FORGOT ME', 830, 250, 108, '#ff6a5a', '#d4101c', -.04);
    g.strokeStyle = '#ffd21f'; g.lineWidth = 12; g.lineCap = 'round'; for (const [x1, y1, x2, y2] of [[610, 400, 665, 435], [595, 490, 655, 500], [1085, 390, 1030, 430], [1105, 480, 1045, 495]]) { g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke(); }
    return c.toDataURL('image/jpeg', .92);
  });
  fs.writeFileSync(process.argv[2], Buffer.from(url.split(',')[1], 'base64'));
  await b.close();
})();
