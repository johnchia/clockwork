# Shared sound tools: filters, envelopes, levels, convolution. numpy only, plus ffmpeg to read loudness.
import os, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
SR = 44100
def cores(): return len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count() or 2
def under_limit(root='/sys/fs/cgroup', me='/proc/self/cgroup'):
    """bytes left under a memory limit set on this process (a container, systemd's MemoryMax), or infinity. A limit holds for every group inside it, so look at them all. Files the system keeps in memory count as used there, but it gives them up when it has to"""
    left = np.inf
    try: here = next(l.strip()[3:] for l in open(me) if l.startswith('0::')).strip('/')
    except (OSError, StopIteration): return left
    while True:
        at = os.path.join(root, here)
        try:
            used = int(open(at + '/memory.current').read()) - sum(int(l.split()[1]) for l in open(at + '/memory.stat') if l.startswith(('inactive_file ', 'active_file ')))
            for f in ('max', 'high'):
                most = open('%s/memory.%s' % (at, f)).read().strip()
                if most != 'max': left = min(left, max(0, int(most) - used))
        except (OSError, ValueError): pass
        if not here: return left
        here = os.path.dirname(here)
def free_memory():
    """bytes that are free now, on this machine and under any limit set on this process. With $CLOCKWORK_MEMORY (in GB) set, never more than that: to leave room for other programs, or to try out how a smaller machine would do it"""
    try: room = os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
    except (ValueError, OSError): room = 8e9
    try: room = max(room, 1024 * int(next(l for l in open('/proc/meminfo') if l.startswith('MemAvailable')).split()[1]))
    except (OSError, StopIteration): pass
    return min(room, under_limit(), float(os.environ.get('CLOCKWORK_MEMORY') or 1e9) * 1e9)
def crew(n, each, spare=2):
    """how many to run at once: as many as there are cores, less the spare ones, and as fit in the free memory at `each` arrays of n stereo samples"""
    return int(np.clip(free_memory() * 0.6 / (max(n, 1) * 16 * each), 1, max(1, cores() - spare)))
def at_once(fn, items, workers=8):
    """[fn(x) for x in items], several at a time: numpy's transforms leave the other threads free to run. The order, and so every last bit of a sum over the results, stays the same"""
    items = list(items)
    if workers < 2 or len(items) < 2: return [fn(x) for x in items]
    with ThreadPoolExecutor(min(workers, len(items))) as pool: return list(pool.map(fn, items))

CHUNK = 1 << 16
def biquad(x, b, a, pad=0.25):
    """exact causal biquad through the frequency domain (zero padded so the tail does not wrap). The spectrum is changed in place, a piece at a time: over a whole track each extra array is a quarter of a gigabyte"""
    n = len(x) + int(pad * SR); N = 1 << int(np.ceil(np.log2(n)))
    X = np.fft.rfft(x, N).astype(complex, copy=False)
    for i in range(0, max(1, len(X) - 1), CHUNK):
        j = i + CHUNK if i + CHUNK < len(X) - 1 else len(X); z = np.exp(-2j * np.pi * np.arange(i, j) / N)
        X[i:j] *= (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)
    return np.fft.irfft(X, N)[:len(x)]
def _rbj(kind, f, q, gain=0.0):
    w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w); A = 10 ** (gain / 40)
    if kind == 'lp': b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'hp': b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'bp': b = [al, 0, -al]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'pk': b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    return b, a
def curve(kind, f, q, freqs):
    """what lp, hp, bp or pk do at each of these frequencies, as complex gains"""
    b, a = _rbj(kind, f, q); z = np.exp(-2j * np.pi * freqs / SR); return (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)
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
    return gated(p)
def gated(p):
    """LUFS from the K-weighted power at every sample"""
    hop, c = int(0.1 * SR), np.r_[0, np.cumsum(p)]; a = np.arange(0, max(1, len(p) - 4 * hop), hop); b = (c[np.minimum(a + 4 * hop, len(p))] - c[a]) / (4 * hop); b = b[b > b.max() * 1e-7]
    return -0.691 + 10 * np.log10(b[b > 0.1 * b.mean()].mean()) if len(b) else -np.inf
def db(v): return 20 * np.log10(v + 1e-30)
def conv(x, ir):
    n = len(x) + len(ir); N = 1 << int(np.ceil(np.log2(n)))
    if x.dtype != float or ir.dtype != float: return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:len(x)]
    X = np.fft.rfft(x, N); X *= np.fft.rfft(ir, N); return np.fft.irfft(X, N)[:len(x)]          # in place, for the same reason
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
