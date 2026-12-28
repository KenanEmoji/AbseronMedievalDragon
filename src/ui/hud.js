// In-flight HUD. update() runs every frame: no layout reads, writes only when a shown value changed.
import { el, keyText } from './dom.js';

const TAU = Math.PI * 2, VIEW = Math.PI * 2 / 3, STRIP = 640; // 120 degrees across 640 units
const wrap = a => { a %= TAU; return a > Math.PI ? a - TAU : a < -Math.PI ? a + TAU : a; };
const CARD = { 0: 'Şm', 90: 'Ş', 180: 'C', 270: 'Q' };
const km = m => m < 950 ? `${Math.max(10, Math.round(m / 10) * 10)} m` : `${(m / 1000).toFixed(m < 9950 ? 1 : 0).replace('.', ',')} km`;

export function createHud() {
  const strip = el('div', 'o-strip'), band = el('div', 'o-band', strip), near = el('div', 'o-near');
  for (let d = -180; d <= 540; d += 15) {
    const c = CARD[(d + 360) % 360], t = el(c ? 'em' : 'i', '', c || '');
    t.style.left = `calc(var(--u)*${(d / 120 * STRIP).toFixed(1)})`;
    strip.append(t);
  }
  const marks = Array.from({ length: 8 }, () => { const m = el('div', 'o-mk'); band.append(m); return { m, x: null, o: 0 }; });
  const comp = el('div', 'o-comp o-block', band, near);
  const bar = (cls, name) => { const u = el('u'), e = el('div', `o-bar o-block ${cls}`, el('i', '', u), el('span', '', name)); return { e, u, v: -1, ref: -1, t: 0 }; };
  const read = (cls, unit) => { const b = el('b'), s = el('span', '', unit), e = el('div', `o-read o-block ${cls}`, b, s); return { e, b, s, v: null, ref: 0, t: 0 }; };
  const spd = read('o-spd', 'km/saat'), alt = read('o-alt', 'm');
  const sta = bar('o-sta', 'Dözüm'), fir = bar('o-fir', 'Od'), hp = bar('o-hp', 'Can');
  hp.e.classList.add('gone');
  const hint = el('div', 'o-hint'); hint.style.opacity = 0;
  const hr = el('u'), hl = el('u');
  const ring = el('div', 'o-ring', el('s'), el('div', 'o-half', hr), el('div', 'o-half', hl));
  const aim = el('div', 'o-aim', ring, el('i'));
  const burnN = el('b'), burn = el('div', 'o-corner o-block o-none', 'Yanan tikili', burnN), fps = el('div', 'o-fps o-none');
  const placeH = el('h2'), placeP = el('p'), place = el('div', 'o-place', placeH, placeP);
  const layer = el('div', 'o-layer o-hud', el('div', 'o-shade t'), el('div', 'o-shade b'), comp, el('div', 'o-dash', spd.e, sta.e, fir.e, alt.e), hp.e, hint, burn, fps, place, aim);

  let W = 1, Hh = 1, u = 1, head = null, headRef = 0, headT = 0, nearKey = '', hintV = null, ax = null, ay = null, chg = -1, burned = null, burnT = 0, fpsV = null, fpsOn = false, test = false, textT = 0, now = 0;
  const idle = (e, on, cls = 'idle') => { if (e._i !== on) { e._i = on; e.classList.toggle(cls, on); } };

  function setBar(b, v, dir, keepFull) {
    v = Math.round((v < 0 ? 0 : v > 1 ? 1 : v || 0) * 400) / 400;
    if (v !== b.v) {
      const first = b.v < 0; b.v = v;
      b.u.style.transform = dir ? `translateX(${((v - 1) * 100 * dir).toFixed(2)}%)` : `scaleX(${v})`;
      b.t = first ? -1e9 : now;
    }
    // a full, untouched gauge says nothing: let it go
    idle(b.e, v >= .995 && now - b.t > 2500 && !keepFull, 'gone');
  }
  function setRead(r, v, slack, text, unit, tick) {
    if (Math.abs(v - r.ref) > slack) { r.ref = v; r.t = now; }
    if (tick && text !== r.v) { r.v = text; r.b.textContent = text; if (r.s.textContent !== unit) r.s.textContent = unit; }
    idle(r.e, now - r.t > 4000);
  }

  return {
    layer,
    resize() { W = innerWidth; Hh = innerHeight; u = Math.max(.7, Math.min(W / 1920, Hh / 1080)); head = ax = null; for (const m of marks) m.x = null; },
    setTest(on) { test = on; burned = null; },
    setFps(on) { fpsOn = on; fps.classList.toggle('o-none', !on); },
    setVisible(on) { layer.classList.toggle('off', !on); },
    place(name, sub) {
      placeH.textContent = name; placeP.textContent = sub || '';
      place.getAnimations().forEach(a => a.cancel());
      const t = 'translateY(0)';
      place.animate([{ opacity: 0, transform: 'translateY(12px)', easing: 'cubic-bezier(.2,.7,.2,1)' }, { opacity: 1, transform: t, offset: .15 }, { opacity: 1, transform: t, offset: .76, easing: 'ease-in' }, { opacity: 0, transform: t }], { duration: 4800 });
    },
    update(h) {
      now = performance.now();
      const tick = now - textT > 80; if (tick) textT = now;

      // compass
      const hd = ((h.heading || 0) % TAU + TAU) % TAU, k = STRIP * u / VIEW, x = Math.round(-hd * k * 2) / 2;
      if (x !== head) { head = x; strip.style.transform = `translate3d(${x}px,0,0)`; }
      if (Math.abs(wrap(hd - headRef)) > .06) { headRef = hd; headT = now; }
      idle(comp, now - headT > 5000);
      const ms = h.markers || []; let best = null, bd = .16;
      for (let i = 0; i < marks.length; i++) {
        const q = marks[i], m = ms[i]; let o = 0;
        if (m) {
          const d = wrap(m.bearing - hd), a = Math.abs(d);
          if (a < VIEW / 2) {
            o = m.dist < 1500 ? 1 : m.dist < 5000 ? .8 : .55;
            const mx = Math.round(d * k * 2) / 2;
            if (mx !== q.x) { q.x = mx; q.m.style.transform = `translate3d(${mx}px,0,0)`; }
            if (a < bd) { bd = a; best = m; }
          }
        }
        if (o !== q.o) { q.o = o; q.m.style.opacity = o; }
      }
      if (tick) {
        const key = best ? `${best.name}  ${km(best.dist)}` : '';
        if (key !== nearKey) { if (key) near.textContent = key; near.style.opacity = key ? 1 : 0; nearKey = key; }
      }

      // speed, altitude, gauges
      const s = Math.round(h.speed || 0), a = Math.max(0, Math.round(h.altitude || 0)), ground = h.mode === 'ground';
      setRead(spd, s, 9, String(s), 'km/saat', tick);
      setRead(alt, ground ? -99 : a, 14, ground ? 'Yerdə' : String(a), ground ? '' : 'm', tick);
      const c = h.charge > .01 ? Math.min(1, h.charge) : 0;
      setBar(sta, h.stamina ?? 1, -1, false); setBar(fir, h.fire ?? 1, 1, c > 0); setBar(hp, h.health ?? 1, 0, false);

      // aim point and charge ring
      const p = h.aim;
      if (p) {
        const px = Math.round(p.x * W * 2) / 2, py = Math.round(p.y * Hh * 2) / 2;
        if (px !== ax || py !== ay) { if (ax === null) aim.style.opacity = 1; ax = px; ay = py; aim.style.transform = `translate3d(${px}px,${py}px,0)`; }
      } else if (ax !== null) { ax = ay = null; aim.style.opacity = 0; }
      const cq = Math.round(c * 120);
      if (cq !== chg) {
        chg = cq; const deg = cq * 3;
        ring.style.opacity = cq ? 1 : 0;
        hr.style.transform = `rotate(${45 + Math.min(180, deg)}deg)`;
        hl.style.transform = `rotate(${45 + Math.max(0, deg - 180)}deg)`;
      }

      // words
      const ht = h.hint || '';
      if (ht !== hintV) { hintV = ht; if (ht) hint.replaceChildren(el('span', '', ...keyText(ht))); hint.style.opacity = ht ? 1 : 0; }
      const bn = test ? h.burned || 0 : -1;
      if (bn !== burned) { burned = bn; burnT = now; burn.classList.toggle('o-none', bn < 0); if (bn >= 0) burnN.textContent = bn; }
      if (bn >= 0) idle(burn, now - burnT > 5000);
      if (fpsOn && tick) { const f = Math.round(h.fps || 0); if (f !== fpsV) { fpsV = f; fps.textContent = `${f} kadr/san`; } }
    },
  };
}
