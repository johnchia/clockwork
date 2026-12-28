# Sound for the invention. numpy only. Music box = plucked steel tines on a small wooden box; drums = analogue-style
# drum machine voices made from oscillators and noise. No samples.
import numpy as np, wave, sys
from piece import performance
from notation import name
SR = 44100
BPM = 106.0
BASS_TILT = 2.5      # dB per octave softer below A4 (on the ear's curve); a comb's low tines are never as loud as its middle
TOP_TILT = 1.0       # dB per octave softer above A5
LOW_VOICE_TRIM = 0.0   # dB on the lower voice, so the two voices read about equally loud on the ear's curve
rng = np.random.default_rng(7)

# ---------- small tools ----------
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

# ---------- music box ----------
DETUNE = {p: rng.normal(0, 2.5) for p in range(30, 110)}       # cents, fixed per tine: a real comb is never perfectly tuned
def tine(p):
    """one plucked tine at unit level, full ring. A cantilever: modes at 1, 6.27 and 17.55 times the fundamental;
    low tines carry lead weights, which pull those ratios down and add some body, so they get a little 2f and 3f."""
    f = 440.0 * 2 ** ((p - 69 + DETUNE[p] / 100) / 12)
    t1 = float(np.clip(1.35 * (523.0 / f) ** 0.4, 0.55, 2.0))    # ring time: long enough to sound like a comb, short enough that runs stay clear
    n = int(SR * t1 * 1.15); t = np.arange(n) / SR
    low = float(np.clip((392.0 - f) / 392.0, 0, 1))
    parts = [(1.0, 1.0, t1), (2.0, 0.035 + 0.22 * low, t1 * 0.45), (3.0, 0.012 + 0.10 * low, t1 * 0.3),
             (6.27 - 1.3 * low, 0.18, 0.28), (17.55 - 5.0 * low, 0.04, 0.08)]
    x = np.zeros(n)
    for r, a, t60 in parts:
        if f * r < 0.42 * SR: x += a * np.sin(2 * np.pi * f * r * t) * env(n, t60)
    # the pin letting go: a tiny bright tick
    k = int(0.004 * SR); tick = hp(rng.normal(0, 1, k * 4) * np.r_[np.hanning(2 * k)[k:], np.zeros(3 * k)], 2500)
    x[:len(tick)] += 0.07 * tick / (np.abs(tick).max() + 1e-9)
    x = fade_in(x, 1.0); return fade_out(x, 60)
def body_ir():
    """the little wooden box the comb is screwed to: a handful of short resonances"""
    r = np.random.default_rng(3); n = int(0.08 * SR); t = np.arange(n) / SR; ir = np.zeros(n)
    for f in np.geomspace(260, 6500, 56) * r.uniform(0.97, 1.03, 56):       # many broad, overlapping resonances: colour without favouring single notes
        ir += r.uniform(0.6, 1.0) * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * env(n, r.uniform(0.010, 0.022)) * (700 / f) ** 0.25
    return ir / np.sqrt((ir ** 2).sum())
_TINE = {}; _LEVEL = {}; BODY = body_ir()
def tine_cal(p):
    if p not in _TINE:
        x = tine(p); x = 0.55 * x + 0.45 * conv(x, BODY); _TINE[p] = x                       # the tine as heard through the box it sits on
        _LEVEL[p] = a_rms(np.r_[x[:int(0.25 * SR)], np.zeros(SR)])       # how loud its first quarter second reads to the ear's curve
    return _TINE[p], _LEVEL[p]

# ---------- drum machine voices ----------
def kick(vel=1.0):
    n = int(0.5 * SR); t = np.arange(n) / SR
    f = 47 + 95 * np.exp(-t / 0.028) + 60 * np.exp(-t / 0.006); ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t / 0.16) ; x = np.tanh(1.6 * x) / np.tanh(1.6)
    return fade_out(x * vel, 30)
def snare(vel=1.0):
    n = int(0.32 * SR); t = np.arange(n) / SR; r = np.random.default_rng(int(vel * 1000) + 11)
    tone = (np.sin(2 * np.pi * (182 + 40 * np.exp(-t / 0.01)) * t) * 0.8 + 0.5 * np.sin(2 * np.pi * 331 * t)) * np.exp(-t / 0.055)
    nz = r.normal(0, 1, n); nz = lp(hp(nz, 1400), 9000); nz = pk(nz, 4200, 1.2, 5) * np.exp(-t / (0.07 + 0.03 * vel))
    x = 0.75 * tone + 0.22 * nz; return fade_out(fade_in(x, 0.3) * vel, 20)
