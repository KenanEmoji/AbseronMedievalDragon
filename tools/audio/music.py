"""Original score, synthesised from scratch. `python3 music.py menu explore battle stinger`
Home note D. Modes: Shur (D E F G A Bb C, with a lowered 2nd in cadences), Segah colour on Eb, Bayati-Shiraz colour (C#) on the dominant.
explore and battle share tempo (6/8, bar = 80000 samples), chords and length, so the game can fade between them bar-true."""
import sys, time
from dsp import *
CR = SR / BLK
NOTE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(s):
    k = NOTE[s[0]] + (1 if '#' in s else 0) - (1 if 'b' in s else 0); return k + 12 * (int(s[-1]) + 1)
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def parse(txt, bar=6):
    """'A4:3 D5:2~ -:1 | ...'  '~' mordent, '/' scoop from below, '>' accent, 't' short trill. Returns [(start, len, midi, flags)] in eighths"""
    out = []; t = 0.
    for b, chunk in enumerate(txt.strip().strip('|').split('|')):
        u = 0.
        for w in chunk.split():
            n, d = w.split(':'); fl = ''.join(c for c in d if c in "~/>t"); d = float(d.rstrip("~/>t"))
            if n != '-': out.append((t + u, d, midi(n), fl))
            u += d
        assert abs(u - bar) < 1e-6, (b, chunk, u); t += bar
    return out

# ---------- instruments ----------
R0 = rng(5)
BODY = dict(
    kamancha=body([(290, 90, .9), (480, 120, 1.), (760, 180, .7), (1250, 260, .75), (1900, 420, .6), (2800, 700, .5), (4300, 1100, .18)], .05, 170, 8500, rng(11), .8),
    violins=body([(280, 100, .8), (470, 160, 1.), (900, 500, .5), (1600, 900, .3), (2700, 1000, .22)], .05, 150, 6000, rng(12), .5),
    cellos=body([(110, 60, .9), (190, 80, 1.), (320, 160, .8), (650, 400, .45), (1400, 900, .2)], .04, 45, 4200, rng(13), .5),
    balaban=body([(420, 320, 1.), (880, 420, .75), (1500, 600, .28), (2700, 900, .10)], .03, 120, 4800, rng(14), .25),
    ney=body([(600, 900, 1.), (1500, 1200, .35)], .05, 200, 6000, rng(15), .2),
    zurna=body([(750, 400, .6), (1350, 500, 1.), (2900, 900, .8), (4300, 1200, .3)], .08, 250, 8000, rng(16), .4),
    horns=body([(230, 200, .8), (480, 340, 1.), (900, 600, .4), (1900, 1200, .16)], .03, 50, 5000, rng(17), .15),
    ah=body([(680, 160, 1.), (1100, 180, .6), (2700, 350, .2), (3300, 400, .14)], .02, 110, 7000),
    oo=body([(350, 120, 1.), (720, 160, .35), (2600, 350, .04)], .012, 100, 5000),
)
INST = dict(  # body, tilt, tilt drop with loudness, even gain, vibrato rate/depth(cents)/delay, glide s, attack, release, bow dip, noise gain, noise band
    kamancha=('kamancha', 1.15, .35, 1., 5.9, 24, .22, .045, .07, .16, .35, .045, (1600, 7000)),
    violins=('violins', 1.25, .3, 1., 5.6, 15, .2, .06, .16, .30, .18, .03, (1500, 6000)),
    cellos=('cellos', 1.2, .3, 1., 5.1, 11, .25, .06, .14, .30, .2, .02, (700, 3500)),
    spicc=('cellos', .95, .2, 1., 5., 0, 1., .004, .012, .05, 0., .05, (900, 5000)),
    spicv=('violins', 1.0, .2, 1., 5., 0, 1., .004, .012, .05, 0., .05, (1500, 6000)),
    balaban=('balaban', 1.0, .4, .42, 4.9, 20, .35, .07, .09, .14, .12, .05, (500, 3000)),
    ney=('ney', 1.9, .5, .75, 4.7, 15, .3, .05, .10, .16, .15, .22, (700, 4200)),
    zurna=('zurna', .75, .2, .95, 6.2, 16, .18, .03, .025, .07, .15, .03, (2000, 7000)),
    horns=('horns', 2.2, 1.45, .95, 4.5, 3, .5, .03, .05, .14, .15, .01, (400, 2500)),
    ah=('ah', 1.45, .3, 1., 5.2, 20, .3, .07, .18, .35, .08, .035, (900, 5000)),
    oo=('oo', 1.6, .3, 1., 5.0, 16, .3, .07, .22, .4, .05, .03, (700, 3000)),
)
def play(mel, inst, e, n, r, dyn=None, voices=1, width=0., detune=0., loose=.008, gate=1., centre=0.):
    """render a melody as continuous phrases: glides, late vibrato, ornaments, breathing dynamics"""
    bd, tilt, tdrop, even, vr, vd, vdel, gl, at, rel, dip, ng, nb = INST[inst]; out = np.zeros((2, n)); B = BODY[bd]
    phr = []; cur = []
    for ev in mel:
        if cur and ev[0] - (cur[-1][0] + cur[-1][1]) > 1e-3: phr.append(cur); cur = []
        cur.append(ev)
    if cur: phr.append(cur)
    for vi in range(voices):
        ps = centre + (width * (2 * vi / (voices - 1) - 1) if voices > 1 else 0.); dt = 2 ** (r.normal(0, detune) / 1200) if voices > 1 else 1.; vrate = vr * r.uniform(.93, 1.07); late = r.uniform(0, loose * 2.5) if voices > 1 else 0.
        for ph in phr:
            t0 = ph[0][0] * e; t1 = (ph[-1][0] + ph[-1][1]) * e; dur = t1 - t0 + rel * 3 + .05; k = int(dur * CR) + 2; t = np.arange(k) / CR
            pitch = np.full(k, float(ph[0][2])); vib = np.zeros(k); lev = np.zeros(k); brk = np.ones(k)
            for j, (s, d, m, fl) in enumerate(ph):
                a = s * e - t0 + (max(-.015, r.normal(0, loose)) if j else 0.); b = (s + d) * e - t0; i0 = max(0, int(a * CR)); i1 = k if j == len(ph) - 1 else int(b * CR)
                pitch[i0:] = m; L = b - a
                if '~' in fl or 't' in fl:      # mordent: main, upper neighbour, main (twice for a trill)
                    q = i0 + int(.06 * CR); up = 1 if m % 12 in (4, 9, 2) else 2
                    for _ in range(1 if '~' in fl else 3): pitch[q:q + int(.055 * CR)] = m + up; q += int(.115 * CR)
                if '/' in fl: w = int(.12 * CR); w = min(w, k - i0); pitch[i0:i0 + w] = m - 1.6 * (1 - np.linspace(0, 1, w)) ** 1.5
                u = np.clip((t - a) / max(L, .05), 0, 1); on = (np.arange(k) >= i0) & (np.arange(k) < i1)
                vib = np.where(on, np.clip((t - a - vdel) / .35, 0, 1) * min(1, L / .7), vib)
                sw = (.82 + .22 * np.sin(np.pi * u ** .8)) * (1.12 if '>' in fl else 1.) * (1 + r.normal(0, .04))
                if gate < 1: sw = sw * (u < gate)
                lev = np.where(on, sw, lev)
                if j and dip: brk *= 1 - dip * np.exp(-((t - a) / .022) ** 2)
            w = max(3, int(gl * CR)) | 1; h = np.hanning(w + 2)[1:-1]; h /= h.sum(); P = np.convolve(np.pad(pitch, w, 'edge'), h, 'same')[w:-w]
            w = max(3, int(.03 * CR)) | 1 if gate == 1 else 3; h = np.hanning(w + 2)[1:-1]; h /= h.sum(); lev = np.convolve(np.pad(lev, w, 'edge'), h, 'same')[w:-w]
            nn = k * BLK; dr = lambda rate: np.interp(np.arange(k), np.linspace(0, k, max(4, int(k / CR * rate)) + 1), r.standard_normal(max(4, int(k / CR * rate)) + 1))
            P = P + (vd / 100 * vib * (1 + .25 * dr(1.5)) * np.sin(TAU * np.cumsum(vrate * (1 + .06 * dr(2))) / CR + r.uniform(0, 6)) + .035 * dr(6) + .02 * dr(25) - .25 * np.exp(-t / .03) * (bd == 'horns'))
            end = t1 - t0; A = lev * brk * (1 - np.exp(-t / at)) * np.where(t < end, 1, np.exp(-np.maximum(t - end, 0) / (rel * .5))) * np.exp(.05 * dr(4) + .03 * dr(20)); A *= np.clip((dur - t) / .04, 0, 1)
            D = np.ones(k) if dyn is None else np.interp((t0 + t) / (6 * e), np.arange(len(dyn)), dyn); A = A * D
            f0 = hz(P) * dt; kmax = int(min(48, 14000 / f0.min() + 1)); x = _harm(nn, BLK, np.append(f0, f0[-1]), np.append(A, 0), np.append(tilt - tdrop * np.clip(A, 0, 1.2), tilt), even, B, B, np.zeros(k + 1), DF, kmax, r.uniform(-np.pi, np.pi, kmax + 1) * (.5 if voices == 1 else 1.))
            Af = np.interp(np.arange(nn) / BLK, np.arange(k), A)
            if bd == 'ney':
                ff = np.interp(np.arange(nn) / BLK, np.arange(k), f0); z = vf(noise(r, nn), ff, 6) + .6 * vf(noise(r, nn), ff * 2, 8) + .25 * noise(r, nn, BP(*nb, 1)); x = x + ng * z * Af
            else: x = x + ng * noise(r, nn, BP(*nb, 1)) * Af * (.75 + .25 * np.sin(TAU * np.cumsum(np.interp(np.arange(nn) / BLK, np.arange(k), f0)) / SR))
            add(out, pan(x, ps), S(t0 + late + r.normal(0, loose * .5)), 1 / np.sqrt(voices))
    return out
