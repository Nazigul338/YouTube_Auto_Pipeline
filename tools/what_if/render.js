'use strict';
// node render.js <episode> <workdir> [still t1,t2,…] — кадрларды тартып, ffmpeg'ге берет (4 агым).
const fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const { chromium } = require('playwright');
const [, , ep, work, mode, arg] = process.argv;
const FPS = 30, data = JSON.parse(fs.readFileSync(path.join(work, 'words.json')));
const read = f => fs.readFileSync(path.join(__dirname, f), 'utf8');

async function open(browser) {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on('pageerror', e => { console.error('PAGE', e.message); process.exit(1); });
  await page.setContent('<canvas id="c" width="1920" height="1080"></canvas>');
  for (const f of ['engine.js', ep + '/storyboard.js', 'player.js']) await page.addScriptTag({ content: read(f) });
  const info = await page.evaluate(d => init(d), data);
  return [page, info];
}
const grab = async (page, t) => Buffer.from((await page.evaluate(t => { frame(t); return document.getElementById('c').toDataURL('image/jpeg', .93); }, t)).split(',')[1], 'base64');

(async () => {
  const browser = await chromium.launch();
  const [first, info] = await open(browser);
  fs.writeFileSync(path.join(work, 'timeline.json'), JSON.stringify(info));
  if (mode === 'still') {
    for (const t of arg.split(',').map(Number)) fs.writeFileSync(path.join(work, `still_${t}.jpg`), await grab(first, t));
    return browser.close();
  }
  const total = Math.ceil(data.end * FPS), N = 4, per = Math.ceil(total / N);
  await Promise.all([...Array(N).keys()].map(async i => {
    const [page] = i ? await open(await chromium.launch()) : [first];
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', path.join(work, `part${i}.mp4`)], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = i * per; f < Math.min(total, (i + 1) * per); f++) {
      if (!ff.stdin.write(await grab(page, f / FPS))) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 600 === 0) console.log('frame', f, '/', total);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }));
  await Promise.all(browser ? [browser.close()] : []);
  process.exit(0);
})();
