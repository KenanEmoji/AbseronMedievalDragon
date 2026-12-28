// Full-screen map. Drawn on one canvas, only when something changed.
import { el, keyText } from './dom.js';

const RANK = { capital: 0, castle: 1, town: 2, landmark: 3, village: 4 };
const KIND = { capital: 'Paytaxt', castle: 'Qala', town: 'Şəhər', village: 'Kənd', landmark: 'Abidə' };
const STONE = '#f1ede2', SOOT = '#131211', EMBER = '#ff7433';
const FACE = "'Oder Fira','Segoe UI',sans-serif", HEWN = "'Oder Yonma','Oder Fira',sans-serif";
const DIRS = ['şimalda', 'şimal-şərqdə', 'şərqdə', 'cənub-şərqdə', 'cənubda', 'cənub-qərbdə', 'qərbdə', 'şimal-qərbdə'];

function shape(g, kind, r) { // centred at 0,0
  g.beginPath();
  const poly = p => { p.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](x * r, y * r)); g.closePath(); };
  if (kind === 'capital') { poly([[-.55, -1.2], [.55, -1.2], [.9, -.5], [.9, .5], [.55, 1.2], [-.55, 1.2], [-.9, .5], [-.9, -.5]]); poly([[0, .8], [.2, 0], [0, -.8], [-.2, 0]]); }
  else if (kind === 'castle') poly([[-.9, -1], [-.45, -1], [-.45, -.55], [-.22, -.55], [-.22, -1], [.22, -1], [.22, -.55], [.45, -.55], [.45, -1], [.9, -1], [.9, 1], [-.9, 1]]);
  else if (kind === 'town') poly([[0, -.95], [.8, 0], [0, .95], [-.8, 0]]);
  else if (kind === 'village') poly([[0, -.6], [.5, 0], [0, .6], [-.5, 0]]);
  else poly([[0, -1.1], [.32, 0], [0, 1.1], [-.32, 0]]);
}

