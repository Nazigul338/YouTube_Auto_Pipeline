// node render.js sheet | video   (OUT=folder)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const out = path.resolve(process.env.OUT || 'out'), FPS = 30;
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 1536, height: 1024 } });
  const errors = []; page.on('pageerror', e => errors.push(e.message));
  await page.goto('file://' + path.join(__dirname, 'index.html'));
  if (process.argv[2] === 'video') {
    await page.setViewportSize({ width: 1280, height: 720 });
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '19', path.join(out, 'hero_motion.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = 0; f < 12 * FPS; f++) { await page.evaluate(t => frame(t), f / FPS); const b = await page.screenshot({ type: 'jpeg', quality: 92 }); if (!ff.stdin.write(b)) await new Promise(r => ff.stdin.once('drain', r)); }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  } else { await page.evaluate(() => sheet()); await page.screenshot({ path: path.join(out, 'hero_sheet.png') }); }
  await browser.close();
  if (errors.length) { console.error(errors.join('\n')); process.exit(1); }
  console.log('ok');
})();
