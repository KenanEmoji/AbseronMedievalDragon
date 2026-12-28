"""Shared offline synthesis toolbox (numpy/scipy/numba). Everything is deterministic: seeds are fixed per sound."""
import os, subprocess, tempfile
import numpy as np
from numba import njit
from scipy.signal import oaconvolve
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d

SR = 48000
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'public', 'audio')
TAU = 2 * np.pi

def S(sec): return int(round(sec * SR))
def T(n): return np.arange(n) / SR
def db(x): return 10 ** (x / 20)
def rng(seed): return np.random.default_rng(seed)

# ---------- filters in the frequency domain (circular: a loop filtered this way stays seamless) ----------
def shape(x, fn, circular=False):
    n = x.shape[-1]
    m = n if circular else int(2 ** np.ceil(np.log2(n + SR // 4)))
    f = np.fft.rfftfreq(m, 1 / SR)
    return np.fft.irfft(np.fft.rfft(x, m) * fn(np.maximum(f, 1e-3)), m)[..., :n]
def LP(fc, o=2): return lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * o))
def HP(fc, o=2): return lambda f: 1 / np.sqrt(1 + (fc / f) ** (2 * o))
def BP(a, b, o=2): return lambda f: LP(b, o)(f) * HP(a, o)(f)
def PK(fc, q, g): return lambda f: 1 + (db(g) - 1) / (1 + (q * (f / fc - fc / f)) ** 2)
def PINK(p=.5): return lambda f: (np.maximum(f, 20) / 1000) ** -p
def mul(*fs):
    def g(f):
        r = 1.
        for h in fs: r = r * h(f)
        return r
    return g
def noise(r, n, fn=None, circular=False, ch=None):
    x = r.standard_normal(n if ch is None else (ch, n))
    if fn is not None: x = shape(x, fn, circular)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)

def drift(r, n, rate, circular=False):
    """smooth random curve, about N(0,1), `rate` new values per second"""
    k = max(4, int(round(n / SR * rate)))
    p = r.standard_normal(k + (0 if circular else 4))
    x = np.arange(n) / n * k + (0 if circular else 1)
    i = np.floor(x).astype(int); u = x - i
    g = lambda j: p[(i + j) % len(p)]
    a, b, c, d = g(-1), g(0), g(1), g(2)
    return b + .5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))

def env(n, pts, curve=1.):
    """breakpoints [(sec, value)...], smoothed corners by power curve"""
    t = T(n); xs, ys = zip(*pts)
    e = np.interp(t, xs, ys)
    return e ** curve if curve != 1 else e
def expenv(n, a, d):
    t = T(n); return (1 - np.exp(-t / a)) * np.exp(-t / d)
def fade(x, a=.003, b=.02):
    x = x.copy(); na, nb = max(1, S(a)), max(1, S(b))
    x[..., :na] *= .5 - .5 * np.cos(np.pi * np.arange(na) / na)
    x[..., -nb:] *= .5 + .5 * np.cos(np.pi * np.arange(1, nb + 1) / nb)
    return x
def xloop(x, n):
    """turn a longer take into an n-sample loop: its overhang is equal-power faded into the start"""
    m = x.shape[-1] - n; u = np.arange(m) / m * np.pi / 2; y = x[..., :n].copy()
    y[..., :m] = y[..., :m] * np.sin(u) + x[..., n:] * np.cos(u); return y
def sat(x, d=1.): return np.tanh(x * d) / np.tanh(d)
def norm(x, peak=1.): return x * (peak / (np.max(np.abs(x)) + 1e-12))
def add(dst, x, at, g=1., wrap=False):
    n = dst.shape[-1]; m = x.shape[-1]
    if wrap:
        at %= n; k = 0
        while k < m:
            c = min(m - k, n - at); dst[..., at:at + c] += g * x[..., k:k + c]; k += c; at = 0
    elif at < n:
        s = max(0, -at); m = min(m, n - at)
        if m > s: dst[..., at + s:at + m] += g * x[..., s:m]
def pan(x, p):
    a = (p + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)]) * 1.189

