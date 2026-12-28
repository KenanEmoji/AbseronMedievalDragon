"""All sound effects. `python3 sfx.py [name-prefix ...]` renders to public/audio."""
import sys, json, time
from dsp import *

IR = {}
def room(kind):
    if kind not in IR:
        r = rng(900)
        IR[kind] = {
            'open': lambda: reverb_ir(r, 1.5, .03, 1.3, .25, .06, .15, 5000),    # outdoors, soft
            'valley': lambda: reverb_ir(r, 3.4, .09, 1.5, .18, .18, .1, 3200),   # long, dark, far cliffs
            'yard': lambda: reverb_ir(r, .7, .008, 1.2, .5, .01, 1., 9000),      # between houses
        }[kind]()
    return IR[kind]
def wet(x, kind, g, tail=None):
    """stereo x + g * reverb; cut to len + tail seconds"""
    x = np.atleast_2d(x); y = conv(x, room(kind)); n = x.shape[-1] + S(tail if tail is not None else 1.)
    y = y[:, :n] * g; y[:, :x.shape[-1]] += x; return y
def mono(x): return x.mean(0) if x.ndim == 2 else x
SFX = {}
def sfx(name, kbps, loop=False, peak=.84, var=1):
    def d(fn): SFX[name] = (fn, kbps, loop, peak, var); return fn
    return d

# ================= dragon: fire =================
def flame(r, n, circ=True, ch=2, throat=1.):
    """body of a big jet of burning gas"""
    o = np.zeros((ch, n))
    gust = np.exp(.28 * drift(r, n, 7, circ) + .16 * drift(r, n, 19, circ)); slow = np.exp(.18 * drift(r, n, 1.2, circ))
    core = None
    for c in range(ch):
        a = noise(r, n, mul(BP(32, 130, 3), PINK(.5)), circ) * np.exp(.35 * drift(r, n, 12, circ))
        b = noise(r, n, mul(BP(120, 750, 2), PINK(.8), PK(210, 2.2, 6), PK(430, 3, 5)), circ) * np.exp(.42 * drift(r, n, 26, circ))
        m = noise(r, n, mul(BP(600, 2600, 2), PINK(.9), PK(1150, 2.5, 5)), circ) * np.exp(.4 * drift(r, n, 38, circ))
        h = noise(r, n, mul(BP(2600, 12000, 1), PINK(1.)), circ) * np.exp(.5 * drift(r, n, 55, circ))
        # slow turbulence tears holes in the upper bands
        tear = np.exp(.5 * drift(r, n, 9, circ))
        x = 1.05 * a + 1.0 * b * gust + .40 * m * gust * tear + .13 * h * tear * gust
        o[c] = x * slow
    if ch == 2: mid = o.mean(0); o = .62 * o + .5 * mid        # keep the low end centred
    return o
def throat_growl(r, n, f0, drive=2.2):
    g = growl(r, f0, .07, .45, 7, 1.1)
    w = drift(r, n, 3)
    y = .9 * vf(g, 190 * np.exp(.12 * w), 3) + vf(g, 430 * np.exp(.15 * w), 4) + .7 * vf(g, 860 * np.exp(.12 * drift(r, n, 4)), 5) + .35 * vf(g, 1700., 5)
    y = y / np.sqrt(np.mean(y ** 2)); return sat(y * .5, drive)
@sfx('breath_loop', 96, True)
def breath_loop(r, v):
    n, m = S(6.4), S(.7); o = flame(r, n)
    f0 = 52 * np.exp(.10 * drift(r, n + m, 2.2) + .03 * drift(r, n + m, 14))
    g = xloop(throat_growl(r, n + m, f0), n) * np.exp(.2 * drift(r, n, 5, True))
    k = crackle(r, n, 55, True, 700, 6000, 1.3, (.001, .008))
    o = .75 * o + .5 * g + 1.8 * pan(k, .1)
    return sat(o * .22, 1.2)
@sfx('breath_start', 96)
def breath_start(r, v):
    n = S(1.7); t = T(n); o = np.zeros((2, n)); ig = .17
    # short gulp of air rising in pitch, then ignition whoomp and the jet
    inh = vf(noise(r, n), 300 + 2600 * np.clip(t / ig, 0, 1) ** 2, 1.4) * env(n, [(0, 0), (.13, 1), (.18, .2), (.22, 0)], 1.5)
    gr = throat_growl(r, n, 40 + 34 * np.exp(-((t - .2) / .18) ** 2)) * env(n, [(0, 0), (.08, .5), (.2, 1), (.6, .55), (1.3, .3), (1.7, 0)])
    i = S(ig); m = n - i; tt = T(m)
    boom = np.sin(TAU * (44 * tt + 70 * .05 * (1 - np.exp(-tt / .05)))) * expenv(m, .006, .22)
    puff = vf(noise(r, m), 160 + 3800 * np.exp(-tt / .09), .8, 0) * expenv(m, .012, .16)
    fl = flame(r, n, False) * env(n, [(0, 0), (ig, 0), (ig + .07, 1.35), (.55, 1), (1.05, .85), (1.7, 0)])
    o += .75 * fl + .5 * gr + .35 * pan(inh, 0)
    add(o, pan(.85 * boom + .75 * puff, 0), i)
    add(o, pan(crackle(r, m, 90, False, 800, 7000, 1.3) * np.exp(-tt / .5), 0), i, .9)
    return sat(o * .46, 1.5)
@sfx('breath_tail', 80)
def breath_tail(r, v):
    n = S(2.4); t = T(n)
    fl = flame(r, n, False); lo = np.stack([vf(fl[c], 180 + 7000 * np.exp(-t / .28), .7, 0) for c in range(2)]) * np.exp(-t / .42)
    ex = noise(r, n, mul(BP(260, 2400), PK(620, 3, 8))) * env(n, [(0, 0), (.25, .3), (.55, .6), (1.6, .08), (2.4, 0)], 1.4) * np.exp(.3 * drift(r, n, 20))
    gr = throat_growl(r, n, 48 * np.exp(-t * .28)) * env(n, [(0, .8), (.4, .55), (1.4, .1), (2.4, 0)], 1.3)
    k = crackle(r, n, 40, False, 900, 7000, 1.3) * np.exp(-t / .8)
    return wet(fade(sat((.8 * lo + .16 * ex + .4 * gr + .9 * k) * .5, 1.4), .002, .5), 'open', .12, .6)

