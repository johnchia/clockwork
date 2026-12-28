# Shared sound tools: filters, envelopes, levels, convolution, the room. numpy only, plus ffmpeg to read loudness.
import subprocess
import numpy as np
SR = 44100

def biquad(x, b, a, pad=0.25):
    """exact causal biquad through the frequency domain (zero padded so the tail does not wrap)"""
    n = len(x) + int(pad * SR); N = 1 << int(np.ceil(np.log2(n)))
    X = np.fft.rfft(x, N); z = np.exp(-2j * np.pi * np.arange(len(X)) / N)
    H = (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)
    return np.fft.irfft(X * H, N)[:len(x)]
def _rbj(kind, f, q, gain=0.0):
    w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w); A = 10 ** (gain / 40)
    if kind == 'lp': b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'hp': b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'bp': b = [al, 0, -al]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'pk': b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    return b, a
def lp(x, f, q=0.707): return biquad(x, *_rbj('lp', f, q))
def hp(x, f, q=0.707): return biquad(x, *_rbj('hp', f, q))
def bp(x, f, q=1.0): return biquad(x, *_rbj('bp', f, q))
def pk(x, f, q, g): return biquad(x, *_rbj('pk', f, q, g))
def env(n, t60): return np.exp(-6.908 * np.arange(n) / SR / t60)
def fade_in(x, ms):
    k = int(ms * SR / 1000); x[:k] *= np.linspace(0, 1, k) ** 2; return x
def fade_out(x, ms):
    k = min(len(x), int(ms * SR / 1000)); x[-k:] *= np.linspace(1, 0, k); return x
def a_weight(f):
    f2 = f * f; ra = 12194.0 ** 2 * f2 * f2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194.0 ** 2) + 1e-30); return ra * 1.2589
def a_rms(x):
    N = 1 << int(np.ceil(np.log2(len(x)))); X = np.fft.rfft(x, N); f = np.fft.rfftfreq(N, 1 / SR); return np.sqrt((np.abs(X * a_weight(f)) ** 2).sum() * 2 / N / len(x))
def db(v): return 20 * np.log10(v + 1e-30)
def conv(x, ir):
    n = len(x) + len(ir); N = 1 << int(np.ceil(np.log2(n))); return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:len(x)]
def room_ir(t60=0.75, seed=1):
    """a small bright room: decaying noise, the top dying faster; left and right different"""
    r = np.random.default_rng(seed); n = int(t60 * 1.3 * SR); t = np.arange(n) / SR; ir = np.zeros((n, 2))
    for c in (0, 1):
        x = r.normal(0, 1, n); lo = lp(x, 2500) * env(n, t60); hi = hp(x, 2500) * env(n, t60 * 0.55)
        y = lo + hi; y[:int(0.012 * SR)] = 0; ir[:, c] = hp(y, 250)
    return ir / np.sqrt((ir ** 2).sum(0)).mean()
def pk999(x): return np.percentile(np.abs(x[np.abs(x) > 1e-4]), 99.9)
def lufs(fn):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', fn, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    tail = r[r.rfind('Summary:'):]; return ' '.join(tail.split()).split(' [out#')[0]