@njit(cache=True, fastmath=True)
def svf(x, fc, q, mode):
    """time-varying state-variable filter; fc array in Hz; mode 0 lp, 1 bp, 2 hp"""
    y = np.empty_like(x); a = 0.; b = 0.
    for i in range(len(x)):
        g = np.tan(np.pi * min(fc[i], 21000.) / 48000.); k = 1 / q
        h = 1 / (1 + g * (g + k)); v3 = x[i] - b
        v1 = h * a + g * h * v3; v2 = b + g * v1
        a = 2 * v1 - a; b = 2 * v2 - b
        y[i] = v2 if mode == 0 else (v1 * k if mode == 1 else x[i] - k * v1 - v2)
    return y
def vf(x, fc, q=1., mode=1):
    return svf(np.ascontiguousarray(x, np.float64), np.ascontiguousarray(np.broadcast_to(np.asarray(fc, float), x.shape)), q, mode)

@njit(cache=True, fastmath=True)
def _modal(n, f, a, d, ph, glide, gt):
    y = np.zeros(n)
    for m in range(len(f)):
        p = ph[m]; e = a[m]; r = np.exp(-1 / (d[m] * 48000.)); g = glide; gr = np.exp(-1 / (gt * 48000.))
        w = 2 * np.pi * f[m] / 48000.
        for i in range(n):
            y[i] += e * np.sin(p); p += w * (1 + g); e *= r; g *= gr
            if e < 1e-6: break
    return y
def modal(n, f, a, d, r=None, glide=0., gt=.03):
    f = np.asarray(f, float); k = f < 20000
    ph = r.uniform(0, TAU, len(f)) if r is not None else np.zeros(len(f))
    return _modal(n, f[k], np.broadcast_to(np.asarray(a, float), f.shape)[k].copy(), np.broadcast_to(np.asarray(d, float), f.shape)[k].copy(), ph[k], glide, gt)

@njit(cache=True, fastmath=True)
def _harm(n, B, f0, amp, tilt, even, body, body2, morph, df, kmax, th):
    y = np.zeros(n); ph = 0.; A = np.zeros(kmax + 1); D = np.zeros(kmax + 1); cs = np.cos(th); sn = np.sin(th)
    nb = len(body) - 2
    for b in range(len(f0) - 1):
        f = f0[b + 1]
        for k in range(1, kmax + 1):
            fk = f * k; t = 0.
            if fk < 19000:
                x = fk / df; i = min(int(x), nb); u = x - i
                h1 = body[i] + u * (body[i + 1] - body[i])
                if morph[b + 1] > 0: h1 += morph[b + 1] * (body2[i] + u * (body2[i + 1] - body2[i]) - h1)
                t = amp[b + 1] * h1 * k ** (-tilt[b + 1])
                if k % 2 == 0: t *= even
            if b == 0: A[k] = 0.
            D[k] = (t - A[k]) / B
        K = min(kmax, int(19000 / max(min(f, f0[b]), 10.)) + 1)
        for j in range(B):
            i = b * B + j
            if i >= n: return y
            ph += 2 * np.pi * (f0[b] + (f - f0[b]) * j / B) / 48000.
            if ph > 2 * np.pi: ph -= 2 * np.pi
            c = np.cos(ph); s = np.sin(ph); re = c; im = s; o = 0.
            for k in range(1, K + 1):
                A[k] += D[k]
                o += A[k] * (im * cs[k] + re * sn[k])
                re, im = re * c - im * s, re * s + im * c
            y[i] = o
        for k in range(K + 1, kmax + 1): A[k] += D[k] * B
    return y
BLK = 64
def harm(f0, amp, tilt, body, r, even=1., body2=None, morph=None, kmax=60, phase=1.):
    """additive voice. f0/amp/tilt are full-rate or scalar curves, resampled to blocks. Magnitudes follow a body response table."""
    n = len(f0); idx = np.minimum(np.arange(0, n + BLK, BLK), n - 1)
    g = lambda v: np.broadcast_to(np.asarray(v, float), (n,))[idx].copy()
    kmax = int(min(kmax, 19000 / max(20, np.min(f0)) + 1))
    return _harm(n, BLK, g(f0), g(amp), g(tilt), even, body, body if body2 is None else body2, g(0 if morph is None else morph), DF, kmax, r.uniform(-np.pi, np.pi, kmax + 1) * phase)