# ================= dragon: body =================
def whoosh(r, n, t0, w, lo, hi, q=1.1):
    """air pushed by a wing: noise whose band climbs with the stroke and falls after it"""
    t = T(n); s = np.exp(-((t - t0) / (w * np.where(t < t0, .75, 1.35))) ** 2)
    fc = lo + (hi - lo) * s ** 1.3
    a = vf(noise(r, n, PINK(.25)), fc, q) + .5 * vf(noise(r, n), fc * 2.1, 1.2) * s
    return a * s
@sfx('flap', 64, var=5)
def flap(r, v):
    n = S(1.05); t = T(n); t0 = r.uniform(.25, .30); w = r.uniform(.12, .15); o = np.zeros((2, n))
    hi = r.uniform(420, 560)
    for c in range(2): o[c] += .95 * whoosh(r, n, t0 + r.uniform(-.012, .012), w, 90, hi)
    o += .8 * whoosh(r, n, t0, w * .9, 70, hi * .8)
    # membrane rippling: noise chopped at 20-34 Hz as the skin snaps taut and slackens
    rip = .5 + .5 * np.sin(TAU * np.cumsum(np.interp(t, [0, t0, t0 + .4], [18, 36, 20])) / SR + r.uniform(0, 6))
    lea = noise(r, n, mul(BP(350, 2600), PK(900, 2, 6))) * rip ** 3 * np.exp(-((t - t0 - .07) / .13) ** 2)
    # skin snaps taut: a dull cloth crack, then the chest thump
    i = S(t0 - .03); m = n - i; tt = T(m)
    snap = noise(r, m, BP(180, 1700)) * expenv(m, .003, .022)
    th = np.sin(TAU * (43 * tt + 45 * .04 * (1 - np.exp(-tt / .04))) + .4) * expenv(m, .012, .13) + .5 * noise(r, m, BP(40, 150, 3)) * expenv(m, .02, .12)
    o += pan(.42 * lea, r.uniform(-.2, .2)); add(o, pan(.35 * snap + 1.15 * th, 0), i)
    cr = crackle(r, n, 70, False, 500, 2200, 1.8, (.002, .006)) * np.exp(-((t - t0 - .15) / .15) ** 2)
    o += .25 * cr
    return fade(sat(o * .42, 1.3), .02, .2)
@sfx('takeoff', 72)
def takeoff(r, v):
    n = S(2.3); t = T(n); o = np.zeros((2, n))
    add(o, land_core(r, .55), 0, .7)
    for c in range(2): o[c] += 1.2 * whoosh(r, n, .55 + .02 * c, .26, 70, 620) + .7 * whoosh(r, n, .52, .2, 60, 300)
    rip = .5 + .5 * np.sin(TAU * np.cumsum(np.interp(t, [0, .5, 1.2], [14, 32, 16])) / SR)
    o += .45 * noise(r, n, mul(BP(300, 2400), PK(800, 2, 5))) * rip ** 3 * np.exp(-((t - .62) / .22) ** 2)
    i = S(.48); m = n - i; tt = T(m); add(o, pan(np.sin(TAU * (38 * tt + 2.4 * (1 - np.exp(-tt / .05)))) * expenv(m, .015, .22), 0), i, 1.1)
    o += .35 * whoosh(r, n, 1.25, .3, 100, 350)
    o += .10 * noise(r, n, BP(1500, 9000), ch=2) * env(n, [(0, 0), (.35, 1), (.9, .6), (2.3, 0)], 1.5) * np.exp(.5 * drift(r, n, 14))
    return wet(fade(sat(o * .42, 1.3), .002, .4), 'open', .15, .4)
def land_core(r, size=1.):
    n = S(1.6); tt = T(n)
    th = np.sin(TAU * ((36 / size ** .3) * tt + 60 * .045 * (1 - np.exp(-tt / .045)))) * expenv(n, .002, .26 * size)
    b = noise(r, n, mul(BP(35, 420, 2), PINK(.6))) * expenv(n, .002, .12 * size)
    slap = noise(r, n, BP(200, 2600, 1)) * expenv(n, .001, .03)
    grit = crackle(r, n, 260, False, 700, 5000, 1.5, (.001, .005)) * expenv(n, .02, .28 * size)
    dust = noise(r, n, BP(700, 5000, 1)) * expenv(n, .05, .35 * size)
    return pan(sat(1.1 * th + .9 * b, 1.6) + .3 * slap + .5 * grit + .07 * dust, 0)
@sfx('land', 72, var=2)
def land(r, v):
    n = S(2.); o = np.zeros((2, n)); add(o, land_core(r, 1.), 0); add(o, land_core(r, .6), S(r.uniform(.11, .15)), .55); add(o, land_core(r, .5), S(r.uniform(.24, .3)), .35)
    o += .5 * whoosh(r, n, .2, .2, 80, 400)
    x = throat_growl(r, n, 50 * np.exp(-T(n) * .5)) * env(n, [(0, 0), (.1, .5), (.5, .25), (1.1, 0)]); o += .22 * x
    return wet(fade(sat(o * .5, 1.3), .001, .4), 'open', .16, .4)
@sfx('step', 56, var=4)
def step(r, v):
    n = S(.75); tt = T(n)
    th = np.sin(TAU * (48 * tt + 40 * .03 * (1 - np.exp(-tt / .03)))) * expenv(n, .004, .10)
    b = noise(r, n, mul(BP(50, 500), PINK(.6))) * expenv(n, .003, .06)
    claws = np.zeros(n)
    for _ in range(4): add(claws, noise(r, S(.06), BP(900, 5200, 1)) * np.exp(-T(S(.06)) / .008), S(r.uniform(.0, .07)), r.uniform(.3, 1))
    grit = crackle(r, n, 260, False, 1000, 6000, 1.6) * expenv(n, .03, .13)
    return fade(sat((1. * th + .8 * b + .18 * claws + .5 * grit) * .6, 1.3), .001, .15)

# ================= dragon: voice =================
def voice(r, n, f0, amp, vowel, jit=.05, sub=.4, breath=.7, drive=2.5, size=1., sharp=7):
    """huge-throat growl. vowel(t 0..1) in 0 closed 'oo' .. 1 open 'aa'"""
    g = growl(r, f0, jit, sub, sharp, breath)
    F0 = np.array([150, 330, 900, 1700, 2700]) * size; F1 = np.array([330, 640, 1250, 2100, 3300]) * size
    G = [1.1, 1., .62, .38, .2]; y = np.zeros(n)
    for k in range(5):
        fc = (F0[k] + (F1[k] - F0[k]) * vowel) * np.exp(.03 * drift(r, n, 9)); y += G[k] * vf(g, fc, 5.5 + k)
    y /= np.sqrt(np.mean(y ** 2)) + 1e-9
    rough = 1 + .3 * np.sin(TAU * np.cumsum(27 * np.exp(.15 * drift(r, n, 6))) / SR)
    return sat(y * amp * rough * .55, drive)