_METAL = None
def metal(n):
    """six square waves at the classic unrelated frequencies: the hiss of an analogue hi-hat"""
    global _METAL
    if _METAL is None or len(_METAL) < n:
        t = np.arange(max(n, SR)) / SR; x = sum(np.sign(np.sin(2 * np.pi * f * 1.9 * t + i)) for i, f in enumerate((205.3, 304.4, 369.6, 522.7, 540.0, 800.0)))
        x = lp(hp(bp(x, 8200, 0.9), 6000), 11000); _METAL = x / np.abs(x).max()
    return _METAL[:n].copy()
def hat(vel=1.0, open_=False):
    n = int((0.45 if open_ else 0.09) * SR); t = np.arange(n) / SR
    x = metal(n) * np.exp(-t / (0.11 if open_ else 0.016 + 0.01 * vel)); return fade_out(fade_in(x, 0.3) * vel, 10)
def clap(vel=1.0):
    n = int(0.3 * SR); t = np.arange(n) / SR; r = np.random.default_rng(5); nz = bp(r.normal(0, 1, n), 1250, 1.6); nz = hp(nz, 600)
    e = np.zeros(n)
    for d in (0.0, 0.011, 0.022): e += (t >= d) * np.exp(-(t - d).clip(0) / 0.006) * ((t - d) < 0.011)
    e += (t >= 0.033) * np.exp(-(t - 0.033).clip(0) / 0.07)
    x = nz * e; return fade_out(x / np.abs(x).max() * vel, 20)
def rim(vel=1.0):
    n = int(0.06 * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 1720 * t) + 0.6 * np.sin(2 * np.pi * 480 * t) + 0.4 * np.sin(2 * np.pi * 2900 * t)) * np.exp(-t / 0.009); return fade_in(x, 0.2) * vel * 0.4
def tom(f0, vel=1.0):
    n = int(0.38 * SR); t = np.arange(n) / SR; f = f0 * (1 + 0.45 * np.exp(-t / 0.03)); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.11)
    return fade_out(fade_in(x, 0.4) * vel, 20)
def ratchet(n_clicks, span):
    """winding the key: a run of pawl clicks"""
    n = int(span * SR) + 2000; x = np.zeros(n); r = np.random.default_rng(n_clicks)
    for i in range(n_clicks):
        k = int((i / n_clicks) ** 1.15 * span * SR); m = 700; t = np.arange(m) / SR
        c = (np.sin(2 * np.pi * (2300 + r.uniform(-150, 150)) * t) + 0.7 * np.sin(2 * np.pi * 3900 * t)) * np.exp(-t / 0.0022) * r.uniform(0.7, 1.0)
        x[k:k + m] += c
    return x

# ---------- time ----------
P = performance(); NB = len(P); S16 = 60.0 / BPM / 4
LEAD = 3.3                                    # seconds before bar 1: the key is wound
RIT_BAR = NB - 2                              # 0-based index of the bar that winds down (the last statement of the tune's tail)
def build_time():
    d = np.full(NB * 16 + 1, S16)
    for i in range(16): d[RIT_BAR * 16 + i] = S16 * (1 + 1.9 * (i / 15) ** 2.0)     # the spring running out
    d[(NB - 1) * 16:] = S16 * 3.4
    return LEAD + np.r_[0, np.cumsum(d)]
T16 = build_time()
def tt(bar, pos): return T16[bar * 16 + int(pos)] + (pos - int(pos)) * (T16[bar * 16 + int(pos) + 1] - T16[bar * 16 + int(pos)])

def box_events():
    """-> list of (time, pitch, voice 'U'/'L', gain_db)"""
    ev = []
    for vi, v in ((1, 'U'), (2, 'L')):
        g = 0
        for b, bar in enumerate(P):
            pos = 0
            for p, d in bar[vi]:
                if p is not None:
                    acc = 0.6 if pos % 4 == 0 else (0.0 if pos % 2 == 0 else -0.6)
                    lead = 1.5 if bar[3] == v else (0.0 if bar[3] is None else -1.0)
                    # written-out trill on the long leading note at the cadence into A (written bar 8)
                    if bar[0].startswith('8') and v == 'U' and pos == 12 and d == 4:
                        for k in range(7): ev.append((tt(b, 12 + k * 0.5), p + (1 if k % 2 else 0), v, -1.5 + 0.3 * k))
                    elif b == NB - 1: pass
                    else: ev.append((tt(b, pos), p, v, acc + lead))
                pos += d
    # last bar: the final chord, rolled up the comb
    t0 = tt(NB - 1, 0)
    for k, p in enumerate((50, 57, 62, 66, 69, 74, 78, 81, 86)): ev.append((t0 + 0.085 * k * (1 + 0.08 * k), p, 'L' if p < 70 else 'U', 0.5))
    return sorted(ev)