DF = 10.
_FQ = np.arange(0, 20020, DF)
def body(peaks, floor=.05, lo=0, hi=20000, r=None, rough=0.):
    """response table from [(freq, bandwidth, gain)]; `rough` adds dense random modes (makes vibrato shimmer like wood)"""
    y = np.full(len(_FQ), floor)
    for f, bw, g in peaks: y = y + g / (1 + ((_FQ - f) / (bw / 2)) ** 2) ** .75
    if r is not None and rough:
        k = 220; c = np.cumsum(r.uniform(35, 120, k)) + 150
        z = np.zeros(len(_FQ))
        for f in c: z += r.standard_normal() / (1 + ((_FQ - f) / 22) ** 2)
        y = y * db(rough * z)
    y = y * LP(hi, 3)(np.maximum(_FQ, 1)) * (HP(lo, 2)(np.maximum(_FQ, 1)) if lo else 1)
    return y

@njit(cache=True, fastmath=True)
def _ks(n, f, times, vels, exc, damp, g, out):
    N = 48000. / f - damp / (1 - damp)
    D = int(N - .1); fr = N - D; c = (1 - fr) / (1 + fr)
    L = D + 2; buf = np.zeros(L); w = 0; y1 = 0.; x1 = 0.; lp = 0.; m = 0; act = -1; e = 0
    for i in range(n):
        while m < len(times) and times[m] <= i: act = m; e = 0; m += 1
        x = buf[(w - D) % L]
        y = c * x + x1 - c * y1; x1 = x; y1 = y      # tuning all-pass
        lp = (1 - damp) * y + damp * lp               # string losses
        v = lp * g
        if act >= 0 and e < exc.shape[1]:
            v = v * (1 - .5 * np.exp(-e / 60.)) + exc[act, e] * vels[act]; e += 1
        buf[w] = v; w = (w + 1) % L; out[i] = v
def pluck(f, n, r, times=(0,), vels=(1.,), bright=.5, pick=.13, t60=2.5, damp=.25):
    """Karplus-Strong string, picked again at `times` (samples) while still ringing"""
    P = int(SR / f); exc = np.zeros((len(times), P))
    for j, v in enumerate(vels):
        z = r.standard_normal(P + 64)
        a = np.exp(-TAU * (1200 + 9000 * bright * (.35 + .65 * v)) / SR)
        for _ in range(2):
            q = 0.
            for i in range(len(z)): q = (1 - a) * z[i] + a * q; z[i] = q
        z = z[-P:]; z = z - z.mean(); k = max(1, int(P * (pick + r.uniform(-.02, .02))))
        z = z - np.roll(z, k); exc[j] = z / (np.sqrt(np.mean(z ** 2)) + 1e-9) * .3
    g = 10 ** (-3 / (t60 * f)); out = np.zeros(n)
    _ks(n, f, np.asarray(times, np.int64), np.asarray(vels, float), exc, damp, g, out)
    return out

# ---------- space ----------
def reverb_ir(r, t60=2.2, pre=.02, lowmul=1.25, highmul=.35, size=.03, er=.5, bright=9000):
    """stereo synthetic room: sparse early reflections + noise tail whose bands decay at their own speed"""
    n = S(pre + t60 * 1.3 * lowmul); ir = np.zeros((2, n)); t = T(n)
    bands = [(20, 180, lowmul), (180, 500, 1.1), (500, 1500, 1.), (1500, 4000, .75), (4000, 14000, highmul)]
    for c in range(2):
        for a, b, m in bands:
            ir[c] += shape(r.standard_normal(n), BP(a, min(b, bright), 2)) * np.exp(-6.9 * t / (t60 * m))
        ir[c] *= 1 - np.exp(-t / size)
        ir[c] /= np.sqrt(np.sum(ir[c] ** 2))
        for _ in range(14):
            d = r.uniform(.004, .09); ir[c, S(d)] += er * .25 * r.choice([-1, 1]) * np.exp(-d * 18)
    out = np.zeros((2, n)); p = S(pre); out[:, p:] = ir[:, :n - p]
    return shape(out, HP(90, 1))
def conv(x, ir):
    x = np.atleast_2d(x)
    if x.shape[0] == 1: x = np.repeat(x, 2, 0)
    return np.stack([oaconvolve(x[c], ir[c]) for c in range(2)])
def echo(x, taps, n=None):
    """distant slap-backs: [(sec, gain, lowpass)]"""
    n = n or x.shape[-1]; y = np.zeros(x.shape[:-1] + (n,)); add(y, x, 0)
    for d, g, f in taps: add(y, shape(x, LP(f, 1)), S(d), g)
    return y