from dsp import _harm

def body_ir(r, modes, n=.09, direct=.35):
    m = S(n); y = np.zeros(m)
    for f, d, g in modes: y += g * np.exp(-T(m) / d) * np.sin(TAU * f * T(m) + r.uniform(0, 1))
    y /= np.sqrt(np.sum(y ** 2)); y[0] += direct * 2; return y
TARB = body_ir(rng(21), [(235, .016, 1.), (410, .014, 1.), (690, .011, .9), (1080, .008, .7), (1750, .006, .6), (2900, .004, .5), (4300, .003, .3)])   # skin-topped tar: short and bright
UDB = body_ir(rng(22), [(105, .03, .9), (190, .025, 1.), (330, .016, .8), (560, .011, .5), (980, .007, .35), (1900, .004, .15)], .15, .22)               # wooden ud: round
def string(m, d, v, r, kind='tar', trem=0):
    """a double-course string; trem > 0 = fast alternating plectrum strokes per second"""
    n = S(min(3.2, d + 1.1)); f = hz(m); ts = [0]; vs = [v]
    if trem:
        q = 0.
        while True:
            q += r.normal(1 / trem, .006)
            if q > d - .04: break
            ts.append(S(q)); vs.append(v * r.uniform(.45, .75) * (.75 + .5 * q / d))
    y = 0
    for c in (-1, 1):
        y = y + pluck(f * 2 ** (c * r.uniform(1.5, 4) / 1200), n, r, [t + (c > 0) * S(.0025) for t in ts], vs, bright=.55 if kind == 'tar' else .22, pick=.11 if kind == 'tar' else .2, t60=(2.6 if kind == 'tar' else 2.2) * (220 / f) ** .4, damp=.18 if kind == 'tar' else .38)
    y = oaconvolve(y, TARB if kind == 'tar' else UDB)[:n]
    y += v * .05 * noise(r, n, BP(2200, 7000)) * np.exp(-T(n) / .003)            # plectrum tick
    return fade(y * np.where(T(n) < d + .15, 1, np.exp(-(T(n) - d - .15) / .12)), .0005, .05)