def scream_layer(r, n, f0, amp, drive=2.):
    """tearing upper register: two detuned FM voices, noisy, band-limited"""
    y = np.zeros(n)
    for d in (1., 1.496, .749):
        f = f0 * d * np.exp(.018 * drift(r, n, 24))
        ch = np.clip(.35 + .5 * drift(r, n, 5), 0, 1.2)          # the voice breaks into chaos and back, as real screams do
        p = TAU * np.cumsum(f) / SR; mod = 1.5 * np.sin(p * .5 + 1) + ch * drift(r, n, 130)
        y += np.sin(p + mod) + .55 * np.sin(2 * p + 1.3 * mod) + .3 * np.sin(3 * p + 1.1 * mod)
    y = y * (1 + .3 * noise(r, n, LP(700)))
    return sat(shape(y, mul(BP(350, 3600, 1), PK(1100, 1.5, 5))) * amp * .4, drive)
def roar_mix(r, dur, f, k=1.):
    n = S(dur); t = T(n); u = t / dur
    A = env(n, [(0, 0), (.05, .35), (.22 * k, 1), (.55 * dur, .92), (.8 * dur, .4), (dur, 0)], 1.2) * np.exp(.12 * drift(r, n, 8))
    f0 = f * np.interp(u, [0, .1, .25, .55, 1], [.62, 1.15, 1.25, 1., .5]) * np.exp(.035 * drift(r, n, 5) + .02 * drift(r, n, 17))
    vw = np.interp(u, [0, .15, .5, 1], [.1, .95, .8, .0])
    lo = voice(r, n, f0, A, vw, .022, .45, .35, 1.7, .85)
    lo2 = voice(r, n, f0 * .5, A, vw * .7, .04, .3, .5, 1.8, .62)
    mid = voice(r, n, f0 * 2, A ** 1.3, vw, .015, .4, .4, 1.5, 1.12, 5)
    top = scream_layer(r, n, f0 * 5.1, A ** 2 * np.interp(u, [0, .12, .45, .7, 1], [0, 1, .7, .2, 0]))
    air = noise(r, n, mul(BP(500, 6500, 1), PINK(.7), PK(1300, 2, 5))) * A * np.exp(.35 * drift(r, n, 32))
    subl = shape(sat(lo2, 2), LP(75, 3)) + .5 * noise(r, n, BP(30, 85, 3)) * A
    o = np.stack([lo + .30 * noise(r, n, BP(300, 3000)) * A * .25, lo.copy()]) * .8
    o += .55 * lo2 + .8 * subl
    o += pan(.55 * mid, -.25) + pan(.55 * np.roll(mid, S(.011)), .25) + pan(.75 * top, .1) + .10 * air
    return o
@sfx('roar', 96, var=2)
def roar(r, v):
    o = roar_mix(r, [3.3, 2.9][v], [66, 58][v]); n = o.shape[-1]
    o = fade(sat(o * .36, 1.3), .004, .3); out = np.zeros((2, n + S(3.2)))
    far = echo(o, [(.42, .30, 1700), (.78, .20, 1100), (1.27, .13, 800), (1.9, .07, 600)], out.shape[-1]); far[:, :n] -= o
    out[:, :n] += o; out += np.stack([far[0], np.roll(far[1], S(.031))]) * .8
    w = conv(o, room('valley')); k = min(out.shape[-1], w.shape[-1]); out[:, :k] += .26 * w[:, :k]
    return fade(out, .003, 1.2)
@sfx('roar_short', 80, var=2)
def roar_short(r, v):
    o = fade(sat(roar_mix(r, [1.25, 1.05][v], [74, 64][v], .6) * .5, 1.4), .004, .15)
    return fade(wet(echo(o, [(.38, .2, 1400), (.7, .1, 900)], o.shape[-1] + S(.7)), 'valley', .2, .9), .003, .6)
@sfx('hurt', 72, var=2)
def hurt(r, v):
    n = S([.95, .8][v]); u = T(n) / T(n)[-1]; A = env(n, [(0, 0), (.04, 1), (.3, .7), (n / SR, 0)], 1.3)
    f0 = [105, 92][v] * np.interp(u, [0, .12, .4, 1], [.8, 1.5, 1.05, .55]) * np.exp(.05 * drift(r, n, 12))
    o = voice(r, n, f0, A, np.interp(u, [0, .2, 1], [.3, 1, .2]), .08, .5, 1., 2.6) + .5 * voice(r, n, f0 * .5, A, .3 * np.ones(n), size=.7) + .55 * scream_layer(r, n, f0 * 5.5, A ** 1.5)
    return wet(fade(sat(pan(o, 0) * .5, 1.3), .003, .1), 'open', .22, .6)

# ================= burning =================
def fire_body(r, n, circ=True, big=1.):
    a = noise(r, n, mul(BP(40, 260, 2), PINK(.9)), circ) * np.exp(.45 * drift(r, n, 6, circ) + .25 * drift(r, n, 15, circ))
    b = noise(r, n, mul(BP(220, 1300, 1), PINK(1.)), circ) * np.exp(.55 * drift(r, n, 9, circ))
    h = noise(r, n, mul(BP(1500, 9000, 1), PINK(.6)), circ) * np.exp(.6 * drift(r, n, 12, circ))
    # flame flutter: soft periodic buffeting, irregular in rate
    fl = np.clip(drift(r, n, 11, circ), 0, None) ** 1.5
    return big * (.9 * a * (1 + .7 * fl) + .33 * b) + .055 * h
def woodpop(r):
    n = S(.12); f = r.uniform(350, 1100); m = np.array([1, 1.7, 2.6, 3.9, 5.3]) * f
    x = modal(n, m * r.uniform(.95, 1.05, 5), [1, .8, .6, .4, .3], r.uniform(.004, .012, 5), r) + 1.1 * noise(r, n, BP(700, 7000)) * np.exp(-T(n) / .003)
    return norm(x)
@sfx('burn_a', 72, True)
def burn(r, v, dur=9.):
    n = S(dur); gate = np.clip(.35 + .45 * drift(r, n, 1.6, True), .05, 1)
    y = .19 * fire_body(r, n)
    y += 1.0 * crackle(r, n, 42, True, 900, 9000, 1.35, (.0006, .004), gate) + .35 * crackle(r, n, 160, True, 2000, 11000, 1.9, (.0004, .0015), gate)
    for _ in range(int(dur * 1.7)): add(y, woodpop(r), int(r.integers(0, n)), .28 * r.random() ** 1.6 + .08, True)
    return sat(y, .9)
