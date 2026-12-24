// node render.js stills 2,12,18   -> PNG frames
// node render.js video            -> snowstorm_test.mp4 (frames + synthetic wind, no voice)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { execFileSync, spawn } = require('child_process');
const THREE = process.env.THREE_PATH || '/root/.claude/skills/stickman-films/assets/engine/three.min.js';
const out = path.resolve(process.env.OUT || 'out'), FPS = 30;
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const errors = []; page.on('pageerror', e => errors.push(e.message)); page.on('console', m => m.type() === 'error' && errors.push(m.text()));
  await page.route('**/three.min.js', r => r.fulfill({ path: THREE, contentType: 'text/javascript' }));
  await page.goto('file://' + path.join(__dirname, 'index.html'));
  const shot = async t => { await page.evaluate(t => window.renderAt(t), t); return page.screenshot({ type: 'jpeg', quality: 92 }); };
  if (process.argv[2] === 'stills') {
    for (const t of process.argv[3].split(',').map(Number)) fs.writeFileSync(path.join(out, `still_${t}.jpg`), await shot(t));
  } else {
    const dur = await page.evaluate(() => window.DUR);
    const mp4 = path.join(out, 'snowstorm_test.mp4');
    const wind = `anoisesrc=color=brown:amplitude=0.9:duration=${dur}:seed=5,lowpass=f=700,highpass=f=90,` +
      `volume='if(lt(t,37),0.35+0.45*min(t/9,1)+0.12*sin(t*1.7),max(0.12,0.8-(t-37)*0.3))':eval=frame,afade=t=in:d=1,afade=t=out:st=${dur - 1}:d=1`;
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-f', 'lavfi', '-i', wind,
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', '-b:a', '128k', '-shortest', mp4], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = 0; f < dur * FPS; f++) { const b = await shot(f / FPS); if (!ff.stdin.write(b)) await new Promise(r => ff.stdin.once('drain', r)); }
    ff.stdin.end(); await new Promise((res, rej) => ff.on('close', c => c ? rej(new Error('ffmpeg ' + c)) : res()));
  }
  await browser.close();
  if (errors.length) { console.error(errors.join('\n')); process.exit(1); }
  console.log('ok');
})();
