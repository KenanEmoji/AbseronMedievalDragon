// node tools/ui/shots.mjs [outDir] [WxH,...] [only] : bundles dev.html and photographs every screen.
import { chromium } from 'playwright-core'; import esbuild from 'esbuild'; import fs from 'fs'; import path from 'path';
const out = process.argv[2] || '/tmp/ui-shots', sizes = (process.argv[3] || '1920x1080,1280x720').split(','), only = process.argv[4]?.split(',');
const src = path.resolve(import.meta.dirname, '../../src/ui'), d = out + '/build'; fs.mkdirSync(d, { recursive: true });
await esbuild.build({ entryPoints: [src + '/dev.js'], bundle: true, outdir: d, logLevel: 'error' });
fs.writeFileSync(d + '/dev.html', fs.readFileSync(src + '/dev.html', 'utf8').replace(/<script.*?<\/script>/, '<link rel="stylesheet" href="dev.css"><script src="dev.js"></script>'));
const br = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--allow-file-access-from-files'] });
const S = [
  ['loading', 's=loading'], ['menu', 's=menu'], ['start', 's=menu', ['Enter']], ['settings', 's=menu', ['ArrowDown', 'Enter', 'ArrowDown']], ['controls', 's=menu', ['ArrowUp', 'Enter']],
  ['pause', 's=pause'], ['map', 's=map'], ['mapgo', 's=map', ['ArrowRight', 'Enter']], ['hud', 's=hud&live=0'], ['fight', 's=fight&live=0'], ['fight-sky', 's=fight&live=0&bg=sky'], ['fight-ground', 's=fight&live=0&bg=ground'],
  ['calm-sky', 's=calm&bg=sky', [], 6500], ['ground', 's=ground&live=0'], ['place', 's=place&live=0', [], 1400], ['place-sky', 's=place&live=0&bg=sky', [], 1400], ['toast', 's=toast&live=0'], ['menu-sky', 's=menu&bg=sky'],
];
for (const z of sizes) {
  const [width, height] = z.split('x').map(Number), pg = await br.newPage({ viewport: { width, height } });
  pg.on('pageerror', e => console.log('ERR', e.message)); pg.on('console', m => m.type() === 'error' && console.log('CON', m.text()));
  for (const [n, qs, keys = [], wait = 900] of S) {
    if (only && !only.includes(n)) continue;
    await pg.goto(`file://${d}/dev.html?bar=0&${qs}`); await pg.waitForTimeout(150);
    for (const k of keys) { await pg.keyboard.press(k); await pg.waitForTimeout(60); }
    await pg.waitForTimeout(wait); await pg.screenshot({ path: `${out}/${n}-${width}.png` });
  }
  await pg.close();
}
await br.close();