@sfx('burn_b', 72, True)
def burn_b(r, v): return burn(r, v, 7.3)
@sfx('ignite', 64, var=3)
def ignite(r, v):
    n = S(1.7); t = T(n); pk = r.uniform(.09, .15); e = env(n, [(0, 0), (pk, 1), (pk + .25, .5), (1.1, .16), (1.7, 0)], 1.4)
    w = vf(noise(r, n, PINK(.4)), 130 + 2400 * np.exp(-((t - pk) / .12) ** 2) + 250 * e, .8, 0)
    b = np.sin(TAU * (52 * t + 1.3 * (1 - np.exp(-t / .07)))) * expenv(n, .03, .16)
    y = 1. * w * e + .8 * b + .35 * fire_body(r, n, False) * e + crackle(r, n, 60, False, 900, 8000, 1.3) * env(n, [(0, 0), (.1, 1), (1.7, .2)])
    return wet(fade(sat(y * .55, 1.3), .003, .4), 'open', .1, .2)

# ================= destruction =================
def crack(r, size=1.):
    """a beam snapping: a rip of small breaks running into one big one"""
    n = S(.5); y = np.zeros(n); k = r.integers(5, 12); at = np.sort(r.uniform(0, .09, k)); at[-1] = .1
    for i, a in enumerate(at):
        m = S(.2); f = r.uniform(140, 420) / size * np.array([1, 1.62, 2.41, 3.3, 4.7, 6.4])
        b = modal(m, f, [1, .8, .7, .5, .4, .3], r.uniform(.008, .035, 6) * size, r) + 1.6 * noise(r, m, BP(500, 6500, 1)) * np.exp(-T(m) / r.uniform(.003, .009))
        add(y, norm(b), S(a), 1. if i == k - 1 else r.uniform(.15, .5))
    return norm(y)
def plank(r, size=1.):
    n = S(.3); f = r.uniform(170, 520) / size
    x = modal(n, f * np.array([1, 2.76, 5.4, 8.9]) * r.uniform(.97, 1.03, 4), [1, .6, .35, .2], np.array([.045, .025, .014, .008]) * size, r, .05) + .7 * noise(r, n, BP(300, 4500, 1)) * np.exp(-T(n) / .006)
    return norm(x)
def rock(r, size=1.):
    n = S(.45); f = r.uniform(110, 330) / size
    x = modal(n, f * np.array([1, 1.47, 2.09, 2.9, 3.8, 5.2]) * r.uniform(.94, 1.06, 6), [1, .8, .7, .5, .4, .25], r.uniform(.012, .035, 6) * size ** .5, r, .15, .02)
    x += 1.3 * noise(r, n, mul(BP(120, 3800, 1), PINK(.6))) * np.exp(-T(n) / (.018 * size ** .5))
    return norm(x)
def creak(r, n, f):
    """wood under load: stick-slip pulses through body resonances"""
    y = growl(r, f, .25, .5, 14, .6); return norm(.8 * vf(y, 420., 9) + vf(y, 760., 11) + .8 * vf(y, 1300., 12) + .5 * vf(y, 2300., 10))
def rumble(r, n, e, lo=28, hi=160):
    return noise(r, n, mul(BP(lo, hi, 2), PINK(.6))) * e * np.exp(.35 * drift(r, n, 9))
@sfx('collapse_wood', 72, var=3)
def collapse_wood(r, v):
    n = S(3.6); o = np.zeros((2, n)); t = T(n); m = S(.75)
    cr = creak(r, m, np.interp(T(m), [0, .7], [38, 95]) * np.exp(.2 * drift(r, m, 8))) * env(m, [(0, 0), (.3, .6), (.65, 1), (.75, 0)]); o[:, :m] += .28 * cr
    for a in np.sort(r.uniform(.3, 1.25, 5)): add(o, pan(crack(r, r.uniform(.8, 1.7)), r.uniform(-.6, .6)), S(a), r.uniform(.4, .9))
    fall = env(n, [(0, 0), (.55, .1), (.95, 1), (1.6, .75), (2.4, .2), (3.6, 0)], 1.2)
    o += pan(.55 * rumble(r, n, fall), 0)
    for _ in range(46):
        a = .75 + r.gamma(2.2, .36)
        if a < 3.2: add(o, pan(plank(r, r.uniform(.7, 2.2)), r.uniform(-.8, .8)), S(a), .55 * np.exp(-(a - .75) * .7) * r.uniform(.2, 1))
    for a, g in ((.95, 1.), (1.32, .7)):
        q = S(1.); tt = T(q); add(o, pan(np.sin(TAU * (46 * tt + 1.6 * (1 - np.exp(-tt / .04)))) * expenv(q, .004, .16) + .6 * noise(r, q, BP(60, 600)) * expenv(q, .003, .09), 0), S(a + r.uniform(-.05, .05)), .8 * g)
    o += .10 * noise(r, n, BP(500, 5000, 1), ch=2) * fall
    o += 1.1 * pan(crackle(r, n, 130, False, 900, 6000, 1.4), .2) * fall
    return wet(fade(sat(o * .55, 1.4), .003, .5), 'yard', .16, .3)
@sfx('collapse_stone', 80, var=3)
def collapse_stone(r, v):
    n = S(4.6); o = np.zeros((2, n))
    fall = env(n, [(0, .1), (.12, .7), (.8, 1), (1.8, .8), (3., .25), (4.6, 0)], 1.2)
    o += pan(.95 * rumble(r, n, fall, 24, 130), 0) + .30 * np.stack([rumble(r, n, fall, 120, 700) for _ in range(2)])
    for _ in range(26):
        a = r.gamma(2.4, .42)
        if a < 3.6: add(o, pan(rock(r, r.uniform(1.6, 4.)), r.uniform(-.7, .7)), S(a), .85 * np.exp(-a * .35) * r.uniform(.3, 1))
    for _ in range(120):
        a = .2 + r.gamma(2.6, .55)
        if a < 4.2: add(o, pan(rock(r, r.uniform(.35, 1.2)), r.uniform(-.9, .9)), S(a), .30 * np.exp(-a * .4) * r.uniform(.15, 1))
    for a, g in ((.03, .8), (.62, 1.), (1.25, .8)):
        q = S(1.4); tt = T(q); add(o, pan(np.sin(TAU * (33 * tt + 2.2 * (1 - np.exp(-tt / .06)))) * expenv(q, .005, .3), 0), S(a + r.uniform(0, .08)), .95 * g)
    late = env(n, [(0, 0), (.6, .7), (2., 1), (3.4, .5), (4.6, 0)])
    o += pan(1.3 * crackle(r, n, 260, False, 600, 5200, 1.6, (.001, .006)), -.1) * late + .09 * noise(r, n, mul(BP(700, 6000, 1), PINK(.5)), ch=2) * late
    return wet(fade(sat(o * .5, 1.5), .002, .8), 'open', .2, .4)

