# Hi-hats, crashes and rides. As in drums.py, each hit gets its own generator r, so no two are quite alike.
import numpy as np
from ..dsp import SR, fade_in, fade_out, hp, lp, bp, pk, ring

# ---------- hi-hats ----------
_METAL = None
def metal(n):
    """six square waves at the classic unrelated frequencies: the hiss of an analogue hi-hat"""
    global _METAL
    if _METAL is None or len(_METAL) < n:
        t = np.arange(max(n, SR)) / SR; x = sum(np.sign(np.sin(2 * np.pi * f * 1.9 * t + i)) for i, f in enumerate((205.3, 304.4, 369.6, 522.7, 540.0, 800.0)))
        x = lp(hp(bp(x, 8200, 0.9), 6000), 11000); _METAL = x / np.abs(x).max()
    return _METAL[:n].copy()
def hat(vel, r):                                     # a tick; its colour and length differ each time, its loudness only a little
    n = int(0.07 * SR); t = np.arange(n) / SR; a = int(r.integers(SR - n)); c = 9500 * 2 ** r.uniform(-0.35, 0.35); e = (0.006 + 0.014 * vel) * 2 ** r.uniform(-0.4, 0.4)
    x = lp(lp(metal(SR)[a:a + n], c), c) * np.exp(-t / e)
    x *= HAT_LEVEL / np.sqrt(np.sqrt((x ** 2).mean() * 0.02 / e) * np.abs(x).max()) * 10 ** (r.normal(0, 0.7) / 20); return fade_out(fade_in(x, 0.3) * vel, 10)
HAT_LEVEL = 0.11                                     # each tick is levelled halfway between its loudness and its peak, so none sticks out
def open_hat(vel, r):                                # the hiss between the beats
    n = int(0.24 * SR); t = np.arange(n) / SR; a = int(r.integers(SR - n)); c = 9000 * 2 ** r.uniform(-0.15, 0.15)
    x = lp(metal(SR)[a:a + n], c) * np.exp(-t / (0.085 * r.uniform(0.9, 1.1))); x /= np.sqrt((x ** 2).mean()); return vel * 0.12 * fade_out(fade_in(x, 1.0), 40)
def foot(vel, r):
    """the hi-hat closed by the foot: two cymbals meeting, a short dull 'chick'"""
    n = int(0.16 * SR); t = np.arange(n) / SR; a = int(r.integers(SR - n)); x = bp(metal(SR)[a:a + n], 6500, 0.5); x /= np.abs(x).max(); nz = lp(hp(r.normal(0, 1, n), 1800), 7500); nz /= np.abs(nz).max()
    e = np.minimum(1, t / 0.004) * np.exp(-t / 0.022) + 0.12 * np.exp(-t / 0.06); return vel * fade_out((0.5 * x + 0.8 * nz) * e + 0.15 * np.sin(2 * np.pi * 330 * t) * np.exp(-t / 0.012), 20)

# ---------- crashes ----------
def crash(vel, r):                                   # a soft cymbal, washing away over two bars
    n = int(3.2 * SR); t = np.arange(n) / SR; nz = np.random.default_rng([61, int(r.integers(1000))]).normal(0, 1, n)
    x = 0.6 * hp(lp(nz, 9000), 2500) + 1.2 * np.tile(metal(SR), 4)[:n]; x = x * (0.7 * np.exp(-t / 0.75) + 0.3 * np.exp(-t / 0.08)); return vel * fade_out(fade_in(x / np.abs(x).max(), 3), 400)
