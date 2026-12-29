import './fonts.css';
import './ui.css';
import { WORDMARK_W, WORDMARK_H, WORDMARK_PATH } from './wordmark.js';
import { el, keyText } from './dom.js';
import { createHud } from './hud.js';
import { createMap } from './map.js';

const DEFAULTS = { quality: 'high', master: .8, music: .7, sfx: .9, sensitivity: 1, invertY: false, fov: 70, shake: true, showFps: false, time: 'evening' };

const TIPS = [
  'Sağ düyməni nə qədər çox saxlasan, od kürəsi bir o qədər güclü olar.',
  'C ilə şığı, Space ilə yenidən yüksəl.',
  'Space düyməsinə iki dəfə bas: əjdaha qanadlarını qaldırıb bir zərbə ilə irəli atılır.',
  'Shift sürəti artırır, amma dözümü tükədir.',
  'S düyməsini saxla: əjdaha yavaşıyıb havada asılı qalar.',
  'M ilə xəritəni aç, istədiyin yeri seç və ora uç.',
  'H göstəriciləri gizlədir, bütün mənzərə sənə qalır.',
  'T ilə günün vaxtını dəyiş. Od gecə daha uzaqdan görünür.',
  'Abşeronda iki külək əsir: şimaldan Xəzri, cənubdan Gilavar.',
];

const ONOFF = [[true, 'Açıq'], [false, 'Bağlı']];
const pct = v => `${Math.round(v * 100)}%`;
const FIELDS = [
  ['Görüntü', 'quality', 'Keyfiyyət', [['low', 'Aşağı'], ['medium', 'Orta'], ['high', 'Yüksək'], ['ultra', 'Ən yüksək']]],
  ['', 'fov', 'Baxış bucağı', { min: 55, max: 100, step: 1, show: v => `${Math.round(v)}°` }],
  ['', 'time', 'Günün vaxtı', [['morning', 'Səhər'], ['noon', 'Günorta'], ['evening', 'Axşam'], ['night', 'Gecə']]],
  ['', 'shake', 'Kamera titrəməsi', ONOFF],
  ['', 'showFps', 'Kadr sayğacı', ONOFF],
  ['Səs', 'master', 'Ümumi səs', { min: 0, max: 1, step: .05, show: pct }],
  ['', 'music', 'Musiqi', { min: 0, max: 1, step: .05, show: pct }],
  ['', 'sfx', 'Effektlər', { min: 0, max: 1, step: .05, show: pct }],
  ['Siçan', 'sensitivity', 'Həssaslıq', { min: .2, max: 3, step: .1, show: v => v.toFixed(1).replace('.', ',') }],
  ['', 'invertY', 'Yuxarı-aşağı tərsinə', ONOFF],
];

const KEYS = [
  ['Uçuş', '[Siçan]', 'Baxmaq və istiqamət vermək'],
  ['', '[W]', 'Sürətlənmək'],
  ['', '[S]', 'Yavaşımaq, havada qalmaq'],
  ['', '[A][D]', 'Sola və sağa yatmaq'],
  ['', '[Space]', 'Havalanmaq, yüksəlmək'],
  ['', '[Space] ×2', 'Güclü qanad zərbəsi'],
  ['', '[C]', 'Şığımaq'],
  ['', '[Shift]', 'Tam sürət'],
  ['', '[E]', 'Yerə enmək, havaya qalxmaq'],
  ['Od', '[Sol düymə]', 'Od püskürmək (basıb saxla)'],
  ['', '[Sağ düymə]', 'Od kürəsi (saxla, sonra burax)'],
  ['', '[R]', 'Nərə çəkmək'],
  ['Digər', '[V]', 'Kameranı dəyişmək'],
  ['', '[M]', 'Xəritə'],
  ['', '[H]', 'Göstəriciləri gizlətmək'],
  ['', '[T]', 'Günün vaxtını dəyişmək'],
  ['', '[Esc]', 'Fasilə'],
];

