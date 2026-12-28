// node tools/views.mjs <page> <out-prefix> '[[[pos],[target],fov],...]'
import { chromium } from 'playwright-core'; import { createServer } from 'vite';
const [page_, out, views] = process.argv.slice(2);
const s = await createServer({ server: { port: 5300 + Math.floor(Math.random() * 500), host: '127.0.0.1' }, logLevel: 'error', cacheDir: '/tmp/vite-views' }); await s.listen();
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 1600, height: 900 } }); p.on('console', m => m.type() !== 'debug' && console.log(m.text())); p.on('pageerror', e => console.log('ERR', e.message));
await p.goto(`http://127.0.0.1:${s.config.server.port}/${page_}`); await p.waitForFunction(() => window.ready, null, { timeout: 90000 });
let i = 0; for (const v of JSON.parse(views)) { await p.evaluate(v => window.view(...v), v); await p.screenshot({ path: `${out}${i++}.png` }); }
await b.close(); await s.close(); process.exit(0);