# ================= fireball =================
@sfx('fireball_launch', 80, var=2)
def fireball_launch(r, v):
    n = S(1.9); t = T(n); o = np.zeros((2, n))
    b = np.sin(TAU * (42 * t + 95 * .055 * (1 - np.exp(-t / .055)))) * expenv(n, .003, .2)
    p = vf(noise(r, n, PINK(.3)), 220 + 6500 * np.exp(-t / .07), .8, 0) * expenv(n, .004, .13)
    e = env(n, [(0, 0), (.06, 1), (.5, .55), (1.9, 0)], 1.6)
    for c in range(2): o[c] += .8 * vf(flame(r, n, False, 1)[0], 350 + 5000 * np.exp(-t / .35), .7, 0) * e
    g = throat_growl(r, n, 82 * np.exp(-t * .8)) * env(n, [(0, 0), (.02, 1), (.3, .6), (.8, 0)])
    wh = vf(noise(r, n), 1500 * np.exp(-t * 1.5) + 250, 2.2) * env(n, [(0, 0), (.12, 1), (1.3, 0)], 1.5)
    o += pan(1.1 * b + .75 * p + .5 * g + .35 * wh, 0) + pan(.8 * crackle(r, n, 60, False, 900, 7000, 1.3) * e, .15)
    return wet(fade(sat(o * .5, 1.6), .001, .4), 'open', .15, .4)
@sfx('fireball_hit', 88, var=3)
def fireball_hit(r, v):
    n = S(3.4); t = T(n); o = np.zeros((2, n))
    b = np.sin(TAU * (31 * t + 120 * .06 * (1 - np.exp(-t / .06)))) * expenv(n, .0015, .42)
    cr = noise(r, n, BP(300, 9000, 1), ch=2) * np.exp(-t / .018)
    for c in range(2):
        o[c] += 1.2 * vf(noise(r, n, PINK(.35)), 90 + 8500 * np.exp(-t / .10) + 600 * np.exp(-t / .6), .75, 0) * (np.exp(-t / .22) + .28 * np.exp(-t / .8))
        o[c] += .55 * vf(flame(r, n, False, 1)[0], 260 + 4200 * np.exp(-t / .5), .7, 0) * env(n, [(0, 0), (.12, 1), (.7, .5), (3.4, 0)], 1.8)
    o += pan(1.35 * sat(b, 1.6), 0) + .5 * cr + pan(.8 * rumble(r, n, env(n, [(0, 0), (.05, 1), (1., .4), (3.4, 0)], 1.4), 25, 120), 0)
    for _ in range(34):
        a = .15 + r.gamma(2., .33)
        if a < 3: add(o, pan((plank if r.random() < .4 else rock)(r, r.uniform(.4, 1.3)), r.uniform(-.9, .9)), S(a), .22 * r.uniform(.2, 1) * np.exp(-a * .5))
    o += pan(1. * crackle(r, n, 90, False, 800, 7000, 1.35), .1) * env(n, [(0, 0), (.1, 1), (3.4, .05)])
    o = sat(o * .6, 2.); o = echo(o, [(.33, .14, 900), (.71, .08, 600)])
    return fade(wet(fade(o, .0005, .8), 'valley', .22, 1.), .0005, .9)

# ================= wind =================
@sfx('wind_low', 64, True)
def wind_low(r, v):
    n = S(9.6); m = noise(r, n, mul(BP(28, 240, 2), PINK(.6)), True) * np.exp(.5 * drift(r, n, 7, True) + .3 * drift(r, n, 1, True))
    o = np.stack([noise(r, n, mul(BP(35, 420, 1), PINK(.9)), True) * np.exp(.5 * drift(r, n, 11, True)) for _ in range(2)])
    return .3 * (.7 * o + m)
@sfx('wind_mid', 72, True)
def wind_mid(r, v):
    n = S(11.3); o = np.zeros((2, n)); com = drift(r, n, .9, True)
    for c in range(2):
        for f, q in ((330, 1.2), (620, 1.6), (1050, 1.8), (1800, 1.6)):
            m = S(1.); k = drift(r, n + m, .8); a = xloop(vf(noise(r, n + m), f * np.exp(.22 * k), q), n)
            o[c] += a * (f / 400) ** -.8 * np.exp(.35 * drift(r, n, 1.5, True) + .3 * com + .12 * drift(r, n, 14, True))
    return .3 * o
@sfx('wind_high', 72, True)
def wind_high(r, v):
    n = S(8.7); m = S(1.); o = np.stack([noise(r, n, mul(BP(1300, 9500, 1), PINK(.9)), True) * np.exp(.28 * drift(r, n, 10, True) + .2 * drift(r, n, 40, True)) for _ in range(2)])
    for p, f in ((-.6, 900), (.5, 1340), (0., 2050)):    # edges of wings, horns and ears whistling faintly
        w = xloop(vf(noise(r, n + m), f * np.exp(.12 * drift(r, n + m, 1.1)), 16), n) * np.clip(drift(r, n, .8, True), 0, None)
        o += .55 * pan(w / .3 * .5, p)
    return .25 * o

# ================= places =================
@sfx('sea', 80, True)
def sea(r, v):
    n = S(19.); o = np.zeros((2, n)); t = np.arange(n) / n
    o += .16 * np.stack([noise(r, n, mul(BP(45, 900, 1), PINK(1.1)), True) for _ in range(2)])
    for k, (at, g) in enumerate(((.02, 1.), (.27, .7), (.49, .95), (.76, .8))):
        d = ((t - at + .5) % 1 - .5) * 19.; p = r.uniform(-.5, .5)
        # swell rises, breaks, then foam slides back with a hiss
        e = np.where(d < 0, np.exp(-(d / 1.3) ** 2), np.exp(-d / 1.1)); foam = np.where(d < .1, np.exp(-((d - .1) / .5) ** 2), np.exp(-(d - .1) / 2.2))
        for c in range(2):
            pg = np.sqrt(.5 + (p if c else -p) * .5)
            o[c] += g * pg * (.9 * noise(r, n, mul(BP(60, 700, 1), PINK(.8)), True) * e + .28 * noise(r, n, mul(BP(900, 9500, 1), PINK(.8)), True) * foam * np.exp(.25 * drift(r, n, 13, True)))
            o[c] += g * pg * .5 * crackle(r, n, 220, True, 1500, 8000, 2.2, (.0004, .002)) * foam
    return .35 * o