def render_box(events):
    end = events[-1][0] + 4.5; n = int(end * SR); out = {'U': np.zeros((n, 2)), 'L': np.zeros((n, 2))}
    by_pitch = {}
    for i, e in enumerate(events): by_pitch.setdefault(e[1], []).append(i)
    ref = np.median([tine_cal(p)[1] for p in by_pitch])
    for p, idx in by_pitch.items():
        x, lev = tine_cal(p)
        # every tine levelled to the same loudness on the ear's curve (through the box body), then a tilt: softer toward the bass, a touch softer at the very top
        g0 = (ref / lev) * 10 ** ((-BASS_TILT * max(0, 69 - p) - TOP_TILT * max(0, p - 81)) / 12 / 20)
        pan = float(np.clip((p - 69) / 30.0, -0.55, 0.55)); gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        for j, i in enumerate(idx):
            t, _, v, gdb = events[i]; t += rng.normal(0, 0.0018)
            a = int(t * SR); y = x * g0 * 10 ** ((gdb + (LOW_VOICE_TRIM if v == 'L' else 0) + rng.normal(0, 0.35)) / 20)
            if j + 1 < len(idx):                 # the damper touches the tine just before its pin comes round again
                stop = int((events[idx[j + 1]][0] - 0.012) * SR) - a
                if 0 < stop < len(y): y = fade_out(y[:stop].copy(), 10)
            y = y[:n - a]; out[v][a:a + len(y), 0] += gl * y; out[v][a:a + len(y), 1] += gr * y
    return out