export function createUI(root, handlers = {}) {
  const call = (n, ...a) => handlers[n]?.(...a);
  const sound = n => call('onUiSound', n);
  let state = 'loading', changed = 0, settings = { ...DEFAULTS }, view = null, cur = null, back = null, loadP = 0, tipTimer = 0, tipN = Math.floor(Math.random() * TIPS.length), backing = [];

  root.classList.add('odr'); root.lang = 'az';

  // ---- loading and wordmark
  const mark = () => { const d = el('div'); d.innerHTML = `<svg viewBox="0 0 ${WORDMARK_W} ${WORDMARK_H}" aria-hidden="true"><path d="${WORDMARK_PATH}"/></svg>`; return d.firstChild; };
  const ghost = el('div', 'o-ghost', mark()), fillIn = el('div', '', mark()), fill = el('div', 'o-fill', fillIn);
  const brand = el('div', 'o-layer o-brand', ghost, fill, el('p', 'o-sub', 'Abşeron əjdahası'));
  brand.setAttribute('role', 'img'); brand.setAttribute('aria-label', 'Odər, Abşeron əjdahası');
  const tip = el('p', 'o-tip'), stage = el('p', 'o-stage'), load = el('div', 'o-layer o-load', tip, stage);

  // ---- menus
  const item = (label, act, { sub, gap, snd = 'click' } = {}) => {
    const b = el('button', `o-item cut${gap ? ' gap' : ''}${sub ? ' two' : ''}`, label);
    if (sub) b.append(el('small', '', sub));
    b._act = () => { if (snd) sound(snd); act(); };
    b.addEventListener('click', () => { focus(b, true); b._act(); });
    return b;
  };
  const list = (title, ...items) => { const v = el('div', 'o-view', ...(title ? [el('h2', '', title)] : []), ...items); v._items = items; return v; };
  const goBack = () => { sound('back'); back?.(); };
  const ret = () => item('Geri', goBack, { gap: true, snd: null });
  const V = {
    main: list('', item('Oyuna başla', () => open('start', 'main')), item('Ayarlar', () => open('settings', 'main'), { snd: 'open' }), item('İdarəetmə', () => open('controls', 'main'), { snd: 'open' })),
    start: list('', item('Abşeron', () => start('abseron'), { sub: 'Açıq dünya: şəhərlər, qalalar, kəndlər və dəniz', snd: 'start' }), item('Sınaq meydanı', () => start('test'), { sub: 'Yandırmaq üçün kiçik bir şəhər', snd: 'start' }), ret()),
    pause: list('Fasilə', item('Davam et', resume, { snd: 'back' }), item('Ayarlar', () => open('settings', 'pause'), { snd: 'open' }), item('İdarəetmə', () => open('controls', 'pause'), { snd: 'open' }),
      item('Yanğınları sıfırla', () => { call('onResetFires'); toast('Yanğınlar söndürüldü'); }), item('Baş menyu', quit, { gap: true, snd: 'back' })),
  };
  const menu = el('div', 'o-layer o-menu', V.main, V.start, V.pause);

  // ---- settings
  const rows = FIELDS.map(([group, key, label, spec]) => {
    const row = el('div', `o-row cut${group ? ' first' : ''}`, el('b', '', group), el('span', '', label));
    row.tabIndex = -1; row._key = key;
    if (Array.isArray(spec)) {
      const bs = spec.map(([v, t]) => { const b = el('button', '', t); b.tabIndex = -1; b.setAttribute('role', 'radio'); b.addEventListener('click', () => { focus(row, true); set(key, v); }); return b; });
      const seg = el('div', 'o-seg', ...bs); seg.setAttribute('role', 'radiogroup'); seg.setAttribute('aria-label', label); row.append(seg);
      row._paint = v => bs.forEach((b, i) => b.setAttribute('aria-checked', String(spec[i][0] === v)));
      row._step = (d, loop) => { const n = spec.length, i = spec.findIndex(s => s[0] === settings[key]) + d, j = loop ? (i + n) % n : Math.min(n - 1, Math.max(0, i)); set(key, spec[j][0]); };
    } else {
      const { min, max, step, show } = spec, num = el('span', 'o-num'), sl = el('div', 'o-slide', el('i'), el('u'));
      row.setAttribute('role', 'slider'); row.setAttribute('aria-label', label); row.setAttribute('aria-valuemin', min); row.setAttribute('aria-valuemax', max);
      row.append(sl, num);
      row._paint = v => { sl.style.setProperty('--v', ((v - min) / (max - min)).toFixed(4)); num.textContent = show(v); row.setAttribute('aria-valuenow', v); row.setAttribute('aria-valuetext', show(v)); };
      const snap = v => +Math.min(max, Math.max(min, Math.round(v / step) * step)).toFixed(3);
      row._step = (d, loop) => { if (!loop) set(key, snap(settings[key] + d * step)); };
      row._end = hi => set(key, hi ? max : min);
      let box = null;
      const at = e => set(key, snap(min + (max - min) * Math.min(1, Math.max(0, (e.clientX - box.left) / box.width))), true);
      sl.addEventListener('pointerdown', e => { if (e.button) return; focus(row, true); box = sl.getBoundingClientRect(); sl.setPointerCapture(e.pointerId); at(e); });
      sl.addEventListener('pointermove', e => { if (box) at(e); });
      const end = () => { if (box) { box = null; sound('click'); } };
      sl.addEventListener('pointerup', end); sl.addEventListener('pointercancel', end);
    }
    return row;
  });
  const setBack = ret(), keyBack = ret();
  V.settings = el('div', 'o-layer o-panel', el('h2', '', 'Ayarlar'), el('div', 'o-rows', ...rows), setBack); V.settings._items = [...rows, setBack];
  V.controls = el('div', 'o-layer o-panel', el('h2', '', 'İdarəetmə'), el('div', 'o-rows o-keys', ...KEYS.map(([g, k, t]) => el('div', `o-row${g ? ' first' : ''}`, el('b', '', g), el('span', '', ...keyText(k)), t))), keyBack); V.controls._items = [keyBack];

  function set(key, v, quiet) {
    if (settings[key] === v) return;
    settings = { ...settings, [key]: v }; paint(); if (!quiet) sound('click');
    call('onSettings', { ...settings });
  }
  function paint() { for (const r of rows) r._paint(settings[r._key]); hud.setFps(!!settings.showFps); }

  // ---- hud, map, toast
  const hud = createHud();
  const map = createMap({ sound, onClose: closeMap, onTravel: id => { call('onFastTravel', id); if (state === 'map') enter('game'); } });
  const toastS = el('span'), toastE = el('div', 'o-toast', toastS); toastE.setAttribute('role', 'status');
  function toast(text) {
    toastS.textContent = text; toastE.getAnimations().forEach(a => a.cancel());
    toastE.animate([{ opacity: 0, transform: 'translateY(-8px)' }, { opacity: 1, transform: 'none', offset: .07 }, { opacity: 1, transform: 'none', offset: .88 }, { opacity: 0, transform: 'none' }], { duration: 2800 });
  }

  root.replaceChildren(hud.layer, menu, V.settings, V.controls, map.layer, load, brand, toastE);

  // ---- state
  const on = (e, v) => e.classList.toggle('on', v);
  function show(name, first) {
    view = name;
    for (const k in V) on(V[k], k === name);
    on(menu, name === 'main' || name === 'start' || name === 'pause');
    on(brand, state === 'loading' || name === 'main' || name === 'start');
    cur?.classList.remove('sel'); cur = null;
    if (name) focus(first || V[name]._items[0]); else if (root.contains(document.activeElement)) document.activeElement.blur();
  }
  function open(name, from) { const was = cur; backing.push([from, was]); back = () => { const [f, w] = backing.pop(); back = backing.length ? back : null; show(f, w); }; show(name); }
  function enter(s) {
    if (state === 'map' && s !== 'map') map.close();
    state = s; changed = performance.now(); root.dataset.state = s; backing = []; back = null;
    on(load, s === 'loading'); on(hud.layer, s === 'game'); on(map.layer, s === 'map');
    clearInterval(tipTimer);
    if (s === 'loading') { const next = () => { tip.textContent = TIPS[tipN++ % TIPS.length]; }; next(); tipTimer = setInterval(() => { tip.animate([{ opacity: 1 }, { opacity: 0 }], 250).onfinish = () => { next(); tip.animate([{ opacity: 0 }, { opacity: 1 }], 350); }; }, 6500); }
    if (s === 'menu') progress(1);
    show(s === 'menu' ? 'main' : s === 'pause' ? 'pause' : null);
  }
  function progress(p) { loadP = Math.max(0, Math.min(1, p || 0)); fill.style.transform = `translateX(${(loadP - 1) * 100}%)`; fillIn.style.transform = `translateX(${(1 - loadP) * 100}%)`; }
  // The game normally answers a handler by calling showGame()/showMenu()/hideMap(); if it does not, the UI moves on by itself.
  function start(mode) { hud.setTest(mode === 'test'); call('onStart', mode); }
  function resume() { call('onResume'); if (state === 'pause') enter('game'); }
  function quit() { call('onQuit'); if (state === 'pause') enter('menu'); }
  function closeMap() { sound('back'); call('onMapClose'); if (state === 'map') enter('game'); }

  // ---- input
  function focus(b, silent = true) {
    if (!b || b === cur) return;
    cur?.classList.remove('sel'); cur = b; b.classList.add('sel'); b.focus({ preventScroll: true }); if (!silent) sound('hover');
  }
  menu.addEventListener('pointermove', hover); V.settings.addEventListener('pointermove', hover); V.controls.addEventListener('pointermove', hover);
  function hover(e) { if (e.buttons || (!e.movementX && !e.movementY)) return; const t = e.target.closest?.('.cut'); if (t && t !== cur && view && V[view]._items.includes(t)) focus(t, false); }

  const NAV = new Set(['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Tab', 'Enter', 'NumpadEnter', 'Space', 'Escape', 'Home', 'End']);
  addEventListener('keydown', e => {
    if (state === 'game' || state === 'loading' || e.ctrlKey || e.altKey || e.metaKey || /^F\d/.test(e.code)) return;
    if (e.timeStamp < changed) return;              // the same press that opened this screen
    e.stopImmediatePropagation();                   // game keys stay silent under a menu
    if (state === 'map') { e.preventDefault(); map.key(e); return; }
    if (!NAV.has(e.code)) return;
    e.preventDefault();
    const items = V[view]._items, i = items.indexOf(cur), c = e.code;
    if (c === 'ArrowDown' || c === 'ArrowUp' || c === 'Tab') focus(items[(i + (c === 'ArrowUp' || e.shiftKey ? -1 : 1) + items.length) % items.length], false);
    else if (c === 'ArrowLeft' || c === 'ArrowRight') cur?._step?.(c === 'ArrowRight' ? 1 : -1, false);
    else if (c === 'Home' || c === 'End') { if (cur?._end) cur._end(c === 'End'); }
    else if (e.repeat) return;
    else if (c === 'Escape') { if (back) goBack(); else if (state === 'pause') { sound('back'); resume(); } }
    else if (cur?._act) cur._act(); else cur?._step?.(1, true);
  }, true);
  // presses on a menu must not reach the game; releases do, so held buttons never stick
  for (const t of ['pointerdown', 'mousedown', 'click', 'wheel', 'contextmenu']) root.addEventListener(t, e => { if (state !== 'game') { e.stopPropagation(); if (t === 'contextmenu' || (t === 'mousedown' && !e.target.closest('button'))) e.preventDefault(); } }, { passive: false });
  const resize = () => { hud.resize(); if (state === 'map') map.resize(); };
  addEventListener('resize', resize); resize();
  document.fonts?.load("20px 'Oder Yonma'").then(() => map.redraw(), () => {}); document.fonts?.load("500 20px 'Oder Fira'").then(() => map.redraw(), () => {});
  paint(); enter('loading');

  return {
    showLoading() { progress(0); enter('loading'); },
    setLoading(p, text) { progress(p); stage.textContent = `${text || 'Yüklənir'}, ${Math.round(loadP * 100)}%`; },
    showMenu() { enter('menu'); },
    showGame() { if (state !== 'game') enter('game'); },
    showPause() { if (state !== 'pause') enter('pause'); },
    showMap(info) { map.open(info); enter('map'); sound('open'); },
    hideMap() { if (state === 'map') enter('game'); },
    updateHUD(h) { if (state === 'game') hud.update(h); },
    toast,
    place: hud.place,
    setSettings(s) { settings = { ...settings, ...s }; paint(); },
    setHudVisible: hud.setVisible,   // for the H key
    setTestMode: hud.setTest,        // shows the burned count; set automatically from the menu
    get state() { return state; },
  };
}