VOW = {'a': [(730, 110, 1), (1150, 130, .6), (2600, 220, .28), (3500, 300, .15)], 'e': [(520, 90, 1), (1800, 160, .5), (2550, 220, .35), (3500, 300, .15)],
       'o': [(480, 90, 1), (880, 120, .55), (2500, 250, .10), (3400, 300, .06)], 'i': [(310, 70, 1), (2150, 180, .35), (2900, 250, .3), (3600, 300, .15)], 'u': [(340, 70, 1), (760, 100, .35), (2300, 250, .06), (3300, 300, .04)]}
BOD = {}
def vow(c, s=1.):
    k = (c, round(s, 2))
    if k not in BOD: BOD[k] = body([(f * s, b * s, g) for f, b, g in VOW[c]], .006, 90, 9000)
    return BOD[k]
def syllable(r, d, f, s, shout=0.):
    n = S(d); t = T(n); u = t / d; a, b = r.choice(list('aeiou'), 2)
    f0 = f * np.exp(r.uniform(-.12, .15) * (u - .5) * 2 + .012 * drift(r, n, 9) + .1 * np.sin(np.pi * u) * shout)
    e = np.sin(np.pi * np.clip(u, 0, 1)) ** .6
    x = harm(f0, e, 1.25 - .35 * shout, vow(a, s), r, body2=vow(b, s), morph=np.clip(u * 1.6 - .3, 0, 1), kmax=45, phase=.4)
    if r.random() < .6: m = S(.05); add(x, noise(r, m, BP(1800, 6500, 1)) * np.hanning(m), 0, .10 * r.random())
    return x + .02 * noise(r, n, BP(900, 5000, 1)) * e
@sfx('town', 80, True)
def town(r, v):
    n = S(16.); o = np.zeros((2, n))
    for p in range(26):          # people talking in phrases, no intelligible words
        male = r.random() < .62; f = r.uniform(95, 140) if male else r.uniform(185, 255); s = r.uniform(.95, 1.03) if male else r.uniform(1.12, 1.22)
        at = r.uniform(0, 16); end = at + 16 - 1.; ps = r.uniform(-.9, .9); g = r.uniform(.25, .75); shout = 1. if r.random() < .2 else 0.
        while at < end:
            for _ in range(r.integers(3, 11)):
                d = r.uniform(.09, .22); add(o, pan(syllable(r, d * 1.25, f * r.uniform(.9, 1.15) * (1 + .35 * shout), s, shout), ps), S(at), g * r.uniform(.6, 1) * (1 + .5 * shout), True); at += d
            at += r.uniform(.3, 2.) * (1 + shout)
    o /= np.sqrt(np.mean(o ** 2)); m = shape(o, mul(LP(2800, 1), HP(140, 1)), True) * .16
    m += .05 * np.stack([noise(r, n, mul(BP(200, 1500, 1), PINK(.7), PK(500, 1.5, 6)), True) * np.exp(.35 * drift(r, n, 5, True)) for _ in range(2)])   # the crowd beyond
    x = np.zeros((2, n))
    for _ in range(3):           # coppersmith a street away
        at, f, k, ps = r.uniform(0, 16), r.uniform(900, 1500), r.integers(4, 8), r.uniform(-.7, .7)
        for j in range(k):
            q = S(.5); add(x, pan(modal(q, f * np.array([1, 2.32, 3.9, 5.1]), [1, .7, .5, .3], [.12, .08, .05, .03], r) + .6 * noise(r, q, BP(800, 6000)) * np.exp(-T(q) / .003), ps), S(at + j * .46 + r.normal(0, .012)), .05 * r.uniform(.6, 1), True)
    for _ in range(9): add(x, pan(plank(r, r.uniform(.8, 1.8)), r.uniform(-.8, .8)), S(r.uniform(0, 16)), .07 * r.random(), True)
    for _ in range(4): add(x, pan(sheep_one(r), r.uniform(-.8, .8)), S(r.uniform(0, 16)), .035, True)
    m += x; w = conv(m, room('yard')); f = np.zeros((2, n)); add(f, w, 0, .35, True)
    return m + f
@sfx('nature_day', 72, True)
def nature_day(r, v):
    n = S(17.); o = np.zeros((2, n)); t = np.arange(n) / SR
    for p, f, rate in ((-.7, 4700, 141), (.6, 5500, 163), (.1, 6300, 118)):      # cicadas: resonant noise pulsed by the tymbal
        rate = round(rate * 17) / 17; e = np.exp(.9 * drift(r, n, .45, True)); pu = np.clip(np.sin(TAU * rate * t), 0, 1) ** 2
        fc = noise(r, n, lambda q, f=f: np.exp(-((q - f) / (f * .055)) ** 2) + .25 * np.exp(-((q - f * 1.25) / (f * .06)) ** 2), True)
        o += pan(fc * pu * np.minimum(e, 2.5), p) * .035
    o += .05 * np.stack([noise(r, n, mul(BP(700, 6000, 2), PINK(.9)), True) * np.exp(.6 * drift(r, n, .8, True)) for _ in range(2)])  # dry grass
    def lark(k):
        x = np.zeros(S(.2 * k + .4)); at = 0.
        base = r.uniform(2600, 3600)
        for _ in range(k):
            d = r.uniform(.045, .13); m = S(d); u = np.arange(m) / m; f = base * r.uniform(.8, 1.35) * np.exp(r.uniform(-.25, .25) * u + r.uniform(0, .12) * np.sin(TAU * r.uniform(1, 4) * u))
            ph = TAU * np.cumsum(f) / SR; add(x, (np.sin(ph) + .16 * np.sin(2 * ph + 1) + .05 * np.sin(3 * ph)) * np.sin(np.pi * u) ** .8, S(at), r.uniform(.4, 1)); at += d + r.uniform(.01, .07)
        return x
    b = np.zeros((2, n))
    for _ in range(9): add(b, pan(lark(r.integers(4, 13)), r.uniform(-.9, .9)), S(r.uniform(0, 17)), r.uniform(.015, .05), True)
    for i in range(3):   # dove
        at = r.uniform(0, 17); ps = r.uniform(-.8, .8)
        for d, f, a in ((0, 480, .35), (.3, 560, .5), (.55, 500, .25), (1.0, 470, .25)):
            m = S(a); u = np.arange(m) / m; ph = TAU * np.cumsum(f * (1 + .05 * np.sin(np.pi * u))) / SR; add(b, pan((np.sin(ph) + .2 * np.sin(2 * ph)) * np.sin(np.pi * u) ** .7 * (1 + .1 * r.standard_normal(m)), ps), S(at + d), .03, True)
    w = conv(b, room('open')); add(o, b, 0); add(o, w, 0, .5, True)
    return 1.6 * o
