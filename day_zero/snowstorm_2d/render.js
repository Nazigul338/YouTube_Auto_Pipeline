// python3 tts.py OUT/voice && OUT=... node render.js video      (or: node render.js stills 2,10,20)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const out = path.resolve(process.env.OUT || 'out'), FPS = 30;
(async () => {
  const script = require('./script.json'), durations = require(path.join(out, 'voice', 'durations.json'));
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5 });
  const errors = []; page.on('pageerror', e => errors.push(e.message));
  await page.goto('file://' + path.join(__dirname, 'index.html'));
  const info = await page.evaluate(([s, d]) => setup(s, d), [script, durations]);
  const shot = async t => { await page.evaluate(t => frame(t), t); return page.screenshot({ type: 'jpeg', quality: 93 }); };
  if (process.argv[2] === 'stills') {
    const list = process.argv[3] ? process.argv[3].split(',').map(Number) : info.starts.map(([, t], i) => t + durations[info.starts[i][0]] * 0.75);
    for (let i = 0; i < list.length; i++) fs.writeFileSync(path.join(out, `still_${String(i).padStart(2, '0')}.jpg`), await shot(list[i]));
  } else {
    const inputs = [], chains = [];
    info.starts.forEach(([id, t], i) => { inputs.push('-i', path.join(out, 'voice', id + '.wav')); chains.push(`[${i + 1}:a]adelay=${Math.round(t * 1000)}:all=1[v${i}]`); });
    const n = info.starts.length;
    const wind = `anoisesrc=color=brown:amplitude=0.5:duration=${info.dur}:sample_rate=48000:seed=7,lowpass=f=650,highpass=f=100,volume='0.22+0.08*sin(t*1.3)':eval=frame,afade=t=in:d=1,afade=t=out:st=${info.dur - 1.5}:d=1.5[w]`;
    const graph = chains.join(';') + `;${info.starts.map((_, i) => `[v${i}]`).join('')}amix=inputs=${n}:normalize=0[voice];${wind};[voice][w]amix=inputs=2:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11[a]`;
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', ...inputs, '-filter_complex', graph, '-map', '0:v', '-map', '[a]',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-t', String(info.dur), '-movflags', '+faststart', path.join(out, 'snowstorm_2d.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = 0; f < Math.floor(info.dur * FPS); f++) { const b = await shot(f / FPS); if (!ff.stdin.write(b)) await new Promise(r => ff.stdin.once('drain', r)); }
    ff.stdin.end(); await new Promise((res, rej) => ff.on('close', c => c ? rej(new Error('ffmpeg ' + c)) : res()));
  }
  await browser.close();
  if (errors.length) { console.error(errors.slice(0, 5).join('\n')); process.exit(1); }
  console.log('ok', info.dur.toFixed(1) + ' s');
})();
