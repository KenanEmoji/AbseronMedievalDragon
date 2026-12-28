import { loadAsset } from '../core/assets.js';
import { SHOTS, UI, LOOPS, MUSIC, PRE } from './bank.js';

const VOICES = 26;          // one-shot voices; with 6 fires the total stays at 32 (ambience beds and music are extra)
const HRTF_VOICES = 3;
const FIRES = 6;
const MUSIC_GAIN = 0.85;     // music files sit at -16 LUFS
const STEP = 1 / 30;        // how often continuous parameters are refreshed
const SOUND_SPEED = 343;

const fin = (v, d = 0) => (Number.isFinite(v) ? v : d);
const sat = (v) => (v > 0 ? (v < 1 ? v : 1) : 0);       // NaN -> 0
const airCut = (d) => 19000 / (1 + d / 130) + 350;      // air and terrain eat the highs with distance

/** Smoothly driven AudioParam: skips tiny changes, never sees NaN, allocates nothing. */
class Knob {
  constructor(param, v, eps) { this.p = param; this.v = v; this.eps = eps; param.value = v; }
  to(v, t, tc) {
    if (!(Math.abs(v - this.v) > this.eps) && !(v === 0 && this.v !== 0)) return;   // also rejects NaN
    this.v = v; this.p.setTargetAtTime(v, t, tc);
  }
}

