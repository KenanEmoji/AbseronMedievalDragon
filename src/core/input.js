// Keyboard and mouse. The mouse is captured, so looking around needs no button.
export class Input {
  constructor(canvas) { this.c = canvas; this.k = new Set(); this.once = new Set(); this.dx = this.dy = 0; this.l = this.r = false; this.up = false; this.on = false; this.onLost = null; this.quiet = false; this.wheel = 0;
    addEventListener('keydown', e => { if (!this.on) return; if (!e.repeat) this.once.add(e.code); this.k.add(e.code); if (!/^F\d/.test(e.code)) e.preventDefault(); }); addEventListener('keyup', e => this.k.delete(e.code)); addEventListener('blur', () => this.clear());
    addEventListener('mousemove', e => { if (this.on && document.pointerLockElement === canvas) { if (Math.abs(e.movementX) < 400 && Math.abs(e.movementY) < 400) { this.dx += e.movementX; this.dy += e.movementY; } } });
    addEventListener('mousedown', e => { if (!this.on) return; if (document.pointerLockElement !== canvas) { this.lock(); return; } if (e.button === 0) this.l = true; if (e.button === 2) this.r = true; e.preventDefault(); }); addEventListener('mouseup', e => { if (e.button === 0) this.l = false; if (e.button === 2) { if (this.r) this.up = true; this.r = false; } });
    addEventListener('contextmenu', e => e.preventDefault()); addEventListener('auxclick', e => e.preventDefault()); addEventListener('dragstart', e => e.preventDefault()); addEventListener('wheel', e => { if (this.on) this.wheel += Math.sign(e.deltaY); }, { passive: true });
    document.addEventListener('pointerlockchange', () => { if (document.pointerLockElement !== canvas && this.on && !this.quiet) { this.on = false; this.clear(); this.onLost && this.onLost(); } }); }
  clear() { this.k.clear(); this.once.clear(); this.l = this.r = this.up = false; this.dx = this.dy = 0; }
  async lock() { try { const p = this.c.requestPointerLock({ unadjustedMovement: true }); if (p && p.catch) await p.catch(() => { const q = this.c.requestPointerLock(); return q && q.catch && q.catch(() => { }); }); } catch { /* next click tries again */ } }
  async enter(full = true) { this.clear(); this.on = true; if (full && !document.fullscreenElement) { try { await document.documentElement.requestFullscreen({ navigationUI: 'hide' }); } catch { /* stays windowed */ } } try { if (document.fullscreenElement && navigator.keyboard && navigator.keyboard.lock) await navigator.keyboard.lock(); } catch { /* optional */ } this.lock(); }
  leave() { this.on = false; this.clear(); if (document.pointerLockElement) document.exitPointerLock(); }
  hit(c) { const h = this.once.has(c); this.once.delete(c); return h; }
  end() { this.once.clear(); this.dx = this.dy = 0; this.up = false; this.wheel = 0; }
}
