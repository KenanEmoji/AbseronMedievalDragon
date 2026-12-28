// Keyboard and mouse. The mouse is captured, so looking around needs no button.
export class Input {
  constructor(canvas) { this.c = canvas; this.k = new Set(); this.once = new Set(); this.dx = this.dy = 0; this.l = this.r = false; this.up = false; this.on = false; this.onLost = null; this.quiet = false; this.wheel = 0;
    addEventListener('keydown', e => { if (!this.on) return; if (!e.repeat) this.once.add(e.code); this.k.add(e.code); if (!/^F\d/.test(e.code)) e.preventDefault(); }); addEventListener('keyup', e => this.k.delete(e.code)); addEventListener('blur', () => this.clear());
    addEventListener('mousemove', e => { if (this.on && document.pointerLockElement === canvas) { if (Math.abs(e.movementX) < 400 && Math.abs(e.movementY) < 400) { this.dx += e.movementX; this.dy += e.movementY; } } });
    addEventListener('mousedown', e => { if (!this.on) return; if (document.pointerLockElement !== canvas) { this.lock(); return; } if (e.button === 0) this.l = true; if (e.button === 2) this.r = true; e.preventDefault(); }); addEventListener('mouseup', e => { if (e.button === 0) this.l = false; if (e.button === 2) { if (this.r) this.up = true; this.r = false; } });
    addEventListener('contextmenu', e => e.preventDefault()); addEventListener('auxclick', e => e.preventDefault()); addEventListener('dragstart', e => e.preventDefault()); addEventListener('wheel', e => { if (this.on) this.wheel += Math.sign(e.deltaY); }, { passive: true });
    // Entering full screen can drop a fresh lock, so an early loss is retried and only a settled one means "the player pressed Esc".
    this.since = 0; document.addEventListener('pointerlockchange', () => { if (document.pointerLockElement === canvas) { this.since = performance.now(); this.had = true; return; } if (!this.had) return; this.had = false; if (!this.on || this.quiet) return; if (performance.now() - Math.max(this.since, this.fsAt || 0) < 900) { clearTimeout(this.retry); this.retry = setTimeout(() => this.on && !document.pointerLockElement && this.lock(), 250); return; } this.on = false; this.clear(); this.onLost && this.onLost(); }); document.addEventListener('fullscreenchange', () => { this.fsAt = performance.now(); if (this.on && document.fullscreenElement && !document.pointerLockElement) { clearTimeout(this.retry); this.retry = setTimeout(() => this.on && !document.pointerLockElement && this.lock(), 400); } }); }
  clear() { this.k.clear(); this.once.clear(); this.l = this.r = this.up = false; this.dx = this.dy = 0; }
  get locked() { return document.pointerLockElement === this.c; }
  async lock() { // one request at a time; if the browser wants a fresh click, the next click asks again
    if (this.pending || this.locked) return; this.pending = true; try { await this.c.requestPointerLock({ unadjustedMovement: true }); } catch (e) { if (/unadjusted|support/i.test(String(e))) { try { await this.c.requestPointerLock(); } catch { /* wait for a click */ } } } this.pending = false; }
  full() { return this.fsP || (this.fsP = this.goFull().finally(() => { this.fsP = null; })); }
  async goFull() { if (document.fullscreenElement) return; try { await document.documentElement.requestFullscreen({ navigationUI: 'hide' }); } catch { /* stays windowed */ } try { if (document.fullscreenElement && navigator.keyboard && navigator.keyboard.lock) await navigator.keyboard.lock(); } catch { /* optional */ } }
  async enter(full = true) { this.clear(); this.on = true; const id = this.id = (this.id || 0) + 1; if (full) await this.full(); if (this.on && id === this.id && document.pointerLockElement !== this.c) await this.lock(); }
  leave() { this.on = false; clearTimeout(this.retry); this.id = (this.id || 0) + 1; this.clear(); if (document.pointerLockElement) document.exitPointerLock(); }
  hit(c) { const h = this.once.has(c); this.once.delete(c); return h; }
  end() { this.once.clear(); this.dx = this.dy = 0; this.up = false; this.wheel = 0; }
}