export function createMap({ onTravel, onClose, sound }) {
  const cv = el('canvas'); cv.tabIndex = -1;
  const g = cv.getContext('2d');
  const goName = el('p'), goInfo = el('p'), yes = el('button', '', 'Buraya uç'), no = el('button', '', 'Ləğv et');
  const go = el('div', 'o-go', goName, goInfo, yes, no);
  const legend = el('p', 'o-legend');
  const layer = el('div', 'o-layer o-map', cv, el('h2', '', 'Xəritə'), legend, el('p', 'o-mhelp', ...keyText('[Təkər] yaxınlaşdır [Sol düymə] yer seç [M] bağla')), go);
  let info = null, W = 1, H = 1, u = 1, dpr = 1, S = 1, fit = 1, cx = 0, cz = 0, hot = null, pick = null, raf = 0, drag = null, sea = SOOT, img = null;

  const sx = x => W / 2 + (x - cx) * S, sy = z => H / 2 + (z - cz) * S;
  const ask = () => { if (!raf) raf = requestAnimationFrame(draw); };

  function clamp() {
    const b = info.bounds, hw = W / 2 / S, hh = H / 2 / S, m = 60 * u / S;
    const c = (v, lo, hi, half) => hi - lo + 2 * m <= half * 2 ? (lo + hi) / 2 : Math.min(hi + m - half, Math.max(lo - m + half, v));
    cx = c(cx, b.minX, b.maxX, hw); cz = c(cz, b.minZ, b.maxZ, hh);
  }
  function resize() {
    W = innerWidth; H = innerHeight; u = Math.max(.7, Math.min(W / 1920, H / 1080)); dpr = Math.min(devicePixelRatio || 1, 2);
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    if (!info) return;
    const b = info.bounds, old = fit;
    fit = Math.min(W * .94 / (b.maxX - b.minX), (H - 230 * u) / (b.maxZ - b.minZ));
    S *= fit / old; clamp(); placeGo(); ask();
  }
  // Softens the edges of the picture into the surrounding water, once per open.
  function prepare(src) {
    const c = document.createElement('canvas'), k = Math.min(1, 2048 / Math.max(src.width, src.height));
    c.width = Math.round(src.width * k); c.height = Math.round(src.height * k);
    const q = c.getContext('2d'); q.drawImage(src, 0, 0, c.width, c.height);
    try {
      const m = 3; let r = 0, gg = 0, b = 0;
      for (const [x, y] of [[m, m], [c.width - m, m], [c.width - m, c.height - m]]) { const d = q.getImageData(x, y, 1, 1).data; r += d[0] / 3; gg += d[1] / 3; b += d[2] / 3; }
      const l = Math.min(1, 135 / Math.max(1, r * .3 + gg * .59 + b * .11));
      sea = `rgb(${r * l | 0},${gg * l | 0},${b * l | 0})`;
    } catch { sea = '#1c2a31'; }
    q.globalCompositeOperation = 'destination-out';
    const e = Math.round(Math.min(c.width, c.height) * .07);
    for (const [x0, y0, x1, y1, x, y, w, h] of [[0, 0, e, 0, 0, 0, e, c.height], [c.width, 0, c.width - e, 0, c.width - e, 0, e, c.height], [0, 0, 0, e, 0, 0, c.width, e], [0, c.height, 0, c.height - e, 0, c.height - e, c.width, e]]) {
      const f = q.createLinearGradient(x0, y0, x1, y1); f.addColorStop(0, '#000'); f.addColorStop(1, 'transparent'); q.fillStyle = f; q.fillRect(x, y, w, h);
    }
    img = c;
  }
  function draw() {
    raf = 0; if (!info) return;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = sea; g.fillRect(0, 0, W, H);
    const b = info.bounds;
    g.imageSmoothingQuality = 'high';
    g.drawImage(img, sx(b.minX), sy(b.minZ), (b.maxX - b.minX) * S, (b.maxZ - b.minZ) * S);
    g.fillStyle = 'rgba(16,15,16,.2)'; g.fillRect(0, 0, W, H);
    for (const [y0, y1] of [[0, 170 * u], [H, H - 150 * u]]) { const f = g.createLinearGradient(0, y0, 0, y1); f.addColorStop(0, 'rgba(16,15,16,.72)'); f.addColorStop(1, 'rgba(16,15,16,0)'); g.fillStyle = f; g.fillRect(0, Math.min(y0, y1), W, Math.abs(y1 - y0)); }

    const zoom = S / fit, boxes = [], labels = [];
    const list = [...info.places].sort((a, c) => (c === pick) - (a === pick) || (c === hot) - (a === hot) || (RANK[a.kind] ?? 3) - (RANK[c.kind] ?? 3));
    g.lineJoin = 'round';
    for (const p of list) { const r = size(p); boxes.push([sx(p.x) - r, sy(p.z) - r, sx(p.x) + r, sy(p.z) + r, p]); }
    const pl = info.player;
    if (pl) boxes.push([sx(pl.x) - 16 * u, sy(pl.z) - 16 * u, sx(pl.x) + 16 * u, sy(pl.z) + 16 * u, null]);
    for (const p of list) {
      const big = p.kind === 'capital', on = p === hot || p === pick, X = sx(p.x), Y = sy(p.z), r = size(p);
      if (X < -200 || Y < -60 || X > W + 200 || Y > H + 60) continue;
      const fs = (big ? 42 : p.kind === 'castle' ? 26 : p.kind === 'town' ? 25 : 22) * u * (big ? 1 : Math.min(1.2, 1 + (zoom - 1) * .06));
      const font = big ? `${fs}px ${HEWN}` : `500 ${fs}px ${FACE}`;
      g.font = font; const w = g.measureText(p.name).width, h = fs * .84, gap = r + 7 * u;
      // try right, left, below, above; drop the label if nothing is free (zooming in brings it back)
      const spots = [[X + gap, Y - h / 2], [X - gap - w, Y - h / 2], [X - w / 2, Y + gap], [X - w / 2, Y - gap - h]];
      let at = spots.find(([x, y]) => !boxes.some(q => q[4] !== p && x < q[2] + 3 && x + w > q[0] - 3 && y < q[3] + 1 && y + h > q[1] - 1) && x > 0 && x + w < W);
      if (!at && on) at = spots[0];
      if (at) { boxes.push([at[0], at[1], at[0] + w, at[1] + h, p]); labels.push([p, font, at[0], at[1] + h * .88, on, fs]); }
    }
    for (const p of [...list].reverse()) {
      const X = sx(p.x), Y = sy(p.z); if (X < -40 || Y < -40 || X > W + 40 || Y > H + 40) continue;
      g.save(); g.translate(X, Y); shape(g, p.kind, size(p) * (p === hot || p === pick ? 1.25 : 1));
      g.lineWidth = 5 * u; g.strokeStyle = 'rgba(16,15,16,.85)'; g.stroke(); g.fillStyle = p === hot || p === pick ? '#fff' : STONE; g.fill('evenodd'); g.restore();
    }
    for (const [p, font, x, y, on, fs] of labels) {
      g.font = font; g.lineWidth = Math.max(3, fs * .2); g.strokeStyle = 'rgba(16,15,16,.8)'; g.strokeText(p.name, x, y); g.fillStyle = on ? '#fff' : STONE; g.fillText(p.name, x, y);
      if (on) g.fillRect(x, y + 5 * u, g.measureText(p.name).width, 2 * u);
    }
    if (pl) {
      g.save(); g.translate(sx(pl.x), sy(pl.z)); g.rotate(pl.heading || 0); const r = 19 * u;
      g.beginPath(); g.moveTo(0, -r * 1.15); g.lineTo(r * .72, r * .85); g.lineTo(0, r * .42); g.lineTo(-r * .72, r * .85); g.closePath();
      g.lineWidth = 6 * u; g.strokeStyle = SOOT; g.stroke(); g.fillStyle = EMBER; g.fill(); g.restore();
    }
  }
  const size = p => ({ capital: 17, castle: 12, town: 11, landmark: 13, village: 10 }[p.kind] || 10) * u;
  function hit(x, y) {
    let best = null, bd = 26 * u;
    for (const p of info.places) { const d = Math.hypot(sx(p.x) - x, sy(p.z) - y); if (d < bd) { bd = d; best = p; } }
    return best;
  }
  function placeGo() {
    if (!pick) return;
    const w = 340 * u, h = 220 * u, X = sx(pick.x), Y = sy(pick.z);
    let x = X + 40 * u; if (x + w > W - 30 * u) x = X - 40 * u - w;
    go.style.transform = `translate(${Math.round(Math.max(20, x))}px,${Math.round(Math.min(H - h - 30 * u, Math.max(30 * u, Y - 60 * u)))}px)`;
  }
  let sel = null;
  const focus = b => { if (sel !== b) { sel?.classList.remove('sel'); sel = b; b?.classList.add('sel'); } };
  function choose(p) {
    pick = p; go.classList.toggle('on', !!p);
    if (p) {
      goName.textContent = p.name;
      const pl = info.player, k = KIND[p.kind] || 'Yer';
      if (pl) {
        const dx = p.x - pl.x, dz = p.z - pl.z, d = Math.hypot(dx, dz), i = Math.round(Math.atan2(dx, -dz) / (Math.PI / 4) + 8) % 8;
        goInfo.textContent = d < 150 ? `${k}, buradasan` : `${k}, ${d < 950 ? Math.round(d / 50) * 50 + ' m' : (d / 1000).toFixed(1).replace('.', ',') + ' km'} ${DIRS[i]}`;
      } else goInfo.textContent = k;
      // centre the place only if it is out of comfortable view
      const X = sx(p.x), Y = sy(p.z); if (X < 60 || Y < 90 * u || X > W - 60 || Y > H - 90 * u) { cx = p.x; cz = p.z; clamp(); }
      focus(yes); placeGo(); sound('click');
    }
    ask();
  }
  function zoomAt(f, x, y) {
    const n = Math.min(fit * 9, Math.max(fit, S * f)); if (n === S) return;
    const wx = cx + (x - W / 2) / S, wz = cz + (y - H / 2) / S;
    S = n; cx = wx - (x - W / 2) / S; cz = wz - (y - H / 2) / S; clamp(); placeGo(); ask();
  }
  const travel = () => { const p = pick; if (p) { sound('start'); choose(null); onTravel(p.id); } };

  cv.addEventListener('wheel', e => { e.preventDefault(); zoomAt(Math.exp(-Math.max(-120, Math.min(120, e.deltaY * (e.deltaMode ? 30 : 1))) * .0022), e.clientX, e.clientY); }, { passive: false });
  cv.addEventListener('pointerdown', e => { if (e.button) return; drag = { x: e.clientX, y: e.clientY, cx, cz, moved: false }; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener('pointermove', e => {
    if (!info) return;
    if (drag) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!drag.moved && Math.hypot(dx, dy) > 5) { drag.moved = true; cv.classList.add('drag'); }
      if (drag.moved) { cx = drag.cx - dx / S; cz = drag.cz - dy / S; clamp(); placeGo(); ask(); }
      return;
    }
    const p = hit(e.clientX, e.clientY);
    if (p !== hot) { hot = p; cv.classList.toggle('hit', !!p); if (p) sound('hover'); ask(); }
  });
  const up = e => { if (!drag) return; const m = drag.moved; drag = null; cv.classList.remove('drag'); if (!m && e.type === 'pointerup') { const p = hit(e.clientX, e.clientY); if (p) choose(p); else if (pick) { sound('back'); choose(null); } } };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  for (const b of [yes, no]) b.addEventListener('pointermove', () => { if (sel !== b) { focus(b); sound('hover'); } });
  yes.addEventListener('click', travel);
  no.addEventListener('click', () => { sound('back'); choose(null); });

  return {
    layer, resize, redraw: ask,
    open(mi) {
      info = mi; prepare(mi.image); hot = pick = null; go.classList.remove('on'); fit = S = 1;
      const b = mi.bounds; cx = (b.minX + b.maxX) / 2; cz = (b.minZ + b.maxZ) / 2; resize();
      const kinds = Object.keys(RANK).filter(k => mi.places.some(p => p.kind === k));
      legend.replaceChildren(...kinds.map(k => {
        const c = el('canvas'); c.width = c.height = Math.round(26 * u * dpr); const q = c.getContext('2d'); q.scale(u * dpr, u * dpr); q.translate(13, 13); shape(q, k, 9.5); q.fillStyle = STONE; q.fill('evenodd');
        return el('span', '', c, KIND[k]);
      }));
    },
    close() { info = null; img = null; drag = null; },
    key(e) {
      const k = e.code;
      if (k === 'Escape' || k === 'KeyM') { if (e.repeat) return; if (pick && k === 'Escape') { sound('back'); choose(null); } else onClose(); return; }
      if (k === 'Enter' || k === 'NumpadEnter' || k === 'Space') { if (e.repeat) return; if (pick) sel === no ? (sound('back'), choose(null)) : travel(); else if (hot) choose(hot); return; }
      if (k === 'Equal' || k === 'NumpadAdd') return zoomAt(1.3, W / 2, H / 2);
      if (k === 'Minus' || k === 'NumpadSubtract') return zoomAt(1 / 1.3, W / 2, H / 2);
      const d = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[k]; if (!d) return;
      if (pick) { if (d[1]) { focus(sel === yes ? no : yes); sound('hover'); } return; }
      // walk to the nearest place in that direction
      const from = hot || info.player || { x: cx, z: cz }; let best = null, bs = Infinity;
      for (const p of info.places) { if (p === hot) continue; const x = p.x - from.x, z = p.z - from.z, a = x * d[0] + z * d[1], s = Math.abs(x * d[1]) + Math.abs(z * d[0]); if (a > 0 && a > s * .5 && a + s * 1.5 < bs) { bs = a + s * 1.5; best = p; } }
      if (best) { hot = best; const X = sx(hot.x), Y = sy(hot.z); if (X < 80 || Y < 80 || X > W - 80 || Y > H - 80) { cx = hot.x; cz = hot.z; clamp(); } sound('hover'); ask(); }
    },
  };
}
