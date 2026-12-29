# Shared sound tools: filters, envelopes, levels, convolution. numpy only, plus ffmpeg to read loudness.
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
def fade_both(x, ms): k = int(ms * SR / 1000); x[-k:] *= np.linspace(1, 0, k)[:, None]; return x
def a_weight(f):
    f2 = f * f; ra = 12194.0 ** 2 * f2 * f2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194.0 ** 2) + 1e-30); return ra * 1.2589
def a_rms(x):
    N = 1 << int(np.ceil(np.log2(len(x)))); X = np.fft.rfft(x, N); f = np.fft.rfftfreq(N, 1 / SR); return np.sqrt((np.abs(X * a_weight(f)) ** 2).sum() * 2 / N / len(x))
def k_weight(f):
    """the curve LUFS meters use (ITU-R BS.1770), as a gain for each frequency"""
    z = np.exp(-2j * np.pi * f / SR); H = 1.0
    for f0, q, gain in ((1681.974450955533, 0.7071752369554196, 3.999843853973347), (38.13547087602444, 0.5003270373238773, None)):
        K = np.tan(np.pi * f0 / SR); a0 = 1 + K / q + K * K; a = (a0, 2 * (K * K - 1), 1 - K / q + K * K)
        if gain is None: b = (a0, -2 * a0, a0)          # the meter's high-pass is not scaled to 0 dB
        else: V = 10 ** (gain / 20); W = V ** 0.4996667741545416; b = (V + W * K / q + K * K, 2 * (K * K - V), V - W * K / q + K * K)
        H = H * (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)
    return np.abs(H)
def loudness(x):
    """how loud a stereo part is while it plays, in LUFS: rests and quiet passages more than 10 dB down don't count"""
    N = 1 << int(np.ceil(np.log2(len(x)))); k = k_weight(np.fft.rfftfreq(N, 1 / SR)); p = sum(np.fft.irfft(np.fft.rfft(x[:, c], N) * k, N)[:len(x)] ** 2 for c in (0, 1))
    hop, c = int(0.1 * SR), np.r_[0, np.cumsum(p)]; a = np.arange(0, max(1, len(x) - 4 * hop), hop); b = (c[np.minimum(a + 4 * hop, len(x))] - c[a]) / (4 * hop); b = b[b > b.max() * 1e-7]
    return -0.691 + 10 * np.log10(b[b > 0.1 * b.mean()].mean()) if len(b) else -np.inf
def db(v): return 20 * np.log10(v + 1e-30)
def conv(x, ir):
    n = len(x) + len(ir); N = 1 << int(np.ceil(np.log2(n))); return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:len(x)]
def pk999(x): return np.percentile(np.abs(x[np.abs(x) > 1e-4]), 99.9)
def lufs(fn):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', fn, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    tail = r[r.rfind('Summary:'):]; return ' '.join(tail.split()).split(' [out#')[0]
def ring(c, lam, n, block=1024):
    """the sum of c * exp(lam * t) over n samples, for many complex tones at once"""
    k = -(-n // block); return ((c * np.exp(np.outer(np.arange(k) * block / SR, lam))) @ np.exp(np.outer(lam, np.arange(block) / SR))).real.ravel()[:n]
def wander(r, n, rate):
    """a slow random drift, about -1 to 1: a new random target every 1/rate seconds, joined smoothly"""
    k = int(n / SR * rate) + 3; pts = r.uniform(-1, 1, k); x = np.arange(n) / SR * rate; i = x.astype(int); u = x - i; u = u * u * (3 - 2 * u)
    return pts[i] * (1 - u) + pts[i + 1] * u
