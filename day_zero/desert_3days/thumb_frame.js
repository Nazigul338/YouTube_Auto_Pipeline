const { launch, openProject } = require('/root/.claude/skills/stickman-films/scripts/_browser');
(async () => { const br = await launch({}); const { p, errors } = await openProject(br, process.argv[2], 9, 960, 540, 2);
  await p.evaluate(() => { window.__frame(0); for (const id of ['sub', 'key', 'chap', 'day', 'nav', 'play', 'card', 'fade']) { const e = document.getElementById(id); if (e) e.style.display = 'none'; } });
  await p.screenshot({ path: process.argv[3] }); if (errors.length) console.log(errors); await br.close(); })();