_CRASH = {}
def _crash_bank(take):
    """one crash cymbal as (dark, bright) halves: hundreds of unrelated tones, evenly packed across the range, over a bed of noise that fills the cracks.
    They all start together: if the high ones came late, it would sound like a struck spring. Heard alone it is close to a splash of noise, so keep it inside the band"""
    if take not in _CRASH:
        r = np.random.default_rng([97, take]); m = np.random.default_rng(98); n = int(5.0 * SR); t = np.arange(n) / SR; halves = []
        for lo, hi, count, d0 in ((380, 3200, 260, 1.5), (3200, 12500, 420, 0.85)):
            h = np.zeros(n); edges = np.linspace(lo, hi, count + 1)
            for a, b in zip(edges[:-1], edges[1:]):          # one tone in each slot: no gaps, and no close pairs to beat slowly
                f = m.uniform(a, b); d = d0 / (1 + 0.5 * f / hi) * m.uniform(0.85, 1.15); k = min(n, int(6 * d * SR)); u = t[:k]
                h[:k] += m.uniform(0.6, 1.0) * min(1, f / 900) * np.sin(2 * np.pi * f * u + r.uniform(0, 6.28)) * np.exp(-u / d)
            nz = r.normal(0, 1, n); nz = lp(hp(nz, lo * 1.3), hi) * np.exp(-t / (d0 * 0.8)); unit = lambda y: y / np.sqrt((y[:SR // 2] ** 2).mean()); halves.append(unit(h) + 0.6 * unit(nz))
        _CRASH[take] = halves
    return _CRASH[take]
def live_crash(vel, r):
    """a big cymbal hit with the shoulder of the stick; harder hits are brighter"""
    dark, bright = _crash_bank(int(r.integers(3))); n = len(dark); t = np.arange(n) / SR; k = lp(hp(r.normal(0, 1, n), 2500), 9000) * np.exp(-t / 0.012)
    y = 0.8 * dark + (0.35 + 0.5 * vel) * bright + 1.0 * vel * k / np.abs(k).max(); return vel * fade_out(fade_in(y / np.abs(y).max(), 0.5), 500)
def _resonators(x, delays, back, damp):
    """x (complex) through a ring of short echoes that feed each other, all of unrelated lengths, so their
    overtones never line up. Every trip round loses some highs (damp). -> stereo"""
    D = np.array(delays); K = len(D); block = int(D.min()) - 2; n = len(x); pad = int(D.max()) + 2; buf = np.zeros((K, n + pad + block), complex); out = np.zeros((n, 2)); M = back * (np.eye(K) - 2.0 / K)
    side = np.linspace(-0.9, 0.9, K)[np.argsort(np.argsort(np.sin(np.arange(K) * 2.4)))]; gl, gr = np.cos((side + 1) * np.pi / 4), np.sin((side + 1) * np.pi / 4)
    for a in range(0, n, block):
        m = min(block, n - a); got = np.empty((K, m), complex)
        for k in range(K): i = pad + a - D[k]; s = buf[k, i - 1:i + m + 1]; got[k] = (1 - damp) * s[1:-1] + damp / 2 * (s[:-2] + s[2:])
        buf[:, pad + a:pad + a + m] = x[a:a + m] + M @ got; out[a:a + m, 0] = (gl @ got).real; out[a:a + m, 1] = (gr @ got).real
    return out
_WASH = {}; WASH = dict(             # the crash of [parts] 'crash sound wash', and a smaller cymbal with more metal in it
    wash=      dict(short=300, long=1900, floor=110, size=1.5, top=9000, bend=0.4, swell=0.5, stick=1.4, shine=4.0),
    **{'wash-small': dict(short=120, long=700, floor=210, size=1.0, top=10500, bend=0.25, swell=0.0, stick=1.6, shine=5.0)})
# short, long: the resonators' shortest and longest echo in samples (longer = a larger cymbal). floor, top: the lowest and highest Hz. size: how far down the low modes are moved.
# bend: how hard they bend the tones. swell: how much of that arrives only after the hit. stick: extra level of the first instant. shine: dB of lift at 9.5 kHz
def wash_crash(vel, r, kind='wash'):
    """a crash grown out of a low thump: the low modes of the plate bend the phase of a few higher tones so far that they break into a churning wash. The bending follows
    the low modes, so the sound is brightest while the plate swings widest and closes down as it settles. Then it rings through inharmonic resonators"""
    W = WASH[kind]; key = (int(r.integers(3)), round(vel * 5), kind)
    if key not in _WASH:
        q = np.random.default_rng([103, key[0]]); m = np.random.default_rng(104); n = int(5.5 * SR); t = np.arange(n) / SR; hard = key[1] / 5; pair = []
        for bus in (0, 1):
            low = np.zeros(n)
            for f in np.exp(m.uniform(np.log(95), np.log(780), 5)) / W['size']: low += m.uniform(0.4, 1) * np.sin(2 * np.pi * f * t + q.uniform(0, 6.28)) * np.exp(-t / (1.5 * (200 / f) ** 0.25 * m.uniform(0.7, 1.3)))
            low = low / np.sqrt((low[:SR // 4] ** 2).mean()) * np.minimum(1, t / 0.004); bend = W['bend'] * (3.2 + 5.5 * hard) * low; x = np.zeros(n, complex)
            bend *= 1 - W['swell'] * np.exp(-t / 0.07); bend *= np.exp(t / 1.5 * 0.9); edges = np.geomspace(2.2 * W['floor'], W['top'], 26 + 1)          # the second factor makes the bending outlast the thump. Without it the tones come out bare at the end, and whistle
            for lo, hi in zip(edges[:-1], edges[1:]): f = m.uniform(lo, hi); x += min(1, f / 3000) ** 0.4 * m.uniform(0.6, 1) * np.exp(1j * (2 * np.pi * f * t + bend * (f / 3000) ** 0.5 + q.uniform(0, 6.28))) * np.exp(-t / (1.0 / (1 + f / 9000)))
            x *= (5 / 26) ** 0.5
            pair.append(x * np.minimum(1, t / 0.0015))
        y = sum((1 - 0.8) * 0.5 * np.stack([x.real, x.imag], 1) + 0.8 * _resonators(x * 0.3, m.integers(W['short'], W['long'], 12), 0.92, 0.10 + 0.05 * bus) for bus, x in enumerate(pair))
        y = np.stack([lp(pk(pk(hp(hp(y[:, c], W['floor']), 0.8 * W['floor']), 3000, 0.7, -5.0), 9500, 0.6, W['shine']), 15000) for c in (0, 1)], 1); y *= (1 + W['stick'] * np.exp(-t / 0.05))[:, None]; _WASH[key] = y / np.abs(y).max()
    y = _WASH[key].mean(1); return vel * fade_out(y / np.abs(y).max(), 500)

# ---------- rides ----------
_RIDE = np.random.default_rng(71); _RIDE = [(f, _RIDE.uniform(0.3, 1.0), _RIDE.uniform(0, 6.28)) for f in np.geomspace(420, 10500, 70) * _RIDE.uniform(0.96, 1.04, 70)]
def ride(vel, r):
    """a thick cymbal: dozens of unrelated tones, a clear ping from the stick, and a wash that builds when it is hit hard"""
    n = int(2.4 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for f, a, ph in _RIDE: x += a * r.uniform(0.7, 1.3) * np.sin(2 * np.pi * f * t + ph) * np.exp(-t / (0.9 / (1 + f / 4000))) * (1.0 if f > 2500 else 0.45)
    x /= np.abs(x).max(); k = bp(r.normal(0, 1, n), 5200, 0.8) * np.exp(-t / 0.004); return vel * fade_out(0.75 * x * (0.35 + 0.65 * np.exp(-t / 0.12)) + 0.5 * k / np.abs(k).max(), 100)
# The first jazz_ride sounded like a spring to the user. Its 190 tones, each 2% above the last, stood 100 to 200 Hz apart where the ear is keenest and were heard one by one, and its wash swelled in
# after the stroke. This one has a tone every 9 Hz, as a plate has, and all of it starts with the stroke. How loud each range is and how long it lasts was measured from a recorded ride, which also
# slides downwards as it rings, so that alone doesn't make a spring. What gave the second version its sharp metallic edge was a ping of 50 ms: in the recording it is over in 10.
_RANGE = np.log((275, 600, 1200, 2300, 4000, 6500, 10000, 16000)); _WIDTH = np.array((250, 400, 800, 1400, 2000, 3000, 4000, 8000))          # Hz: the middle and width of each range
_STICK = (-28, -21, -23, -11, -8, -4.5, -7, -10)          # dB of the first instant, for a firm stroke
_AFTER = (-27, -18, -22, -18.5, -14, -13, -12, -22)          # dB of the wash as it begins
_LASTS = (1.15, 0.9, 1.4, 1.3, 0.97, 0.6, 0.3, 0.08)          # seconds for the wash to fall by 9 dB
JAZZ_RIDE = dict(metal=1.3, crash=0.18, apart=9.0, lasts=0.6)          # metal: how unequal the tones are; at 0 it is close to a hiss. crash: how much of the wash comes from the small crash (wash-small), whose churning fills the gaps between the tones: at 0.35 the user heard white noise. apart: Hz between the tones. lasts: the ringing against the recording's, which was made close up
_JAZZ = {}
def jazz_ride(vel, r, kind=JAZZ_RIDE):
    """a thin, dark cymbal: the tick of a wooden stick, then a long shimmer that the next stroke adds to. A light stroke has hardly any tick. Six strokes are worked out once, each on a slightly different spot"""
    take = int(r.integers(6)); key = (take, *kind.values()); n = int(4.5 * SR); t = np.arange(n) / SR
    if key not in _JAZZ:
        m = np.random.default_rng(127); q = np.random.default_rng([131, take]); edges = np.arange(200, 18000, kind['apart']); f = m.uniform(edges[:-1], edges[1:]); x = np.log(f); at = lambda v: np.interp(x, _RANGE, v)
        odd = kind['metal']; a = np.exp(odd * m.normal(0, 1, len(f)).clip(-3, 2.0) - odd ** 2) * q.uniform(0.6, 1.2, len(f)) * np.exp(1j * q.uniform(0, 6.28, len(f))); dense = lambda dB: 10 ** (at(np.array(dB) - 10 * np.log10(_WIDTH / 2 / kind['apart'])) / 20); spin = 2j * np.pi * f
        stick = ring(a * dense(_STICK), spin - 1 / 0.010, n); wash = ring(a * dense(_AFTER), spin - 1 / (kind['lasts'] * np.exp(at(np.log(_LASTS))) * m.uniform(0.85, 1.15, len(f))), n); level = lambda y: np.sqrt((y[int(0.1 * SR):int(0.5 * SR)] ** 2).mean()); share = kind['crash']; pair = []
        for hard in (0.4, 1.0): y = wash_crash(hard, np.random.default_rng([163, take]), 'wash-small')[:n] * (1 - 0.6 * np.exp(-t / 0.03)) * np.exp(-t * (1 / kind['lasts'] - 1)); pair.append((1 - share) ** 0.5 * wash + share ** 0.5 * y * level(wash) / level(y))          # without the crash's own first blow
        _JAZZ[key] = *pair, stick
    soft, hard, stick = _JAZZ[key]; v = min(1.0, vel); y = lp(soft + (hard - soft) * v, 5500 + 9000 * v) + (v / 0.8) ** 1.3 * lp(stick, 3500 + 12000 * v ** 1.5)
    return 0.3 * vel ** 1.25 * fade_out(fade_in(y, 0.3 + 2.5 * max(0.0, 0.7 - v)), 400)