# ---------- drums: what the kit plays in each bar ----------
def drum_events():
    """-> list of (time, voice, vel). Patterns are on the sixteenth grid; all of them are written for this piece."""
    ev = []
    def put(b, pos, v, vel): ev.append((tt(b, pos), v, vel))
    def hats8(b, soft=0.45, last16=False):
        for s in range(0, 16, 2): put(b, s, 'ch', soft * (1.0 if s % 4 == 0 else 0.7))
        if last16: put(b, 15, 'ch', soft * 0.5)
    def hats16(b, lvl=0.6, oh=None):
        for s in range(16):
            if s == oh: put(b, s, 'oh', lvl * 0.8)
            else: put(b, s, 'ch', lvl * (1.0, 0.42, 0.7, 0.42)[s % 4])
    def full(b, var, clapped=False, fill=None):
        if var == 0: ks, gs, oh = (0, 6, 10), (15,), 14
        else: ks, gs, oh = (0, 3, 10, 11), (7, 9), 6
        for s in ks: put(b, s, 'kick', 1.0 if s == 0 else 0.85)
        for s in (4, 12):
            if fill and s >= 12: continue
            put(b, s, 'snare', 1.0)
            if clapped: put(b, s, 'clap', 0.8)
        for s in gs:
            if not (fill and s >= 12): put(b, s, 'snare', 0.28)
        if fill: 
            for s in range(16):
                if s < 12: put(b, s, 'oh' if s == oh and oh < 12 else 'ch', 0.6 * (1.0, 0.42, 0.7, 0.42)[s % 4])
        else: hats16(b, 0.6, oh)
        if fill == 'roll':
            for k in range(8): put(b, 12 + k * 0.5, 'snare', 0.3 + 0.09 * k)
        if fill == 'toms': tune_rhythm(b, 8 if False else 12, short=True)
    def tune_rhythm(b, start, short=False, lvl=0.9):
        """the kit knocks out the rhythm of the tune's first five notes (long, short-short, long, long) on the toms"""
        if short:   # squeezed into one beat: four quick knocks
            for k, (s, v) in enumerate(((0, 't3'), (1, 't3'), (2, 't2'), (3, 't1'))): put(b, start + s, v, lvl * (0.75 + 0.08 * k))
        else:
            for s, v, a in ((0, 't1', 1.0), (2, 't1', 0.7), (3, 't2', 0.8), (4, 't2', 1.0), (6, 't3', 1.0)): put(b, start + s, v, lvl * a)
    def light(b, k=True):
        hats8(b, 0.5, last16=(b % 2 == 1))
        if k: put(b, 0, 'kick', 0.8); put(b, 10, 'kick', 0.65)
        put(b, 4, 'rim', 0.7); put(b, 12, 'rim', 0.8)
    def half(b, build=0.0):
        put(b, 0, 'kick', 0.9); put(b, 11, 'kick', 0.6); put(b, 8, 'snare', 0.85); put(b, 8, 'clap', 0.45)
        for s in range(0, 16, 2): put(b, s, 'oh' if s == 14 else 'ch', 0.42 * (1.0 if s % 4 == 0 else 0.7))
        if build:
            for s in range(1, 16, 2): put(b, s, 'ch', 0.16 + 0.3 * build)
    def turned(b):
        """the beat turned over, for the tune turned over: kick on the backbeats, rim on the downbeats, hats on the off-beats"""
        put(b, 0, 'rim', 0.8); put(b, 8, 'rim', 0.8); put(b, 4, 'kick', 0.9); put(b, 12, 'kick', 0.9); put(b, 15 if b % 2 else 11, 'kick', 0.5)
        for s in (2, 6, 10, 14): put(b, s, 'ch', 0.55)
        for s in (3, 7): put(b, s, 'ch', 0.25)
    for b in range(NB):
        n = b + 1                                   # bar number in playing order, from 1
        if n <= 2: pass                             # the box alone
        elif n <= 4: hats8(b, 0.4, last16=(n == 4))
        elif n <= 7: light(b, k=True)
        elif n == 8: light(b); [put(b, 14 + k * 0.5, 'snare', 0.25 + 0.1 * k) for k in range(4)]
        elif n <= 14: light(b); put(b, 6, 'kick', 0.6)
        elif n == 15: light(b); put(b, 6, 'kick', 0.6)
        elif n == 16: hats8(b, 0.5); put(b, 0, 'kick', 0.8); put(b, 4, 'rim', 0.7); tune_rhythm(b, 8)       # the kit answers with the tune's rhythm, into the repeat
        elif n <= 32:                               # the repeat: the whole kit
            last_of_four = (n - 16) % 4 == 0
            if n == 24: full(b, 1, fill='roll')
            elif n == 32: full(b, 1, fill=None) if False else (put(b, 0, 'kick', 1.0), put(b, 4, 'snare', 1.0), put(b, 8, 'snare', 0.7), put(b, 10, 'kick', 0.7), [put(b, s, 'ch', 0.5 * (1.0, 0.42, 0.7, 0.42)[s % 4]) for s in range(12)], put(b, 12, 'oh', 0.5))
            else: full(b, (n - 17) % 2, fill='toms' if (last_of_four and n != 32) else None)
        elif n <= 36: half(b)
        elif n <= 39: half(b, build=(n - 36) / 4)
        elif n == 40: half(b, build=1.0); tune_rhythm(b, 12, short=True)
        elif n <= 45: full(b, (n - 41) % 2, fill='toms' if n == 44 else None)
        elif n == 46:                               # half close: two hits with the box, then the kit alone answers in the gap
            put(b, 0, 'kick', 1.0); put(b, 4, 'snare', 1.0); put(b, 4, 'clap', 0.7); put(b, 0, 'ch', 0.6); put(b, 2, 'ch', 0.4); put(b, 6, 'oh', 0.5)
            tune_rhythm(b, 8)
        elif n <= 50: turned(b)
        elif n <= 52: full(b, (n - 51) % 2)
        elif n == 53:
            for s in (0, 4, 8, 12): put(b, s, 'kick', 0.9)
            for s in range(16): put(b, s, 'snare', 0.18 + 0.045 * s); put(b, s, 'ch', 0.4)
        elif n == 54:                               # held breath
            put(b, 0, 'kick', 1.0); put(b, 0, 'clap', 0.7); put(b, 4, 'snare', 0.9); put(b, 6, 'snare', 0.5); put(b, 8, 'kick', 1.0); put(b, 8, 'oh', 0.6)
        elif n <= 58: full(b, (n - 55) % 2, clapped=True, fill='roll' if n == 58 else None)
        elif n == 59:
            full(b, 0, clapped=True, fill='x'); tune_rhythm(b, 8)
        elif n == 60: put(b, 0, 'kick', 1.0); put(b, 0, 'oh', 0.5)                 # the kit stops; the box winds down alone
    return sorted(ev)

