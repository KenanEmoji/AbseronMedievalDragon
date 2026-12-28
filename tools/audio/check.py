"""Measure rendered files: band balance, crest, DC, true peak, loop seams; draw spectrograms to /tmp/spec_*.png.
python3 check.py [prefix ...]"""
import sys, glob
from dsp import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def dec(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).T.astype(float)
LOOPS = ('breath_loop', 'burn_a', 'burn_b', 'wind_', 'sea', 'town', 'nature_', 'music_menu', 'music_explore', 'music_battle')
def seam(x):
    """compare the jump and short-window level at the loop point with the rest of the file"""
    a, n = S(PRE), x.shape[-1]; b = n - S(POST) - 0; L = b - a
    y = x[:, a:b]; d = np.abs(np.diff(y, axis=-1)); j = np.max(np.abs(y[:, 0] - y[:, -1])); err = np.sqrt(np.mean((x[:, :a] - x[:, L:L + a]) ** 2)) / np.sqrt(np.mean(y ** 2))
    w = S(.02); r = lambda s: 20 * np.log10(np.sqrt(np.mean(np.take(y, np.arange(s, s + w) % L, -1) ** 2)) + 1e-9)
    lv = np.array([r(s) for s in range(0, L - w, w)]); around = [r(s) for s in (-2 * w, -w, -w // 2, 0, w)]
    return f'jump {j:.4f} (p99.9 step {np.percentile(d, 99.9):.4f}) codec wrap err {20 * np.log10(err + 1e-9):.0f}dB; 20ms level at seam {min(around):.0f}..{max(around):.0f} (file p1..p99 {np.percentile(lv, 1):.0f}..{np.percentile(lv, 99):.0f})'
if __name__ == '__main__':
    only = [a for a in sys.argv[1:]]; fs = sorted(glob.glob(OUT + '/*.ogg')); fs = [f for f in fs if not only or any(os.path.basename(f).startswith(o) for o in only)]
    B = [(20, 60), (60, 150), (150, 400), (400, 1000), (1000, 2500), (2500, 6000), (6000, 20000)]
    print('bands dB:', B)
    pics = []
    for f in fs:
        nme = os.path.basename(f)[:-4]; x = dec(f); m = x.mean(0); X = np.abs(np.fft.rfft(m)) ** 2; q = np.fft.rfftfreq(len(m), 1 / SR); tot = X.sum()
        bands = ' '.join(f'{10 * np.log10(X[(q >= a) & (q < b)].sum() / tot + 1e-9):4.0f}' for a, b in B); rms = np.sqrt(np.mean(x ** 2))
        c = np.corrcoef(x)[0, 1]; print(f'{nme:18s} {x.shape[1] / SR:6.2f}s pk {20 * np.log10(np.abs(x).max()):5.1f} crest {20 * np.log10(np.abs(x).max() / rms):4.1f} corr {c:4.2f} | {bands}')
        if nme.startswith(LOOPS): print('    ', seam(x))
        pics.append((nme, m))
    for i in range(0, len(pics), 12):
        g = pics[i:i + 12]; fig, ax = plt.subplots(3, 4, figsize=(20, 12)); ax = ax.ravel()
        for a, (nme, m) in zip(ax, g):
            m = m[:S(20)]; a.specgram(m + 1e-9 * np.random.randn(len(m)), NFFT=2048, Fs=SR, noverlap=1536 if len(m) < S(8) else 1024, cmap='magma', vmin=-130, vmax=-35); a.set_yscale('symlog', linthresh=200); a.set_ylim(20, 20000); a.set_title(nme)
            b = a.twinx(); k = max(1, len(m) // 1500); e = np.abs(m[:len(m) // k * k]).reshape(-1, k).max(1); b.plot(np.arange(len(e)) * k / SR, e, 'c', lw=.6, alpha=.8); b.set_ylim(0, 3); b.axis('off')
        for a in ax[len(g):]: a.axis('off')
        plt.tight_layout(); plt.savefig(f'/tmp/spec_{i // 12}.png', dpi=55); plt.close()