@sfx('nature_night', 72, True)
def nature_night(r, v):
    n = S(15.); o = np.zeros((2, n)); t = np.arange(n) / SR
    for _ in range(11):
        f = r.uniform(3700, 5000); per = r.uniform(.42, 1.1); per = 15. / round(15. / per); k = r.integers(2, 5); g = r.uniform(.15, 1) ** 1.5; ps = r.uniform(-1, 1); act = drift(r, n, .25, True) > -.7
        x = np.zeros(n)
        for c in range(int(round(15. / per))):
            at = c * per + r.normal(0, .008)
            for j in range(k):
                m = S(.019); u = np.arange(m) / m; b = np.sin(TAU * f * (1 + .012 * (1 - u)) * T(m) + 1) * np.sin(np.pi * u) ** 1.2
                add(x, b + .12 * np.sin(TAU * 2 * f * T(m)) * np.sin(np.pi * u), S(at + j * .031), r.uniform(.75, 1), True)
        o += pan(x * shape(act.astype(float), LP(3), True), ps) * .10 * g
    o += .022 * np.stack([noise(r, n, lambda q: np.exp(-((q - 5600) / 500) ** 2), True) * (1 + .5 * np.sin(TAU * 41 * t)) for _ in range(2)])
    o += .05 * np.stack([noise(r, n, mul(BP(260, 1600, 2), PINK(1.)), True) * np.exp(.5 * drift(r, n, .6, True)) for _ in range(2)])
    b = np.zeros((2, n))   # little owl, far off
    for at in (3.1, 6.2, 11.6):
        m = S(.42); u = np.arange(m) / m; ph = TAU * np.cumsum(860 + 160 * np.sin(np.pi * u ** .7)) / SR; add(b, pan((np.sin(ph) + .15 * np.sin(2 * ph)) * np.sin(np.pi * u) ** .8, .5), S(at), .05, True)
    w = conv(b, room('valley')); add(o, b, 0, .5); add(o, w, 0, .8, True)
    return 1.6 * o

# ================= creatures, people, objects =================
def cry(r, d, f, sex=1.2, kind='a'):
    n = S(d); u = T(n) / d; pk = r.uniform(.12, .35)
    f0 = f * np.interp(u, [0, pk, .7, 1], [.72, 1.25, 1.1, .7]) * np.exp(.02 * drift(r, n, 11) + .016 * np.sin(TAU * 6.3 * T(n) + r.uniform(0, 6)))
    e = np.interp(u, [0, .06, .65, 1], [0, 1, .8, 0]) ** 1.2 * np.exp(.12 * drift(r, n, 13))
    rough = 1 + r.uniform(.15, .6) * np.sin(TAU * np.cumsum(f0 / 2 if r.random() < .5 else np.full(n, r.uniform(55, 85))) / SR)
    x = harm(f0, e, .55, vow(kind, sex), r, body2=vow(r.choice(['a', 'e', 'o']), sex), morph=np.clip(u * 1.5 - .5, 0, 1), kmax=40, phase=.3) * rough
    x = x / np.sqrt(np.mean(x ** 2)); return sat(x * .3, 1.8) + .05 * noise(r, n, BP(1200, 7000, 1)) * e
@sfx('scream', 72, var=4)
def scream(r, v):
    n = S(3.); o = np.zeros((2, n)); k = [9, 12, 8, 14][v]
    for i in range(k):
        man = r.random() < .5; at = 0. if i == 0 else r.uniform(0, 1.7); d = r.uniform(.5, 1.35)
        near = 1. if i < 2 else r.uniform(.15, .55); x = cry(r, d, r.uniform(250, 380) if man else r.uniform(480, 760), r.uniform(.95, 1.05) if man else r.uniform(1.12, 1.25), r.choice(['a', 'a', 'e', 'o']))
        add(o, pan(shape(x, LP(2500 + 7000 * near, 1)), r.uniform(-.8, .8)), S(at), near)
    for _ in range(30): add(o, pan(noise(r, S(.09), mul(BP(90, 1400, 1), PINK(.5))) * expenv(S(.09), .004, .02), r.uniform(-.8, .8)), S(r.uniform(.1, 2.7)), .10 * r.random())  # running feet
    return wet(fade(sat(o * .45, 1.2), .004, .5), 'yard', .4, .5)
@sfx('camel', 56, var=2)
def camel(r, v):
    n = S([1.9, 1.5][v]); u = T(n) / T(n)[-1]
    f0 = [88, 104][v] * np.interp(u, [0, .2, .6, 1], [.8, 1.25, 1.1, .7]) * np.exp(.05 * drift(r, n, 7))
    g = growl(r, f0, .06, .5, 6, .8); w = np.interp(u, [0, .25, .7, 1], [.0, 1, .8, .1]) + .1 * drift(r, n, 6)
    y = vf(g, 300 + 220 * w, 5) + .8 * vf(g, 800 + 350 * w, 6) + .35 * vf(g, 2300., 6); y /= np.sqrt(np.mean(y ** 2))
    y = y * env(n, [(0, 0), (.15, .8), (n / SR * .6, 1), (n / SR, 0)], 1.2) * (1 + .4 * np.sin(TAU * np.cumsum(21 + 5 * drift(r, n, 4)) / SR))
    return mono(wet(sat(y * .4, 1.8), 'open', .15, .3))
def sheep_one(r, f=None):
    d = r.uniform(.6, 1.05); n = S(d); u = T(n) / d; tr = np.sin(TAU * np.cumsum(r.uniform(8, 11) * (1 + .1 * drift(r, n, 5))) / SR)
    f0 = (f or r.uniform(190, 330)) * np.interp(u, [0, .1, 1], [.85, 1.05, .88]) * (1 + .035 * tr); e = np.interp(u, [0, .07, .75, 1], [0, 1, .8, 0]) * (1 + .5 * tr)
    x = harm(f0, e, .75, vow('e', 1.12), r, body2=vow('a', 1.05), morph=np.clip(u * 2, 0, .8), kmax=45, phase=.3)
    x = x / np.sqrt(np.mean(x ** 2)); return norm(sat(x * .35, 1.6) + .05 * noise(r, n, BP(700, 5000, 1)) * e)