export function createAudio() {
  let ctx = null, dead = false, ready = false, unlocked = false, paused = false;
  const buf = new Map();
  const vol = { master: 0.9, music: 0.7, sfx: 0.9 };
  let master, sfxBus, uiBus, musicBus, musicLP, kMaster, kSfx, kUi, kMusic, kMusicLP;
  const voices = [], fires = [], beds = {};
  const lastVar = {}, lastAt = {};
  const cam = { x: 0, y: 0, z: 0 };
  let acc = 0, speedS = 0, altS = 0, breathOn = false, breathT = 0, clock = 0;
  let want = 'none', state = 'none';
  const deck = { menu: null, pair: null };


  function init() {
    if (ctx || dead) return;
    const AC = globalThis.AudioContext || globalThis.webkitAudioContext;
    if (!AC) { dead = true; return; }
    try { ctx = new AC({ latencyHint: 'interactive', sampleRate: 48000 }); }
    catch { try { ctx = new AC(); } catch { dead = true; return; } }

    // master -> limiter -> soft clip -> out
    master = ctx.createGain();
    const lim = ctx.createDynamicsCompressor();
    lim.threshold.value = -6; lim.knee.value = 6; lim.ratio.value = 16; lim.attack.value = 0.003; lim.release.value = 0.16;
    const trim = ctx.createGain(); trim.gain.value = 0.8;                   // takes back the compressor's automatic make-up gain
    const clip = ctx.createWaveShaper(), N = 2049, c = new Float32Array(N);
    for (let i = 0; i < N; i++) { const x = (i / (N - 1)) * 2 - 1, a = Math.abs(x); c[i] = Math.sign(x) * (a < 0.75 ? a : 0.75 + 0.22 * Math.tanh((a - 0.75) / 0.22)); }
    clip.curve = c;
    master.connect(lim).connect(trim).connect(clip).connect(ctx.destination);

    sfxBus = ctx.createGain(); uiBus = ctx.createGain(); musicBus = ctx.createGain();
    musicLP = ctx.createBiquadFilter(); musicLP.type = 'lowpass'; musicLP.Q.value = 0.5;
    sfxBus.connect(master); uiBus.connect(master); musicBus.connect(musicLP).connect(master);
    kMaster = new Knob(master.gain, 0, 1e-4); kSfx = new Knob(sfxBus.gain, 0, 1e-4); kUi = new Knob(uiBus.gain, 0, 1e-4);
    kMusic = new Knob(musicBus.gain, 0, 1e-4); kMusicLP = new Knob(musicLP.frequency, 20000, 1);
    applyVolumes(0.01);
    globalThis.document?.addEventListener('visibilitychange', () => {      // no stuck roar while the tab is in the background
      if (!unlocked) return;
      (document.hidden ? ctx.suspend() : ctx.resume()).catch(() => {});
    });

    for (let i = 0; i < VOICES; i++) {
      const gain = ctx.createGain(), lp = ctx.createBiquadFilter(), pan = ctx.createPanner();
      lp.type = 'lowpass'; lp.Q.value = 0.3; gain.gain.value = 0;
      pan.panningModel = i < HRTF_VOICES ? 'HRTF' : 'equalpower'; pan.distanceModel = 'inverse';
      pan.connect(sfxBus);
      voices.push({ gain, lp, pan, hrtf: i < HRTF_VOICES, src: null, env: null, end: 0, pr: 0, loud: 0 });
    }
  }

  function applyVolumes(tc = 0.05) {
    if (!ctx) return;
    const t = ctx.currentTime, s = Math.pow(vol.sfx, 1.5);
    kMaster.to(Math.pow(vol.master, 1.5), t, tc);
    kSfx.to(paused ? 0 : s, t, paused ? 0.06 : Math.max(tc, 0.12));
    kUi.to(s, t, tc);
    kMusic.to(Math.pow(vol.music, 1.5) * MUSIC_GAIN * (paused ? 0.5 : 1), t, Math.max(tc, paused ? 0.15 : 0.3));
    kMusicLP.to(paused ? 650 : 20000, t, paused ? 0.12 : 0.35);
  }

  // ---------------------------------------------------------------- loading
  // The codec leaves tiny differences between the two ends of a loop: blend the last 50 ms into the audio that precedes the loop start.
  function sealLoop(b, L) {
    const sr = b.sampleRate, a = Math.round(PRE * sr), e = Math.round((PRE + L) * sr), n = Math.round(0.05 * sr);
    if (e > b.length || n > a) return;
    for (let c = 0; c < b.numberOfChannels; c++) {
      const x = b.getChannelData(c);
      for (let k = 0; k <= n; k++) { const u = k / n; x[e - n + k] += (x[a - n + k] - x[e - n + k]) * u; }
    }
  }
  const load1 = async (name) => {
    try {
      const b = await ctx.decodeAudioData(await loadAsset(`audio/${name}.ogg`)), L = LOOPS[name] ?? MUSIC[name.slice(6)];
      if (L) sealLoop(b, L);
      buf.set(name, b);
    }
    catch (e) { console.warn('[audio] missing', name, e && e.message); }
  };
  async function load(onProgress) {
    const say = (v) => { try { onProgress && onProgress(v); } catch { /* the caller's problem */ } };
    init();
    if (dead) { say(1); return; }
    const list = [];
    for (const m of ['menu', 'explore', 'battle']) list.push([`music_${m}`, 14]);
    for (const l in LOOPS) list.push([l, 2]);
    for (const k in SHOTS) { if (SHOTS[k].n === 1) list.push([k, 1]); else for (let i = 1; i <= SHOTS[k].n; i++) list.push([`${k}_${i}`, 1]); }
    for (const u in UI) list.push([UI[u].file, 1]);
    let total = 0, done = 0, next = 0;
    for (const e of list) total += e[1];
    const worker = async () => { while (next < list.length) { const e = list[next++]; await load1(e[0]); done += e[1]; say(done / total); } };
    await Promise.all([worker(), worker(), worker()]);
    ready = true; say(1);
    startBeds(); applyMusic();
  }

  // ---------------------------------------------------------------- one-shots
  function pick(name, def) {
    if (def.n === 1) return buf.get(name);
    let i = 1 + Math.floor(Math.random() * def.n);
    if (i === lastVar[name]) i = 1 + (i % def.n);
    lastVar[name] = i;
    return buf.get(`${name}_${i}`) || buf.get(`${name}_1`);
  }
  function release(v) {
    if (!v.src) return;
    const s = v.src, e = v.env, t = ctx.currentTime;               // a stolen voice fades out in a few ms instead of clicking
    s.onended = () => { s.disconnect(); e.disconnect(); };
    e.gain.setTargetAtTime(0, t, 0.006); s.stop(t + 0.04); v.src = null;
  }
  function takeVoice(positional, hrtf, pr, loud, t) {
    let best = null, score = Infinity;
    for (let i = 0; i < VOICES; i++) {
      const v = voices[i];
      if (v.hrtf && !(positional && hrtf)) continue;
      if (!v.src || t >= v.end) { if (hrtf && !v.hrtf) { if (score > -1) { best = v; score = -1; } continue; } release(v); return v; }
      const s = v.pr + v.loud + (v.end - t) * 0.15;
      if (s < score) { score = s; best = v; }
    }
    if (score >= 0 && score > pr + loud + 0.5) return null;      // everything playing matters more
    if (best) release(best);
    return best;
  }
  function shot(b, def, bus, x, y, z, positional, volume, rate) {
    if (!b) return null;
    const t = ctx.currentTime;
    let g = def.gain * volume * (1 + (Math.random() - 0.5) * 0.16), dist = 0, delay = 0, loud = g;
    if (positional) {
      dist = Math.hypot(x - cam.x, y - cam.y, z - cam.z);
      const ref = def.ref || 30, eff = dist > ref ? ref / (ref + (def.roll || 1) * (dist - ref)) : 1;
      if (g * eff < 0.006) return null;
      if (dist > 60) delay = Math.min(1.6, (dist - 60) / SOUND_SPEED);     // far blasts are seen first, heard later
      loud = g * eff;
    }
    const v = takeVoice(positional, !!def.hrtf, def.pr || 5, loud, t);
    if (!v) return null;
    const r = Math.min(3, Math.max(0.3, rate * (1 + (Math.random() - 0.5) * 2 * (def.vr || 0))));
    const src = ctx.createBufferSource(); src.buffer = b; src.playbackRate.value = r;
    const env = ctx.createGain(); env.connect(v.gain);
    v.gain.disconnect(); v.lp.disconnect();
    if (positional) {
      v.pan.refDistance = def.ref || 30; v.pan.rolloffFactor = def.roll || 1;
      v.pan.positionX.value = x; v.pan.positionY.value = y; v.pan.positionZ.value = z;
      v.lp.frequency.cancelScheduledValues(0); v.lp.frequency.value = Math.min(20000, airCut(dist));
      v.gain.connect(v.lp).connect(v.pan);
    } else v.gain.connect(bus);
    v.gain.gain.cancelScheduledValues(0); v.gain.gain.value = g;
    src.connect(env); src.start(t + delay);
    v.src = src; v.env = env; v.end = t + delay + b.duration / r + 0.02; v.pr = def.pr || 5; v.loud = loud;
    src.onended = () => { if (v.src === src) { src.disconnect(); env.disconnect(); v.src = null; } };
    return v;
  }
  function play(name, opts) {
    const def = SHOTS[name];
    if (!def || !ctx || !ready || paused || ctx.state !== 'running') return;
    const t = ctx.currentTime;
    if (def.gap && t - (lastAt[name] ?? -9) < def.gap) return;
    const p = opts && opts.position, volume = Math.min(2, Math.max(0, fin(opts && opts.volume, 1))), rate = fin(opts && opts.rate, 1);
    if (volume <= 0.004) return;
    const pos = !!p && Number.isFinite(p.x) && Number.isFinite(p.y) && Number.isFinite(p.z);
    if (shot(pick(name, def), def, sfxBus, pos ? p.x : 0, pos ? p.y : 0, pos ? p.z : 0, pos, volume, rate)) lastAt[name] = t;
  }
  function ui(name) {
    const def = UI[name];
    if (!def || !ctx || !buf.has(def.file) || ctx.state !== 'running') return;
    // Interface sounds bypass the voice pool: they must answer even on the pause screen.
    const s = ctx.createBufferSource(), g = ctx.createGain();
    s.buffer = buf.get(def.file); s.playbackRate.value = 1 + (Math.random() - 0.5) * 2 * def.vr; g.gain.value = def.gain;
    s.connect(g).connect(uiBus); s.onended = () => { s.disconnect(); g.disconnect(); }; s.start();
  }

  // ---------------------------------------------------------------- continuous layers
  function loopSource(name, when = 0, phase = Math.random()) {
    const b = buf.get(name); if (!b) return null;
    const L = LOOPS[name] ?? MUSIC[name.slice(6)], s = ctx.createBufferSource();
    s.buffer = b; s.loop = true; s.loopStart = PRE; s.loopEnd = PRE + L; s.start(when, PRE + phase * L * 0.98); return s;
  }
  function startBeds() {
    if (!unlocked || !ready || beds.wind_low) return;
    for (const n of ['wind_low', 'wind_mid', 'wind_high', 'breath_loop', 'sea', 'town', 'nature_day', 'nature_night']) {
      const g = ctx.createGain(), lp = ctx.createBiquadFilter(), s = loopSource(n);
      lp.type = 'lowpass'; lp.Q.value = 0.3; g.gain.value = 0;
      if (s) s.connect(lp);
      lp.connect(g).connect(sfxBus);
      beds[n] = { src: s, g: new Knob(g.gain, 0, 0.0015), lp: new Knob(lp.frequency, 18000, 40), r: s ? new Knob(s.playbackRate, 1, 0.004) : null };
    }
    for (let i = 0; i < FIRES; i++) {
      const g = ctx.createGain(), lp = ctx.createBiquadFilter(), pan = ctx.createPanner();
      lp.type = 'lowpass'; lp.Q.value = 0.3; pan.panningModel = 'equalpower'; pan.distanceModel = 'inverse'; pan.refDistance = 28; pan.rolloffFactor = 1.15;
      lp.connect(g).connect(pan).connect(sfxBus);
      fires.push({ x: 0, y: 0, z: 0, on: false, src: null, name: i % 2 ? 'burn_b' : 'burn_a', rate: 0.88 + 0.05 * i, pan, lpn: lp, g: new Knob(g.gain, 0, 0.002), lp: new Knob(lp.frequency, 12000, 60), hit: -1, quiet: 0 });
    }
  }
  const used = new Uint8Array(32);
  function updateFires(list, t) {
    const n = list ? Math.min(list.length, 32) : 0;
    for (let j = 0; j < n; j++) { const f = list[j]; used[j] = f && Number.isFinite(f.x + f.y + f.z) && f.power > 0.01 ? 0 : 1; }
    // keep each emitter on the place it already plays, so the sound does not jump around
    for (let i = 0; i < FIRES; i++) {
      const e = fires[i]; e.hit = -1; if (!e.on) continue;
      let bd = 45 * 45;
      for (let j = 0; j < n; j++) if (!used[j]) { const f = list[j], dx = f.x - e.x, dy = f.y - e.y, dz = f.z - e.z, d = dx * dx + dy * dy + dz * dz; if (d < bd) { bd = d; e.hit = j; } }
      if (e.hit >= 0) used[e.hit] = 1;
    }
    for (let j = 0; j < n; j++) if (!used[j]) for (let i = 0; i < FIRES; i++) {
      const e = fires[i]; if (e.on) continue;
      const f = list[j]; e.x = f.x; e.y = f.y; e.z = f.z;
      if (!e.src) { e.src = loopSource(e.name); if (!e.src) return; e.src.playbackRate.value = e.rate; e.src.connect(e.lpn); }
      e.on = true; e.hit = j; used[j] = 1; break;
    }
    for (let i = 0; i < FIRES; i++) {
      const e = fires[i]; if (!e.src) continue;
      if (e.hit >= 0) {
        const f = list[e.hit], p = sat(f.power), k = 0.25;
        e.x += (f.x - e.x) * k; e.y += (f.y - e.y) * k; e.z += (f.z - e.z) * k; e.quiet = 0;
        const d = Math.hypot(e.x - cam.x, e.y - cam.y, e.z - cam.z);
        e.g.to(0.75 * Math.sqrt(p), t, 0.35); e.lp.to(Math.min(17000, airCut(d) * (0.45 + 0.55 * p)), t, 0.25);
        e.pan.positionX.value = e.x; e.pan.positionY.value = e.y; e.pan.positionZ.value = e.z;
      } else {
        e.g.to(0, t, 0.3); e.quiet += STEP;
        if (e.quiet > 1.6) { e.on = false; e.src.stop(); e.src.disconnect(); e.src = null; }   // free the emitter once it is silent
      }
    }
  }
  function updateBreath(on, t) {
    const b = beds.breath_loop;
    if (on && !breathOn) {
      breathT = 0; shot(buf.get('breath_start'), SHOTS.breath_start, sfxBus, 0, 0, 0, false, 1, 1);
      b.g.to(0.62, t + 0.22, 0.22);
    } else if (!on && breathOn) {
      b.g.p.cancelScheduledValues(t); b.g.v = -1; b.g.to(0, t, 0.09);
      shot(buf.get('breath_tail'), SHOTS.breath_tail, sfxBus, 0, 0, 0, false, Math.min(1, 0.45 + breathT * 0.6), 1);
    }
    breathOn = on;
    if (on) { breathT += STEP; if (b.r) b.r.to(1 + 0.05 * Math.sin(clock * 1.7) + 0.03 * Math.sin(clock * 4.3 + 1), t, 0.15); }
  }
  function listener(c) {
    const l = ctx.listener, p = c.position, f = c.forward, u = c.up;
    if (p && Number.isFinite(p.x + p.y + p.z)) {
      cam.x = p.x; cam.y = p.y; cam.z = p.z;
      if (l.positionX) { l.positionX.value = p.x; l.positionY.value = p.y; l.positionZ.value = p.z; } else l.setPosition(p.x, p.y, p.z);
    }
    if (f && u && Number.isFinite(f.x + f.y + f.z + u.x + u.y + u.z) && f.x * f.x + f.y * f.y + f.z * f.z > 1e-6) {
      if (l.forwardX) { l.forwardX.value = f.x; l.forwardY.value = f.y; l.forwardZ.value = f.z; l.upX.value = u.x; l.upY.value = u.y; l.upZ.value = u.z; } else l.setOrientation(f.x, f.y, f.z, u.x, u.y, u.z);
    }
  }
  function update(dt, s) {
    if (!unlocked || !ready || !s || !beds.wind_low || ctx.state !== 'running') return;
    dt = Math.min(0.1, Math.max(0, fin(dt)));
    if (s.camera) listener(s.camera);
    acc += dt; if (acc < STEP) return;
    const h = Math.min(acc, 0.1); acc = 0; clock += h;
    const t = ctx.currentTime;
    if (paused) return;
    speedS += (fin(s.speed) - speedS) * Math.min(1, h * 4); altS += (Math.max(0, fin(s.altitude)) - altS) * Math.min(1, h * 3);
    const v = sat(speedS / 95), wind = sat(s.wind), high = sat(altS / 250), boost = s.boost ? 1 : 0, gr = s.grounded ? 1 : 0;
    const night = sat(s.night), low = 1 / (1 + altS / 90);
    const b = beds;
    // rushing air: deep buffeting first, then the broad rush, then hiss and faint whistles at full speed
    b.wind_low.g.to(0.06 + 0.12 * wind + 0.68 * Math.pow(v, 1.2) + 0.14 * boost * v, t, 0.18);
    b.wind_mid.g.to(0.08 + 0.18 * wind + 0.12 * high * (1 - gr) + 0.6 * Math.pow(v, 1.3), t, 0.18);
    b.wind_high.g.to(0.40 * Math.pow(v, 2.6) + 0.12 * boost * v, t, 0.2);
    if (b.wind_low.r) b.wind_low.r.to(0.82 + 0.38 * v, t, 0.25);
    if (b.wind_mid.r) b.wind_mid.r.to(0.78 + 0.45 * v + 0.08 * boost, t, 0.25);
    if (b.wind_high.r) b.wind_high.r.to(0.85 + 0.3 * v, t, 0.25);
    b.wind_mid.lp.to(1400 + 15000 * sat(v * 1.2), t, 0.25);
    // places below: quieter and duller from high up
    const cut = 1200 + 15000 * low * low;
    b.sea.g.to(0.55 * sat(s.nearSea) * (0.25 + 0.75 * low) * (1 + 0.35 * wind), t, 0.5); b.sea.lp.to(cut, t, 0.4);
    b.town.g.to(0.42 * sat(s.nearTown) * low * (1 - 0.72 * night), t, 0.5); b.town.lp.to(cut * 0.6, t, 0.4);
    b.nature_day.g.to(0.34 * sat(s.nearNature) * low * (1 - night), t, 0.6); b.nature_day.lp.to(cut, t, 0.4);
    b.nature_night.g.to(0.34 * sat(s.nearNature) * low * night, t, 0.6); b.nature_night.lp.to(cut, t, 0.4);
    updateBreath(!!s.breathing, t);
    updateFires(s.fires, t);
  }

  // ---------------------------------------------------------------- music
  function makeDeck(names) {
    const when = ctx.currentTime + 0.08, d = { gains: {}, srcs: [] };
    for (const n of names) {
      const g = ctx.createGain(); g.gain.value = 0; g.connect(musicBus); d.gains[n] = g;
      const s = loopSource(`music_${n}`, when, 0); if (s) { s.connect(g); d.srcs.push(s); }
    }
    return d;
  }
  function dropDeck(key, tc) {
    const d = deck[key]; if (!d) return; deck[key] = null;
    const t = ctx.currentTime;
    for (const n in d.gains) d.gains[n].gain.setTargetAtTime(0, t, tc);
    for (const s of d.srcs) { s.onended = () => { s.disconnect(); }; s.stop(t + tc * 7); }
    setTimeout(() => { for (const n in d.gains) d.gains[n].disconnect(); }, (tc * 7 + 1) * 1000);
  }
  function applyMusic() {
    if (!ctx || !ready || !unlocked || want === state) return;
    const from = state; state = want;
    if (want === 'menu') {
      dropDeck('pair', 0.6); if (!deck.menu) deck.menu = makeDeck(['menu']);
      deck.menu.gains.menu.gain.setTargetAtTime(1, ctx.currentTime + 0.05, from === 'none' ? 0.25 : 0.9);
    } else if (want === 'explore' || want === 'battle') {
      dropDeck('menu', 0.7);
      const fresh = !deck.pair; if (fresh) deck.pair = makeDeck(['explore', 'battle']);     // both run from the same sample, only the levels change
      const t = ctx.currentTime, tc = fresh ? 0.7 : want === 'battle' ? 0.35 : 1.4;
      deck.pair.gains.explore.gain.setTargetAtTime(want === 'explore' ? 1 : 0, t, tc);
      deck.pair.gains.battle.gain.setTargetAtTime(want === 'battle' ? 1 : 0, t, tc);
    } else { dropDeck('menu', 0.5); dropDeck('pair', 0.7); }
  }

  return {
    load,
    unlock() {
      init(); if (dead) return;
      if (ctx.state !== 'running') ctx.resume().catch(() => {});
      unlocked = true; startBedsSafe();
    },
    setVolumes(v) {
      if (!v) return;
      if (Number.isFinite(v.master)) vol.master = sat(v.master);
      if (Number.isFinite(v.music)) vol.music = sat(v.music);
      if (Number.isFinite(v.sfx)) vol.sfx = sat(v.sfx);
      applyVolumes();
    },
    setPaused(p) {
      paused = !!p; applyVolumes();
      if (paused && breathOn && beds.breath_loop) { const k = beds.breath_loop.g, t = ctx.currentTime; k.p.cancelScheduledValues(t); k.v = -1; k.to(0, t, 0.05); breathOn = false; }
    },
    setMusic(name) { want = name === 'menu' || name === 'explore' || name === 'battle' ? name : 'none'; applyMusic(); },
    play, ui, update,
    /** for tests and tuning */
    debug: { get ctx() { return ctx; }, get master() { return master; }, buffers: buf, beds, fires, voices, deck, get state() { return state; } },
  };
  function startBedsSafe() { if (ready) { startBeds(); applyMusic(); } }
}