# ---------- building blocks ----------
def crackle(r, n, rate, wrap=False, lo=900, hi=9000, alpha=1.6, dur=(.0008, .006), gate=None):
    """burning-wood snaps: power-law sized, each a tiny resonant noise burst"""
    y = np.zeros(n)
    for _ in range(r.poisson(rate * n / SR)):
        at = int(r.integers(0, n))
        if gate is not None and r.random() > gate[at]: continue
        a = min(12., (1 - r.random()) ** (-1 / alpha)) / 12.
        d = r.uniform(*dur) * (1 + 1.5 * a); m = S(d * 7)
        f = np.exp(r.uniform(np.log(lo), np.log(hi))) * (1 - .4 * a)
        t = T(m); b = (r.standard_normal(m) * .8 + np.sin(TAU * f * t + r.uniform(0, 6))) * np.exp(-t / d)
        b = np.convolve(b, np.hanning(max(3, int(SR / f / 2)) | 1), 'same'); b /= np.max(np.abs(b)) + 1e-9
        add(y, b, at, a, wrap)
    return y
def growl(r, f0, jit=.04, sub=.35, sharp=6., breath=.4):
    """vocal-fold pulses with period jitter, period doubling and breath noise locked to the pulses"""
    n = len(f0); return _growl(n, f0, r.standard_normal(n), r.standard_normal(n), jit, sub, sharp, breath)
@njit(cache=True, fastmath=True)
def _growl(n, f0, z, w, jit, sub, sharp, breath):
    y = np.empty(n); p = 0.; k = 0; a = 1.; j = 1.; dc = 0.; q = 0.
    for i in range(n):
        p += f0[i] * j / 48000.
        if p >= 1:
            p -= 1; k += 1; j = 1 + jit * w[i]; a = (1 - sub * (k % 2)) * (1 + .25 * w[(i * 7) % n])
        g = a * np.exp(-sharp * p) * (1 - np.exp(-60 * p))
        q += .35 * (z[i] - q)
        s = g + breath * q * (.25 + g)
        dc += .002 * (s - dc); y[i] = s - dc
    return y

# ---------- finishing ----------
def limit(x, ceil=.84, look=.004, rel=.08, circular=False):
    pk = np.max(np.abs(np.atleast_2d(x)), 0); g = np.minimum(1, ceil / (pk + 1e-9))
    w = S(look) | 1; md = 'wrap' if circular else 'nearest'
    g = minimum_filter1d(g, 2 * w + 1, mode=md)
    k = np.hanning(w + 2)[1:-1]; k /= k.sum()
    # slow release: smear the needed reduction before the short smoothing
    g = 1 - _rel(1 - g, np.exp(-1 / (rel * SR)), circular)
    m = np.pad(g, w, mode='wrap' if circular else 'edge')
    return x * np.convolve(m, k, 'same')[w:-w]
@njit(cache=True)
def _rel(d, c, circ):
    y = np.empty_like(d); s = 0.
    for _ in range(2 if circ else 1):
        for i in range(len(d)): s = max(d[i], s * c); y[i] = s
    return y
def lufs(x):
    p = tempfile.mktemp('.wav'); wavfile.write(p, SR, np.atleast_2d(x).T.astype(np.float32))
    try: return meter(p)
    finally: os.remove(p)
def meter(path):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    e = e[e.rindex('Summary'):]; g = lambda k: float(e.split(k)[1].split()[0])
    return dict(I=g('I:'), LRA=g('LRA:'), TP=g('Peak:'))
PRE, POST = .12, .25           # every loop file carries this much wrapped audio before / after the loop body
def save(name, x, kbps, loop=False):
    x = np.asarray(x)
    assert np.all(np.isfinite(x)), name
    if loop:
        n = x.shape[-1]; x = np.take(x, np.arange(-S(PRE), n + S(POST)) % n, axis=-1)
    os.makedirs(OUT, exist_ok=True); p = tempfile.mktemp('.wav')
    wavfile.write(p, SR, np.atleast_2d(x).T.astype(np.float32))
    o = os.path.join(OUT, name + '.ogg')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-c:a', 'libopus', '-b:a', f'{kbps}k', '-vbr', 'on', '-application', 'audio', '-map_metadata', '-1', o], check=True)
    os.remove(p); return os.path.getsize(o)