def render_drums(events, n):
    V = {'kick': kick, 'snare': snare, 'clap': clap, 'rim': rim, 'ch': lambda v: hat(v), 'oh': lambda v: hat(v, True),
         't1': lambda v: tom(92, v), 't2': lambda v: tom(128, v), 't3': lambda v: tom(176, v)}
    PAN = {'kick': 0, 'snare': 0.05, 'clap': -0.1, 'rim': 0.25, 'ch': 0.2, 'oh': 0.2, 't1': -0.3, 't2': 0.0, 't3': 0.3}
    GROUP = {'kick': 'kick', 'snare': 'snare', 'clap': 'snare', 'rim': 'snare', 'ch': 'hats', 'oh': 'hats', 't1': 'toms', 't2': 'toms', 't3': 'toms'}
    out = {g: np.zeros((n, 2)) for g in ('kick', 'snare', 'hats', 'toms')}; cache = {}
    hat_times = sorted(t for t, v, _ in events if v in ('ch', 'oh'))
    for t, v, vel in events:
        key = (v, round(vel, 2))
        if key not in cache: cache[key] = V[v](vel)
        y = cache[key]; a = int(t * SR)
        if v == 'oh':                               # the next hat chokes an open one
            nxt = [h for h in hat_times if h > t + 1e-4]
            if nxt and int((nxt[0] - t) * SR) < len(y): y = fade_out(y[:int((nxt[0] - t) * SR)].copy(), 8)
        y = y[:n - a]; p = PAN[v]; gl, gr = np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)
        out[GROUP[v]][a:a + len(y), 0] += gl * y; out[GROUP[v]][a:a + len(y), 1] += gr * y
    return out

def room_ir(t60=0.75, seed=1):
    """a small bright room: decaying noise, the top dying faster; left and right different"""
    r = np.random.default_rng(seed); n = int(t60 * 1.3 * SR); t = np.arange(n) / SR; ir = np.zeros((n, 2))
    for c in (0, 1):
        x = r.normal(0, 1, n); lo = lp(x, 2500) * env(n, t60); hi = hp(x, 2500) * env(n, t60 * 0.55)
        y = lo + hi; y[:int(0.012 * SR)] = 0; ir[:, c] = hp(y, 250)
    return ir / np.sqrt((ir ** 2).sum(0)).mean()

if __name__ == '__main__':
    ev = box_events(); box = render_box(ev); n = len(box['U'])
    dev = drum_events(); dr = render_drums(dev, n)
    wind = np.zeros((n, 2))
    for k, (t0, cl, sp) in enumerate(((0.25, 9, 0.62), (1.15, 10, 0.66), (2.05, 11, 0.7))):
        y = ratchet(cl, sp); a = int(t0 * SR); wind[a:a + len(y), 0] += 0.8 * y; wind[a:a + len(y), 1] += 0.6 * y
    y = ratchet(1, 0.01); a = int((tt(NB - 1, 0) + 3.2) * SR); wind[a:a + len(y), 0] += 0.5 * y[:n - a]; wind[a:a + len(y), 1] += 0.4 * y[:n - a]      # the works stopping
    stems = dict(boxU=box['U'], boxL=box['L'], wind=wind, **dr)
    np.savez('stems.npz', **{k: v.astype(np.float32) for k, v in stems.items()})
    np.save('box_events.npy', np.array([(t, p, 0 if v == 'U' else 1, g) for t, p, v, g in ev]))
    np.save('drum_events.npy', np.array([(t, ['kick', 'snare', 'clap', 'rim', 'ch', 'oh', 't1', 't2', 't3'].index(v), vel) for t, v, vel in dev]))
    np.save('bar_times.npy', np.array([tt(b, 0) for b in range(NB)] + [tt(NB - 1, 0) + 16 * S16 * 3.4]))
    print('rendered %.1f s; %d box notes, %d drum hits; bar 1 at %.2f s, last chord at %.2f s' % (n / SR, len(ev), len(dev), tt(0, 0), tt(NB - 1, 0)))
    for k, v in stems.items() if '-v' in sys.argv else []: print('  %-6s peak %6.1f dB  rms %6.1f dB' % (k, db(np.abs(v).max()), db(np.sqrt((v ** 2).mean()))))