@sfx('sheep', 48, var=3)
def sheep(r, v): return mono(wet(sheep_one(r, [215, 285, 360][v]), 'open', .14, .3))
@sfx('gull', 56, var=3)
def gull(r, v):
    k = [3, 1, 5][v]; o = np.zeros(S(.5 * k + .8)); at = 0.
    for i in range(k):
        d = r.uniform(.28, .4) if k > 1 else .8; n = S(d); u = T(n) / d
        f0 = r.uniform(880, 980) * np.interp(u, [0, .15, .5, 1], [.7, 1.28, 1.05, .72]) * np.exp(.012 * drift(r, n, 25)); e = np.interp(u, [0, .08, .6, 1], [0, 1, .7, 0])
        x = harm(f0, e, .35, body([(1500, 700, .8), (2900, 900, 1.), (4700, 1200, .5)], .04, 500, 9000), r, kmax=16) * (1 + .35 * np.sin(TAU * np.cumsum(f0 / 2) / SR))
        add(o, x + .05 * noise(r, n, BP(1500, 7000, 1)) * e * np.max(np.abs(x)), S(at), 1 - .1 * i); at += d + r.uniform(.05, .13)
    return mono(wet(norm(o), 'open', .3, .5))
@sfx('bell', 72)
def bell(r, v):
    n = S(5.5); f = 311.; p = np.array([.5, 1, 1.19, 1.5, 2, 2.52, 3.01, 4.1, 5.35, 6.7, 8.2]); y = 0.
    for d in (1., 1.0023): y = y + modal(n, f * p * d * r.uniform(.998, 1.002, 11), np.array([.55, .9, .7, .35, 1, .5, .4, .35, .25, .16, .1]) * r.uniform(.7, 1, 11), np.array([2.6, 1.7, 1.3, 1., .85, .5, .4, .28, .2, .13, .09]), r)
    y = y + 1.2 * noise(r, n, BP(700, 6000)) * np.exp(-T(n) / .006); return wet(fade(sat(norm(y), .8), .0005, 1.), 'open', .3, .2)
@sfx('arrow', 56, var=3)
def arrow(r, v):
    n = S(.75); t = T(n); p = r.uniform(.16, .24); g = np.exp(-((t - p) / np.where(t < p, .07, .11)) ** 2)
    fl = 1 + .5 * np.sin(TAU * 95 * t + 2 * np.sin(TAU * 13 * t))       # fletching flutter
    y = (vf(noise(r, n), 1100 + 2700 / (1 + np.exp((t - p) / .03)), 3.5) * fl + .4 * noise(r, n, BP(3500, 9500, 1))) * g
    i = S(p - .15) if p > .15 else 0; m = S(.25); add(y, modal(m, [118, 236, 355, 590], [1, .6, .4, .2], [.05, .035, .02, .01], r) * .5 + .4 * noise(r, m, BP(400, 3000)) * np.exp(-T(m) / .004), i, .5)
    return fade(y, .001, .1)

# ================= interface: small wood / leather / copper sounds =================
@sfx('ui_hover', 48, peak=.35)
def ui_hover(r, v):
    n = S(.12); return fade(modal(n, [620, 1480, 2650], [1, .4, .15], [.012, .008, .004], r) + .25 * noise(r, n, BP(1500, 6000)) * np.exp(-T(n) / .004), .001, .03)
@sfx('ui_click', 48, peak=.6)
def ui_click(r, v):
    n = S(.45); y = .8 * plank(r, 1.1)[:n]; o = np.zeros(n); add(o, y, 0); add(o, modal(n, [587, 1176, 1770, 2960], [.5, .35, .2, .12], [.09, .07, .04, .02], r), 0, .5); return fade(o, .0005, .1)
@sfx('ui_open', 56, peak=.55)
def ui_open(r, v):
    n = S(.95); t = T(n); y = .8 * whoosh(r, n, .2, .12, 300, 1700) + .4 * noise(r, n, BP(1800, 7500)) * np.exp(-((t - .18) / .1) ** 2) * np.exp(.6 * drift(r, n, 40))  # parchment
    add(y, pluck(293.66, S(.7), r, bright=.5, t60=1.), S(.12), .9); add(y, pluck(440., S(.7), r, bright=.5, t60=1.), S(.2), .8); return wet(fade(y, .003, .2), 'yard', .25, .3)
@sfx('ui_back', 56, peak=.5)
def ui_back(r, v):
    n = S(.75); y = .6 * whoosh(r, n, .12, .09, 250, 1200); add(y, pluck(440., S(.6), r, bright=.4, t60=.8), S(.04), .8); add(y, pluck(293.66, S(.6), r, bright=.4, t60=.8), S(.13), .9); return wet(fade(y, .003, .2), 'yard', .25, .3)

def render(only):
    path = '/tmp/sfx_info.json'; info = {}
    if os.path.exists(path): info = json.load(open(path))
    for name, (fn, kbps, loop, peak, var) in SFX.items():
        if only and not any(name.startswith(o) for o in only): continue
        for v in range(var):
            t0 = time.time(); r = rng(sum(ord(c) * 31 ** i for i, c in enumerate(name)) % 2 ** 31 + v * 7919)
            x = np.atleast_2d(fn(r, v))
            if loop: x = shape(x, HP(22, 1), True)
            else: x = fade(shape(np.pad(x, ((0, 0), (0, S(.05)))), HP(22, 1)), .0008, .05)
            if x.shape[0] == 2:        # one solid centre below 110 Hz
                m = shape((x[0] - x[1]) / 2, LP(110, 3), loop); x = x - np.stack([m, -m])
            # drive peaks 3 dB into the limiter: denser sound, true peak still below 0 dBFS after the codec
            peak = min(peak, .68 if name == "fireball_hit" else .76) if x.shape[0] == 2 else peak; x = norm(x) * peak * (1.25 if loop else 1.4); x = limit(x, peak, circular=loop)
            file = name + (f'_{v + 1}' if var > 1 else ''); size = save(file, x, kbps, loop)
            info[file] = dict(dur=round(x.shape[-1] / SR, 6), ch=x.shape[0], loop=loop, bytes=size, rms=round(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9), 1))
            print(f'{file:20s} {x.shape[-1] / SR:5.2f}s ch{x.shape[0]} {size / 1024:6.0f} KB rms {info[file]["rms"]:6.1f} dB  ({time.time() - t0:.1f}s)', flush=True)
    json.dump(info, open('/tmp/sfx_info.json', 'w'), indent=1)
if __name__ == '__main__': render(sys.argv[1:])