def strum(evs, e, n, r, kind, p, vel=1., trem_from=9., dyn=None, loose=.006):
    out = np.zeros((2, n))
    for s, d, m, fl in evs:
        v = vel * (1.2 if '>' in fl else 1.) * r.uniform(.82, 1.05) * (1.0 if s % 3 == 0 else .82) * (1 if dyn is None else np.interp(s / 6, np.arange(len(dyn)), dyn))
        if v < .03: continue
        at = s * e + r.normal(0, loose); x = string(m, d * e, min(v, 1.2), r, kind, 13 if d >= trem_from else 0)
        if '~' in fl: g = string(m + (1 if m % 12 in (4, 9, 2) else 2), .07, v * .7, r, kind); add(out, pan(g, p), S(at - .075)); 
        add(out, pan(x, p + r.uniform(-.04, .04)), S(max(0, at)))
    return out

# ---------- percussion ----------
MEM = np.array([1, 1.594, 2.136, 2.296, 2.653, 2.918, 3.156, 3.501, 3.6, 4.06])
def drum(kind, v, r):
    """struck skins: circular-membrane modes, pitch settling after the hit, hand or stick noise"""
    if kind == 'taiko':
        n = S(2.2); f = r.uniform(56, 60); y = modal(n, f * MEM, np.array([1, .75, .5, .45, .35, .3, .2, .16, .12, .1]) * r.uniform(.7, 1.2, 10), .42 / MEM ** .8, r, .22 * v, .035)
        y = sat(y * .6 * v, 1.8) + .55 * v * v * noise(r, n, mul(BP(120, 2600, 1), PINK(.5))) * np.exp(-T(n) / .012)
    elif kind == 'big':     # wall of low drums
        n = S(3.2); y = np.zeros(n)
        for _ in range(4): add(y, modal(n, r.uniform(40, 50) * MEM, np.array([1, .7, .5, .4, .3, .2, .15, .1, .08, .05]), .7 / MEM ** .8, r, .3, .05) + .6 * noise(r, n, mul(BP(60, 1500, 1), PINK(.7))) * np.exp(-T(n) / .03), S(r.uniform(0, .018)), .4)
        y = sat(y * v, 1.6)
    elif kind == 'dum':     # frame drum centre
        n = S(.9); y = modal(n, r.uniform(84, 88) * MEM[:7], [1, .5, .35, .25, .2, .12, .1], .17 / MEM[:7] ** .7, r, .10, .03) + .35 * noise(r, n, BP(150, 1800, 1)) * np.exp(-T(n) / .009); y = y * v
    elif kind == 'tek':     # rim snap plus ring jingles
        n = S(.4); y = modal(n, r.uniform(335, 350) * np.array([1, 1.52, 2.1, 2.9, 3.7, 4.8]), [.5, .7, .6, .5, .3, .2], [.03, .025, .02, .015, .01, .008], r) + 1.0 * noise(r, n, BP(1500, 8000, 1)) * np.exp(-T(n) / .011)
        y = y * .55 * v + .10 * v * modal(n, r.uniform(5200, 11500, 9), 1. / 3, r.uniform(.03, .08, 9), r)
    elif kind == 'nag':     # naghara, high side with thin sticks
        n = S(.35); y = modal(n, r.uniform(292, 304) * MEM[:8], [1, .7, .6, .5, .4, .3, .2, .15], .05 / MEM[:8] ** .6, r, .08, .012) + .8 * noise(r, n, BP(900, 7500, 1)) * np.exp(-T(n) / .005); y = .7 * y * v
    elif kind == 'nagd':    # naghara, low side
        n = S(.7); y = modal(n, r.uniform(122, 128) * MEM[:8], [1, .7, .5, .4, .3, .2, .15, .1], .12 / MEM[:8] ** .7, r, .14, .02) + .5 * noise(r, n, BP(250, 3500, 1)) * np.exp(-T(n) / .007); y = y * v
    elif kind == 'clack':   # stick on rim
        n = S(.15); y = v * .6 * (modal(n, [830, 1410, 2380, 3500], [1, .8, .5, .3], [.012, .009, .006, .004], r) + .5 * noise(r, n, BP(1500, 9000)) * np.exp(-T(n) / .002))
    y = shape(y, LP(1200 + 11000 * min(1, v), 1)); return fade(y, .0003, .05)
def hits(evs, e, n, r, loose=.004):
    """[(time in eighths, kind, velocity, pan)] with four rotating takes per drum and velocity layer"""
    out = np.zeros((2, n)); bank = {}
    for i, (s, k, v, p) in enumerate(evs):
        v = float(np.clip(v * r.normal(1, .07), .05, 1.15)); key = (k, round(v * 5), r.integers(0, 4))
        if key not in bank: bank[key] = drum(k, max(.1, key[1] / 5), r)
        add(out, pan(bank[key], p), S(max(0, s * e + r.normal(0, loose))), v / max(.1, key[1] / 5))
    return out
def swell(r, n, at, dur, tail=1.6):
    """cymbal / wind rising into a downbeat at `at` seconds, let to ring"""
    m = S(dur + tail); t = T(m); a = np.where(t < dur, (t / dur) ** 2.6, np.exp(-(t - dur) / (tail * .33))); f = r.uniform(2200, 12500, 90)
    x = .6 * noise(r, m, mul(BP(2500, 13000, 1), PINK(.4)), ch=2) + .10 * modal(m, f, 1., 99., r); o = np.zeros((2, n)); add(o, vf2(x, 1800 + 9000 * a) * a, S(at - dur)); return o
def vf2(x, fc): return np.stack([vf(c, fc, .8, 0) for c in x])

