// UI test bench. ?s=<step> opens a step, &bar=0 hides the buttons, &bg=sky|ground changes the backdrop. Keys F1..F10 step too.
import { createUI } from './index.js';
const q = new URLSearchParams(location.search), cv = document.getElementById('scene');
function scene(bg) {
  const W = cv.width = innerWidth, H = cv.height = innerHeight, g = cv.getContext('2d'), hz = H * .56;
  const grad = (y0, y1, s) => { const f = g.createLinearGradient(0, y0, 0, y1); s.forEach((c, i) => f.addColorStop(i / (s.length - 1), c)); return f; };
  if (bg === 'sky') { g.fillStyle = grad(0, H, ['#9cc4ea', '#dcebf5', '#fbfaf4', '#e9dfc4']); g.fillRect(0, 0, W, H); return; }
  if (bg === 'ground') { g.fillStyle = grad(0, H, ['#1b1a17', '#2a2720', '#14130f']); g.fillRect(0, 0, W, H); return; }
  g.fillStyle = grad(0, hz, ['#27344f', '#5a5a72', '#b97f68', '#f0b277']); g.fillRect(0, 0, W, hz);
  g.fillStyle = '#ffe3b0'; g.beginPath(); g.arc(W * .57, hz - H * .03, H * .03, 0, 7); g.fill();
  g.fillStyle = grad(hz, H, ['#a77a63', '#43495a', '#1a222e']); g.fillRect(0, hz, W, H - hz);
  for (let i = 0; i < 260; i++) { const y = hz + (i / 260) ** 1.8 * (H - hz); g.fillStyle = `rgba(255,205,150,${.24 * (1 - i / 260)})`; g.fillRect(W * .57 + Math.sin(i * 12.9) * (20 + i * 1.3), y, 30 + (i * 37 % 90), 1.5); }
  g.fillStyle = '#17151a'; g.beginPath(); g.moveTo(W * .52, H); [[.55, .86], [.6, .83], [.63, .74], [.7, .72], [.76, .7], [.84, .73], [.9, .8], [1, .82], [1, 1]].forEach(([x, y]) => g.lineTo(W * x, H * y)); g.fill();
  g.beginPath(); [[.62, .5], [.65, .47], [.68, .5], [.7, .56], [.73, .5], [.8, .3], [.93, .22], [.88, .34], [.9, .44], [.84, .46], [.83, .55], [.79, .6], [.85, .68], [.95, .66], [.86, .73], [.7, .72], [.69, .62], [.66, .54], [.63, .54]].forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](W * x, H * y)); g.fill();
}
const P = (id, name, kind, x, z) => ({ id, name, kind, x, z });
const places = [P('baki', 'Bakı', 'capital', -2600, 1500), P('ramana', 'Ramana qalası', 'castle', 300, -500), P('merdekan', 'Mərdəkan', 'castle', 3300, -700), P('nardaran', 'Nardaran', 'castle', 900, -2300), P('suvelan', 'Şüvəlan', 'town', 4000, -300), P('masatga', 'Maştağa', 'town', 1500, -1500), P('suraxani', 'Suraxanı', 'town', 500, 700), P('buzovna', 'Buzovna', 'village', 2600, -1800), P('bilgeh', 'Bilgəh', 'village', 1700, -2500), P('hovsan', 'Hövsan', 'village', 1900, 1700), P('turkan', 'Türkan', 'village', 3400, 1200), P('bineqedi', 'Binəqədi', 'village', -2300, -900), P('qizqalasi', 'Qız qalası', 'landmark', -2450, 1760), P('atesgah', 'Atəşgah', 'landmark', 900, 800), P('sabayil', 'Sabayıl qəsri', 'landmark', -2700, 2300), P('yanardag', 'Yanardağ', 'landmark', -900, -1900)];
function mapImg() {
  const c = document.createElement('canvas'); c.width = 1536; c.height = 1024; const g = c.getContext('2d');
  g.fillStyle = '#35606f'; g.fillRect(0, 0, 1536, 1024);
  const pts = [[0, 200], [250, 210], [470, 190], [700, 130], [900, 130], [1080, 230], [1230, 330], [1400, 420], [1490, 560], [1420, 590], [1290, 580], [1200, 660], [1040, 790], [900, 760], [800, 700], [640, 690], [500, 700], [440, 790], [400, 960], [330, 1024], [0, 1024]];
  for (const [w, s] of [[60, '#4a7b85'], [26, '#6b979a'], [0, '#a59468']]) { g.beginPath(); pts.forEach((p, i) => g[i ? 'lineTo' : 'moveTo'](...p)); g.closePath(); if (w) { g.lineWidth = w; g.lineJoin = 'round'; g.strokeStyle = s; g.stroke(); } else { g.fillStyle = s; g.fill(); } }
  g.save(); g.clip(); for (let i = 0; i < 900; i++) { const x = (i * 733) % 1536, y = (i * 397) % 1024; g.fillStyle = ['#8d8456', '#b7a67b', '#7c7a4c', '#c2b189'][i % 4] + '66'; g.beginPath(); g.ellipse(x, y, 12 + i % 40, 8 + i % 23, i, 0, 7); g.fill(); } g.restore();
  return c;
}
const image = mapImg(), log = [];
const info = () => ({ image, bounds: { minX: -5200, maxX: 5200, minZ: -3466, maxZ: 3466 }, places, player: { x: -900, z: 300, heading: .9 } });
const ui = createUI(document.getElementById('ui'), {
  onStart: m => { log.push('start ' + m); ui.showGame(); }, onResume: () => { log.push('resume'); ui.showGame(); }, onQuit: () => { log.push('quit'); ui.showMenu(); },
  onSettings: s => log.push('settings ' + JSON.stringify(s)), onUiSound: n => log.push('snd ' + n), onFastTravel: id => { log.push('travel ' + id); ui.hideMap(); }, onMapClose: () => { log.push('mapclose'); ui.hideMap(); }, onResetFires: () => log.push('reset'),
});
let fake = {}, t0 = performance.now(), live = q.get('live') !== '0', cost = 0, n = 0;
const base = () => { const t = live ? (performance.now() - t0) / 1000 : 1; return { speed: 148 + 30 * Math.sin(t * .7), altitude: 320 + 90 * Math.sin(t * .3), stamina: .72 + .2 * Math.sin(t), fire: .55 + .3 * Math.sin(t * .6), health: 1, heading: 1.15 + .25 * Math.sin(t * .4), mode: 'fly', burned: 12, fps: 60, hint: null, aim: { x: .53, y: .46 }, charge: 0, markers: places.slice(0, 8).map(p => ({ name: p.name, bearing: Math.atan2(p.x + 900, -(p.z - 300)), dist: Math.hypot(p.x + 900, p.z - 300) })) }; };
(function loop() { requestAnimationFrame(loop); const h = { ...base(), ...fake }, a = performance.now(); ui.updateHUD(h); cost += performance.now() - a; n++; })();
const start = f => () => { ui.setTestMode(false); ui.showGame(); fake = f; };
const steps = {
  loading: () => { ui.showLoading(); ui.setLoading(.58, 'Şəhərlər qurulur'); }, menu: () => ui.showMenu(),
  hud: start({}), fight: () => { start({ charge: .7, health: .4, hint: '[E] yerə en', stamina: .3 })(); ui.setTestMode(true); ui.setSettings({ showFps: true }); },
  calm: start({ speed: 90, altitude: 200, stamina: 1, fire: 1, heading: 1 }), ground: start({ mode: 'ground', speed: 6, hint: '[E] havaya qalx', aim: null }),
  place: () => { start({})(); ui.place('Mərdəkan', 'Xəzər sahilində qala'); }, toast: () => { start({})(); ui.toast('Günün vaxtı: gecə'); },
  pause: () => ui.showPause(), map: () => ui.showMap(info()),
};
const bar = document.getElementById('bar'); if (q.get('bar') === '0') bar.style.display = 'none';
Object.keys(steps).forEach((k, i) => { const b = document.createElement('button'); b.textContent = `F${i + 1} ${k}`; b.onclick = steps[k]; bar.append(b); addEventListener('keydown', e => { if (e.code === `F${i + 1}`) { e.preventDefault(); steps[k](); } }); });
// what a game does with its own keys
addEventListener('keydown', e => { log.push('game:' + e.code); if (ui.state !== 'game') return; if (e.code === 'Escape') ui.showPause(); if (e.code === 'KeyM') ui.showMap(info()); });
scene(q.get('bg')); addEventListener('resize', () => scene(q.get('bg')));
window.dev = { ui, steps, log, scene, get cost() { return cost / n; } };
steps[q.get('s') || 'loading']();