# ---------- mix ----------
class Mix:
    def __init__(s, L, seed, tail=9.): s.L = L; s.n = L + S(tail); s.dry = np.zeros((2, s.n)); s.send = np.zeros((2, s.n)); s.r = rng(seed); s.t = time.time()
    def put(s, name, x, level_db, rev, eq=None):
        """level = loudness of the layer while it plays, so the balance does not depend on synthesis gains"""
        if eq is not None: x = shape(x, eq)
        w = S(.4); p = (x ** 2).mean(0)[:x.shape[1] // w * w].reshape(-1, w).mean(1); p = p[p > p.max() * .01]; g = db(level_db) / np.sqrt(p.mean() + 1e-15)
        s.dry += x * g; s.send += x * g * rev; print(f'  {name:12s} {time.time() - s.t:6.1f}s', flush=True)
    def master(s, target=-16., loop=True, ir=None, wetg=.9):
        w = conv(s.send, ir)[:, :s.n + S(3)] * wetg; y = np.zeros((2, s.L if loop else s.n + S(3)))
        if loop: add(y, s.dry, 0, 1., True); add(y, w, 0, 1., True)
        else: add(y, s.dry, 0); add(y, w, 0)
        y = shape(y, mul(HP(30, 2), PK(260, .9, -1.5), PK(3200, .8, 1.5), lambda f: 1 + .45 * (1 - LP(3800, 1)(f)), LP(16500, 2)), loop)
        m = shape((y[0] - y[1]) / 2, LP(130, 2), loop); y = y - np.stack([m, -m])
        # slow glue compression, about 2-3 dB on the loud parts
        md = S(.15); k = np.hanning(md); k /= k.sum(); p = (y ** 2).mean(0); p = np.maximum(oaconvolve(np.pad(p, md, 'wrap' if loop else 'edge'), k, 'same')[md:-md], 1e-12); lv = 10 * np.log10(p); th = np.percentile(lv, 60); y = y * db(-.28 * np.clip(lv - th, 0, 12))
        for _ in range(3): y = y * db(target - lufs(y)['I']); y = limit(y, .80, .003, .12, loop)
        return y
HALL = lambda: reverb_ir(rng(77), 2.9, .028, 1.25, .35, .05, .5, 7500)

CH = dict(D='D3 A3 D4 A4', Dm='D3 A3 F4 A4', Bb='Bb2 F3 D4 Bb4', C='C3 G3 E4 G4', F='F3 C4 F4 A4', Gm='G3 D4 G4 Bb4', Eb='Eb3 Bb3 Eb4 G4', A='A2 E3 C#4 E4')
ROOT = dict(D='D2', Dm='D2', Bb='Bb1', C='C2', F='F2', Gm='G1', Eb='Eb2', A='A1')
def part(ch, i, tr=0):
    """one voice of the chord progression as long tied notes"""
    ev = []
    for b, c in enumerate(ch):
        m = midi(CH[c].split()[i] if i >= 0 else ROOT[c]) + tr
        if ev and ev[-1][2] == m and ev[-1][1] < 24: ev[-1][1] += 6
        else: ev.append([b * 6., 6., m, ''])
    return [tuple(x) for x in ev]
def tones(c, lo=50): return [midi(x) for x in CH[c].split()]
def fill(n, pts):
    """per-bar dynamics from [(bar, level)] (straight lines between)"""
    xs, ys = zip(*pts); return np.interp(np.arange(n + 3), xs, ys)

# shared by explore and battle -------------------------------------------------
CHORDS = ('D D D D Bb C Dm Dm ' 'Dm Dm Bb Bb C C Dm Dm Gm Gm Dm Dm Bb C Dm Dm ' 'F F C C Gm Gm Bb Bb F F C C Gm Bb C Dm '
          'Dm Dm Eb Dm Gm Gm Eb Dm Bb Gm A A ' 'Dm Bb F C Gm Dm Bb C Dm Bb C Dm').split()
assert len(CHORDS) == 64
REST8 = '-:6|' * 8
THEME_A = '''A4:2/ D5:3 E5:1|F5:4~ G5:1 F5:1|F5:3 D5:2 F5:1|Bb5:4 A5:1 G5:1|G5:3 E5:2 G5:1|A5:1 G5:1 F5:1 E5:3|F5:2 E5:1 D5:3~|D5:4 -:2|
G5:3/ A5:2 Bb5:1|D6:4 C6:1 Bb5:1|A5:5~ G5:1|F5:2 G5:1 A5:3|Bb5:2 A5:1 G5:2 F5:1|E5:3 F5:1 G5:2|E5:1 F5:1 E5:1 D5:3~|D5:5 -:1|'''
THEME_B = '''C5:3 F5:3|A5:5 G5:1|G5:3 E5:2 F5:1|G5:6|Bb5:3 A5:2 G5:1|D5:2 G5:1 Bb5:3|A5:2 G5:1 F5:3|F5:3 E5:1 F5:1 G5:1|
A5:3 C6:3|D6:4 C6:1 A5:1|G5:3 C6:2 Bb5:1|A5:2 G5:1 E5:3|D5:2 G5:1 Bb5:2 A5:1|G5:2 F5:1 D5:3|E5:3 F5:1 G5:1 E5:1|D5:6|'''
THEME_C = '''A4:5/ Bb4:1|A4:2 G4:1 F4:3~|G4:3 F4:1 Eb4:2|D4:5 -:1|D4:1 G4:2 A4:1 Bb4:2~|C5:3 Bb4:1 A4:2|Bb4:2 A4:1 G4:2 F4:1|A4:5~ -:1|D5:4/ C5:1 Bb4:1|Bb4:2 A4:1 G4:3|A4:3 Bb4:1 C#5:2|E5:4t A4:1 C#5:1|'''
THEME_A2 = '''D5:3 A5:3|F5:4 G5:1 F5:1|A5:3 C6:3|G5:4 A5:1 Bb5:1|D6:3 Bb5:3|A5:4~ G5:1 F5:1|F5:2 G5:1 F5:2 D5:1|E5:4 F5:1 G5:1|A5:4~ F5:2|D5:2 F5:1 Bb5:2 A5:1|G5:2 F5:1 E5:2 C5:1|D5:6|'''
R12, R16 = '-:6|' * 12, '-:6|' * 16
def up(evs, k): return [(s, d, m + k, f) for s, d, m, f in evs]
def cut(evs, a, b): return [x for x in evs if a * 6 <= x[0] < b * 6]

def explore():
    L = 80000 * 64; e = 80000 / 6 / SR; M = Mix(L, 101); r = M.r; n = M.n; ch = CHORDS
    pad = fill(64, [(0, .55), (7, .7), (8, .6), (22, .9), (24, 1.), (38, 1.), (40, .45), (50, .85), (52, 1.05), (61, 1.), (64, .55), (66, .55)])
    x = np.zeros((2, n))
    for i, (c, w) in enumerate(((-.35, .3), (.05, .3), (-.1, .4), (.3, .35))): x += play(part(ch, i), 'cellos' if i < 2 else 'violins', e, n, r, pad, 4, w, 6, .02, centre=c)
    M.put('pad', x, -24, .55)
    M.put('bass', play(part(ch, -1), 'cellos', e, n, r, pad, 3, .15, 4, .015), -24.5, .2, LP(900, 1))
    d = [(b * 6., 24., midi(m), '') for b in range(0, 64, 4) for m in ('D2', 'A2')]
    M.put('drone', play(d, 'cellos', e, n, r, fill(64, [(0, 1), (7, .8), (12, .4), (39, .2), (42, 1), (50, .7), (54, .3), (62, .6), (64, 1), (66, 1)]), 2, .4, 5, .02), -30, .4)
    # tar: rolling 6/8 figure, different turn every fourth bar
    ev = []
    for b, c in enumerate(ch):
        t = tones(c); lo = midi(ROOT[c]) + 12; k = [lo, t[1], t[2], t[3] if t[3] - t[2] < 8 else t[2] + 3, t[2], t[1]]
        if c in ('D', 'Dm'): k = [50, 57, 62, 64, 62, 57] if b % 2 else [50, 57, 62, 65, 64, 62]
        for j in range(6): ev.append((b * 6. + j, 1.6, k[j], '>' if j in (0, 3) else ''))
        if b % 4 == 3: ev.append((b * 6. + 4.5, .5, k[4] + (2 if k[4] % 12 in (0, 2, 5, 7) else 1), '')); ev.append((b * 6. + 5.5, .5, k[4], ''))
    M.put('tar', strum(ev, e, n, r, 'tar', -.38, .62, dyn=fill(64, [(0, .7), (8, .75), (24, .9), (39, .9), (40, .6), (51, .9), (62, .9), (64, .7), (66, .7)])), -26, .3, HP(140, 1))
    ud = [(b * 6. + j, 2.6, midi(ROOT[c]) + 12 + o, '>') for b, c in enumerate(ch) for j, o in ((0, 0), (3, 7))]
    M.put('ud', strum(ud, e, n, r, 'ud', .3, .7), -29.5, .25)
    # voices of the tune
    M.put('ney', play(parse('-:6|-:6|A5:4/ G5:1 F5:1|E5:2 F5:1 D5:3~|D5:3 F5:2 G5:1|E5:4~ C5:2|D5:5 -:1|-:6|'), 'ney', e, n, r), -26, .7)
    M.put('kamancha', play(parse(REST8 + THEME_A + R16 + R12 + THEME_A2), 'kamancha', e, n, r, None, 1, centre=.08), -21.5, .45)
    vio = parse(REST8 + THEME_A + THEME_B + R12 + THEME_A2)
    x = play([v for v in vio if v[0] >= 16 * 6], 'violins', e, n, r, fill(64, [(0, .5), (16, .45), (23, .8), (24, 1), (39, 1), (52, 1), (66, 1)]), 6, .55, 8, .014) + .8 * play(up([v for v in vio if v[0] >= 24 * 6], -12), 'violins', e, n, r, None, 4, .4, 7, .014)
    M.put('violins', x, -22.5, .55)
    M.put('balaban', play(parse(REST8 + R16 + R16 + THEME_C + R12), 'balaban', e, n, r, None, 1, centre=-.05), -21.5, .55)
    q = strum([(48 * 6 + 0., 6., 74, ''), (49 * 6., 6., 70, ''), (50 * 6., 6., 69, ''), (51 * 6., 5.5, 73, '')], e, n, r, 'tar', -.3, .6, trem_from=5)
    M.put('tar trem', q, -29, .45, HP(200, 1))
    c = [v for i in (1, 2, 3) for v in cut(part(ch, i), 24, 40) + cut(part(ch, i), 52, 63)]; x = np.zeros((2, n))
    for i in (1, 2, 3): x += play(sorted(cut(part(ch, i), 24, 40) + cut(part(ch, i), 52, 64)), 'ah', e, n, r, None, 5, .7, 9, .025)
    M.put('choir', x, -25.5, .8)
    x = np.zeros((2, n))
    for i in (0, 1): x += play(sorted(cut(part(ch, i), 28, 40) + cut(part(ch, i), 52, 64)), 'horns', e, n, r, np.full(67, .62), 3, .4, 5, .015, centre=.25)
    M.put('horns', x, -27, .6)
    # hands on skins
    h = []
    for b in range(64):
        g = np.interp(b, [0, 4, 8, 24, 39, 40, 48, 52, 62, 63], [.25, .45, .6, .85, .85, .35, .6, .95, .95, .5]); o = b * 6
        h += [(o, 'dum', g, 0), (o + 2, 'tek', .45 * g, .25), (o + 3, 'dum', .6 * g, 0), (o + 4, 'tek', .75 * g, .25), (o + 5, 'tek', .35 * g, .2)]
        if b % 2: h += [(o + 2.5, 'tek', .28 * g, .25), (o + 5.5, 'tek', .42 * g, .25)]
        if b % 4 == 3: h += [(o + 4.5, 'dum', .5 * g, 0)]
    M.put('daf', hits(h, e, n, r), -27, .3)
    h = []
    for b in list(range(16, 40, 2)) + list(range(50, 64)): h += [(b * 6, 'taiko', .7 if b < 24 else .85, -.15)] + ([(b * 6 + 4.5, 'taiko', .4, .2), (b * 6 + 5, 'taiko', .5, .2)] if b % 4 == 2 or b > 51 else [])
    h += [(b * 6, 'big', .9, 0) for b in (24, 32, 52, 60)] + [(51 * 6 + j, 'taiko', .3 + .1 * j, (-.3, .3)[j % 2]) for j in range(6)]
    M.put('taiko', hits(h, e, n, r), -25, .5)
    x = sum(swell(r, n, b * 6 * e, 3., 2.5) for b in (24, 52)); M.put('swells', x, -33, .5)
    return M.master(ir=HALL()), 128

def battle():
    L = 80000 * 64; e = 80000 / 6 / SR; M = Mix(L, 202); r = M.r; n = M.n; ch = CHORDS
    g = np.array([.7, .75, .8, .9, .85, .9, 1, .9] + [1.] * 32 + [.6, .6, .7, .7, .7, .75, .8, .8, .85, .9, 1., 1.05] + [1.1] * 12 + [.8, .7, .7])
    # galloping low strings, 12 sixteenths grouped 3+3+2+2+2
    acc = [1, .5, .55, .95, .5, .55, .9, .5, .85, .5, .9, .6]; lo, hi = [], []
    for b, c in enumerate(ch):
        R = midi(ROOT[c]) + (12 if midi(ROOT[c]) < 36 else 0); q = 7 if c != 'D' else 7; tn = [0, 0, 0, 12, 0, 0, q, q, 0, 0, (1 if c in ('D', 'Dm') else 2) if b % 2 else 3 if c in ('D', 'Dm', 'Gm') else 4, 0]
        for j in range(12): lo.append((b * 6 + j * .5, .5, R + tn[j], '>' if acc[j] > .8 else ''))
        t = tones(c)
        if b >= 8 and not 40 <= b < 46:
            for j in range(12): hi.append((b * 6 + j * .5, .5, (t[2], t[3], t[2])[j % 3] + (12 if b >= 52 else 0) if j not in (10, 11) else t[3], '>' if acc[j] > .8 else ''))
    def acced(ev, inst, vo, w, c0):
        o = np.zeros((2, n))
        for loud in (0, 1): o += (1. if loud else .5) * play([(s, .499 if loud else .499, m, '') for s, d, m, f in ev if (f == '>') == bool(loud)], inst, e, n, r, g, vo, w, 6, .006, .62, c0)
        return o
    M.put('low strings', acced(lo, 'spicc', 4, .35, .1), -20.5, .22)
    M.put('high strings', acced(hi, 'spicv', 4, .45, -.2), -27, .35)
    M.put('bass', play(part(ch, -1), 'cellos', e, n, r, g, 3, .1, 4, .01), -23.5, .15, LP(700, 1))
    pd = np.zeros((2, n))
    for i in (1, 2, 3): pd += play(part(ch, i), 'violins', e, n, r, g * .9, 4, .6, 8, .02)
    M.put('pad', pd, -28, .5)
    br = parse('''-:6|-:6|D3:4 Eb3:1 D3:1|A2:3 C3:3|Bb2:3 F3:3|C3:3 G3:2 E3:1|D3:6|D3:4 -:2|
D3:3> A3:2 G3:1|F3:2 E3:1 D3:3|Bb2:3> F3:2 D3:1|Bb3:4 A3:1 F3:1|G3:3> E3:2 C3:1|E3:2 F3:1 G3:3|A3:3> F3:2 E3:1|D3:5 -:1|G3:3> Bb3:2 A3:1|D4:4 C4:1 Bb3:1|A3:5 G3:1|F3:2 G3:1 A3:3|Bb3:3> F3:3|G3:3 E3:3|D3:2 Eb3:1 D3:3|D3:4 -:2|
F3:4> -:2|F3:3 C3:3|C3:4> -:2|C3:3 G3:3|G3:4> -:2|G3:3 D3:3|Bb2:4> -:2|Bb2:3 F3:3|F3:3> A3:3|C4:4 A3:2|G3:3> E3:3|C3:3 E3:3|G3:3> D3:3|Bb2:3 F3:3|G3:2 F3:1 E3:3|D3:5 -:1|
D3:5> -:1|-:6|Eb3:3> D3:2 -:1|D3:5 -:1|G2:5> -:1|-:6|Eb3:3> G3:2 -:1|A3:5 -:1|Bb2:3> D3:3|G3:3 D3:3|A2:3> E3:3|A3:3 C#4:3|
D4:3> A3:3|F3:4 G3:1 F3:1|A3:3> C4:3|G3:4 A3:1 Bb3:1|D4:3> Bb3:3|A3:4 G3:1 F3:1|F3:3> D3:3|E3:4 F3:1 G3:1|A3:4> F3:2|D3:2 F3:1 Bb3:3|G3:3> E3:3|D3:5 -:1|''')
    x = play(br, 'horns', e, n, r, np.minimum(g, 1.05), 5, .45, 6, .01, centre=.12) + .7 * play(up(br, -12), 'horns', e, n, r, g * .95, 3, .25, 5, .01, centre=.12)
    M.put('brass', sat(x / np.abs(x).max() * 1.6, 1.2), -20.5, .4)
    zu = parse(REST8 + R16 + '''A5:1.5 G5:.5 F5:1 C5:3|F5:1 G5:.5 A5:.5 Bb5:1 A5:3~|G5:1.5 F5:.5 E5:1 C5:3|E5:1 F5:.5 G5:.5 A5:1 G5:3~|Bb5:1.5 A5:.5 G5:1 D5:3|G5:1 A5:.5 Bb5:.5 C6:1 Bb5:3~|A5:1 G5:1 F5:1 D5:3|F5:1 E5:1 D5:1 F5:3t|
A5:1.5 Bb5:.5 C6:1 A5:3|C6:1 D6:.5 C6:.5 A5:1 C6:3~|G5:1.5 A5:.5 Bb5:1 G5:3|E5:1 F5:.5 G5:.5 A5:1 G5:3~|Bb5:1 A5:1 G5:1 D5:3|F5:1 G5:.5 F5:.5 D5:1 F5:3|E5:1 F5:1 G5:1 E5:2 C5:1|D5:5t -:1|''')
    M.put('zurna', play(zu, 'zurna', e, n, r, None, 2, .12, 7, .008, centre=-.15), -25, .5, PK(2900, 1.2, -3))
    M.put('kamancha', play(parse(REST8 + R16 + R16 + '''A4:1.5/ Bb4:.5 A4:1 F4:3~|A4:1 G4:1 F4:1 D4:3|G4:1.5 F4:.5 Eb4:1 G4:3|F4:1 Eb4:1 D4:1 D4:3~|Bb4:1.5/ C5:.5 Bb4:1 G4:3~|D5:1 C5:1 Bb4:1 G4:3|Bb4:1.5 A4:.5 G4:1 Eb4:3|F4:1 G4:1 A4:4~|D5:1.5 Eb5:.5 D5:1 Bb4:3|D5:1 C5:1 Bb4:1 G4:3|C#5:1.5 D5:.5 C#5:1 A4:3~|E5:1 F5:1 E5:1 C#5:3t|''' + R12), 'kamancha', e, n, r, None, 2, .1, 6, .006), -23, .4)
    th = parse(REST8 + R16 + R16 + R12 + THEME_A2); M.put('violins', play(th, 'violins', e, n, r, None, 6, .5, 8, .01) + .8 * play(up(th, -12), 'violins', e, n, r, None, 4, .4, 8, .01), -22.5, .5)
    x = np.zeros((2, n))
    for i in (0, 1, 2, 3): x += play(sorted([(b * 6., 1.2, tones(ch[b])[i], '>') for b in range(24, 40, 2)] + [(b * 6. + j, d, tones(ch[b])[i], '>') for b in range(40, 48) for j, d in ((0, 1.), (1.5, 1.), (3, 1.4))] + cut(part(ch, i), 48, 64)), 'ah', e, n, r, g, 6, .75, 10, .012)
    M.put('choir', x, -23.5, .6)
    # drums
    h = []; k = []
    for b in range(64):
        o = b * 6; v = g[b]; full = b >= 8
        for j in range(12):
            a = acc[j]; ghost = .3 if a < .7 else .75
            if b >= 2 and (full or a > .8): h.append((o + j * .5, 'nagd' if j in (0, 3) else 'nag', ghost * v, .3 if j % 2 else .15))
        if b % 4 == 3: h += [(o + 4 + j / 3, 'nag', (.4 + .1 * j) * v, .25) for j in range(6)]
        h += [(o + 2, 'tek', .5 * v, -.35), (o + 5, 'tek', .55 * v, -.35), (o + 3, 'clack', .5 * v, -.5)]
        k += [(o, 'taiko', 1. * v, -.12), (o + 1.5, 'taiko', .62 * v, .22), (o + 3, 'taiko', .85 * v, -.12), (o + 4, 'taiko', .55 * v, .22), (o + 5, 'taiko', .7 * v, .22)]
        if b % 4 == 3: k += [(o + 5.5, 'taiko', .7 * v, -.3), (o + 4.5, 'taiko', .6 * v, .3)]
        if b % 8 == 0 or b in (28, 36, 44, 60): k.append((o, 'big', 1., 0))
    k += [(51 * 6 + j * .5, 'taiko', .35 + .055 * j, (-.35, .35)[j % 2]) for j in range(12)]
    M.put('naghara', hits(h, e, n, r, .003), -24, .22, HP(90, 1)); M.put('taiko', hits(k, e, n, r, .003), -19.5, .32)
    M.put('swells', sum(swell(r, n, b * 6 * e, 2.2, 2.2) for b in (8, 24, 40, 52)), -30, .4)
    return M.master(ir=HALL(), wetg=.75), 128

def menu():
    B = 120000; N = 32; L = B * N; e = B / 6 / SR; M = Mix(L, 303, 11.); r = M.r; n = M.n
    ch = 'Dm Dm Bb Bb Gm Gm A A Dm Dm F F Gm Eb A Dm Bb Bb F F Gm Gm Dm Dm Gm Dm Eb A Dm Dm Dm Dm'.split(); assert len(ch) == N
    pad = fill(N, [(0, .5), (4, .7), (8, .75), (14, .9), (16, 1.), (23, 1.), (26, .8), (28, .6), (32, .5), (34, .5)]); x = np.zeros((2, n))
    for i, (c, w) in enumerate(((-.3, .3), (.1, .3), (-.1, .45), (.25, .4))): x += play(part(ch, i), 'cellos' if i < 2 else 'violins', e, n, r, pad, 4, w, 6, .03, centre=c)
    M.put('pad', x, -23.5, .6); M.put('bass', play(part(ch, -1), 'cellos', e, n, r, pad, 3, .12, 4, .02), -24.5, .25, LP(700, 1))
    M.put('drone', play([(b * 6., 12., midi(m), '') for b in range(0, N, 2) for m in ('D2', 'A2', 'D3')], 'cellos', e, n, r, fill(N, [(0, 1), (8, .7), (16, .4), (24, .6), (32, 1), (34, 1)]), 2, .5, 5, .04), -28, .5)
    ev = []
    for b, c in enumerate(ch):
        t = tones(c); R = midi(ROOT[c]) + 12; k = [(0, R), (1, t[1]), (2, t[2]), (3, t[3]), (4, t[2]), (5, t[1])]
        if b % 4 == 3: k = [(0, R), (1.5, t[1]), (2, t[2]), (2.5, t[3]), (3, t[3] + (1 if t[3] % 12 in (4, 9) else 2)), (3.5, t[3]), (4, t[2])]
        ev += [(b * 6 + j, 2.4, m, '>' if j == 0 else '') for j, m in k]
    M.put('tar', strum(ev, e, n, r, 'ud', -.3, .6, dyn=fill(N, [(0, .8), (16, 1), (28, .8), (34, .8)]), loose=.012), -25, .45)
    top = parse('-:6|-:6|-:6|-:4 D5:.5 C5:.5 Bb4:1~|' + '-:6|' * 4 + 'A5:2~ F5:1 E5:2 D5:1|-:6|C5:2 F5:1 A5:3~|' + '-:6|' * 5 + 'D5:1 F5:1 Bb5:4~|-:6|C5:1 F5:1 A5:4~|-:6|' + '-:6|' * 8 + 'A5:2~ G5:1 F5:2 E5:1|D5:6|A4:2 D5:4~|-:6|')
    M.put('tar solo', strum(top, e, n, r, 'tar', .32, .6, trem_from=3., loose=.012), -27.5, .55, HP(180, 1))
    M.put('balaban', play(parse('''-:6|-:6|D4:3/ F4:2 G4:1|F4:5~ -:1|G4:3/ A4:2 Bb4:1|A4:2 G4:1 F4:2 G4:1|E4:3 F4:1 E4:1 C#4:1|E4:5~ -:1|
A4:4/ G4:1 F4:1|D4:2 E4:1 F4:3~|A4:3 C5:2 Bb4:1|A4:5~ -:1|Bb4:3 A4:2 G4:1|G4:2 F4:1 Eb4:3|E4:2 F4:1 E4:2 C#4:1|D4:5~ -:1|''' + '-:6|' * 8 + '''D5:3/ C5:1 Bb4:2~|A4:4 G4:1 F4:1|G4:2 F4:1 Eb4:3~|E4:3 C#4:3|D4:6|-:6|-:6|-:6|'''), 'balaban', e, n, r), -20.5, .65)
    k = parse('-:6|' * 16 + '''D5:3/ F5:3|Bb5:4~ A5:1 G5:1|A5:3 C6:2 Bb5:1|A5:5~ -:1|G5:2 A5:1 Bb5:2 D6:1|C6:2 Bb5:1 A5:2 G5:1|A5:3 F5:2 E5:1|D5:5~ -:1|''' + '-:6|' * 8)
    M.put('kamancha', play(k, 'kamancha', e, n, r, centre=.1), -21, .6); M.put('violins', play(up(k, 0), 'violins', e, n, r, np.full(35, .75), 6, .6, 8, .03) + .7 * play(up(k, -12), 'violins', e, n, r, np.full(35, .7), 4, .4, 8, .03), -24, .7)
    x = np.zeros((2, n))
    for i in (1, 2, 3): x += play(sorted(cut(part(ch, i), 8, 16) + cut(part(ch, i), 28, 32)), 'oo', e, n, r, None, 5, .7, 9, .04) + 1.3 * play(cut(part(ch, i), 16, 24), 'ah', e, n, r, np.full(35, .85), 6, .7, 9, .03)
    M.put('choir', x, -25.5, .85)
    x = np.zeros((2, n))
    for i in (0, 1): x += play(cut(part(ch, i), 16, 24), 'horns', e, n, r, np.full(35, .55), 3, .4, 5, .02, centre=.25)
    M.put('horns', x, -27, .7)
    h = []
    for b in range(N):
        v = np.interp(b, [0, 8, 16, 23, 24, 31], [.3, .5, .85, .85, .5, .35]); o = b * 6
        h += [(o, 'dum', v, 0), (o + 3, 'dum', .45 * v, 0), (o + 4, 'tek', .4 * v, .3), (o + 5, 'tek', .25 * v, .3)] + ([(o + 5.5, 'tek', .3 * v, .3)] if b % 2 else [])
    M.put('daf', hits(h, e, n, r, .008), -30, .5)
    M.put('taiko', hits([(b * 6, 'taiko', .6 if b < 16 else .8, 0) for b in range(8, 28, 2)] + [(b * 6 + 5, 'taiko', .4, .2) for b in range(17, 24, 2)] + [(b * 6, 'big', .8, 0) for b in (0, 16, 20, 28)], e, n, r, .006), -26.5, .6)
    M.put('swells', swell(r, n, 16 * 6 * e, 4., 3.), -33, .6)
    return M.master(ir=reverb_ir(rng(78), 3.8, .035, 1.25, .3, .08, .4, 6500)), 128

def stinger():
    e = 80000 / 6 / SR; M = Mix(S(4.2), 404, 2.6); r = M.r; n = M.n
    M.put('drums', hits([(0, 'big', 1.1, 0), (0, 'taiko', 1., -.1), (1.5, 'taiko', .7, .2), (2, 'taiko', .8, -.2), (3, 'big', 1., 0), (3, 'taiko', 1.1, .1)], e, n, r), -17, .5)
    x = play(parse('D3:3> A3:9>', 12), 'horns', e, n, r, None, 5, .4, 6, .008) + .8 * play(parse('D2:12>', 12), 'horns', e, n, r, None, 4, .3, 6, .008) + .8 * play(parse('A3:3 D4:9>', 12), 'horns', e, n, r, None, 4, .4, 6, .01); M.put('brass', x, -19, .6)
    x = sum(play([(3., 8., m, '')], 'ah', e, n, r, None, 6, .7, 9, .015) for m in (57, 62, 65, 69)); M.put('choir', x, -21, .8)
    ev = [(3 + j * .22, 3., m, '') for j, m in enumerate((50, 57, 62, 65, 69, 74))]; M.put('tar', strum(ev, e, n, r, 'tar', -.2, .9), -24, .5)
    M.put('swell', swell(r, n, 3 * e, .8, 2.5), -28, .5)
    y = M.master(-15.5, False, HALL()); return fade(y[:, :S(6.2)], .001, 2.2), 96

if __name__ == '__main__':
    for w in sys.argv[1:] or ['menu', 'explore', 'battle', 'stinger']:
        print(w); x, k = globals()[w](); name = 'ui_start' if w == 'stinger' else 'music_' + w
        print(name, x.shape[-1] / SR, 's', save(name, x, k, w != 'stinger') // 1024, 'KB', lufs(x), flush=True)
