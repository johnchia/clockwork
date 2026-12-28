# The instruments: each function returns the sound of one note or hit. render.py decides when they play and how loud.
import numpy as np
from .song import SONG
from .dsp import SR, env, fade_in, fade_out, hp, lp, bp, conv, a_rms
rng = np.random.default_rng(11)          # one shared stream, also used by render.py for timing and level: adding or removing a draw shifts everything after it

# ---------- glockenspiel: steel bars struck with hard mallets, in a shallow wooden case ----------
TUNING = dict(lead=SONG.tuning.get('glock1', 3.0), follow=SONG.tuning.get('glock2', -3.0), chords=SONG.tuning.get('organ', 0.0))      # cents; 'chords' is the organ and the bells struck with it
RING = dict(lead=2.4, follow=2.6, chords=2.0)             # seconds to -60 dB at C6
SOUNDS_UP = 12                                            # semitones above the written note: like the real instrument, it sounds higher than it is written
WOBBLE = {(l, p): rng.normal(0, 2.0) for l in TUNING for p in range(30, 100)}       # cents, fixed per bar
rng.normal(0, 2.0, 70)                                    # draws of a bass part that is gone; kept so the rest of the stream stays put
def body_ir():
    """the shallow wooden case the bars sit in: a handful of short resonances"""
    r = np.random.default_rng(3); n = int(0.08 * SR); t = np.arange(n) / SR; ir = np.zeros(n)
    for f in np.geomspace(260, 6500, 56) * r.uniform(0.97, 1.03, 56):       # many broad, overlapping resonances: colour without favouring single notes
        ir += r.uniform(0.6, 1.0) * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * env(n, r.uniform(0.010, 0.022)) * (700 / f) ** 0.25
    return ir / np.sqrt((ir ** 2).sum())
BODY = body_ir()
BAR_MODES = ((1.0, 4.7300), (2.756, 7.8532), (5.404, 10.9956), (8.933, 14.1372))      # a bar free at both ends: frequency ratio, and the root that gives the mode's shape
def bar_shape(k, x):
    """how far mode k moves at x (0 to 1 along the bar), i.e. how strongly a mallet there sets it off"""
    s = (np.cosh(k) - np.cos(k)) / (np.sinh(k) - np.sin(k)); return (np.cosh(k * x) + np.cos(k * x) - s * (np.sinh(k * x) + np.sin(k * x))) / 2
def bell(layer, p, hard=0.6, take=0):
    """one struck bar. hard (0 to 1): a harder stroke touches the bar for less time, which lets more of the high modes through.
    take: strokes land in slightly different places, which changes the mix of modes."""
    r = np.random.default_rng([p, take]); f = 440.0 * 2 ** ((p - 69 + (TUNING[layer] + WOBBLE[(layer, p)]) / 100) / 12)
    t1 = float(np.clip(RING[layer] * (1046.5 / f) ** 0.5, 0.9, 3.8)); n = int(SR * t1 * 1.05); t = np.arange(n) / SR
    contact = 0.00042 - 0.00022 * hard; where = 0.5 + r.uniform(0.05, 0.10) * r.choice((-1, 1)); x = np.zeros(n)
    for i, (ratio, k) in enumerate(BAR_MODES):
        fm = f * ratio
        if fm > 0.42 * SR: break
        u = 2 * fm * contact; push = np.pi / 4 if abs(u - 1) < 1e-6 else abs(np.cos(np.pi * u / 2) / (1 - u * u))      # spectrum of a half-sine push
        a = bar_shape(k, where) / abs(bar_shape(4.73, 0.5)) * push; t60 = t1 / ratio ** 0.9
        x += a * np.sin(2 * np.pi * fm * t) * env(n, t60)
        if i == 0: x += 0.12 * a * np.sin(2 * np.pi * (fm + 0.7) * t + 1.0) * env(n, t60)                              # the bar's slow shimmer
    k = int(0.003 * SR); click = bp(r.normal(0, 1, k * 4) * np.r_[np.hanning(2 * k)[k:], np.zeros(3 * k)], 3800, 0.8)      # the mallet itself
    x[:len(click)] += (0.03 + 0.05 * hard) * click / (np.abs(click).max() + 1e-9)
    x = fade_out(fade_in(x, 0.2), 60); return 0.8 * x + 0.2 * conv(x, BODY)
_B = {}; _LEVEL = {}; TAKES = 3
def bell_take(layer, p, hard, take):
    key = (layer, p, hard, take % TAKES)
    if key not in _B: _B[key] = bell(*key)
    return _B[key]
def bell_level(layer, p):
    """how loud the first quarter second of a middling stroke reads to the ear's curve"""
    if (layer, p) not in _LEVEL: _LEVEL[(layer, p)] = a_rms(np.r_[bell_take(layer, p, 0.6, 0)[:int(0.25 * SR)], np.zeros(SR)])
    return _LEVEL[(layer, p)]

# ---------- the organ: chords on two ranks of soft pipes, and a pedal ----------
def wander(r, n, rate):
    """a slow random drift, about -1 to 1: a new random target every 1/rate seconds, joined smoothly"""
    k = int(n / SR * rate) + 3; pts = r.uniform(-1, 1, k); x = np.arange(n) / SR * rate; i = x.astype(int); u = x - i; u = u * u * (3 - 2 * u)
    return pts[i] * (1 - u) + pts[i + 1] * u
_AIR = {}
def air(p, f):
    """four seconds of the wind heard through one pipe: noise gathered around its second overtone"""
    if p not in _AIR: x = bp(np.random.default_rng([31, p]).normal(0, 1, 4 * SR), min(3 * f, 4000), 0.8); _AIR[p] = x / np.sqrt((x ** 2).mean())
    return _AIR[p]
def pipe(p, cents, dur, amps, speak, release, r, chiff, breath, drift=2.0, sway=0.05):
    """one pipe. amps: strength of each harmonic. It speaks from the top down: a puff of air and the upper harmonics first, the
    fundamental last (speak = seconds). While it sounds, its pitch wanders by up to drift cents and its strength by up to sway."""
    f = 440.0 * 2 ** ((p - 69 + cents / 100) / 12); n = int((dur + 4 * release) * SR); t = np.arange(n) / SR
    phase = 2 * np.pi * np.cumsum(f * 2 ** (drift * wander(r, n, 0.7) / 1200)) / SR
    z = np.exp(1j * phase); h = np.ones(n, complex); x = np.zeros(n)
    for k, a in enumerate(amps, 1):
        h *= z
        if f * k > 6000: break
        x += a * h.imag * np.minimum(1, t / (speak / k ** 0.5)) * (1 + (0.5 * np.exp(-t / 0.05) if k in (2, 3) else 0))
    wind = np.resize(np.roll(air(p, f), int(r.integers(4 * SR))), n)
    x = x * (1 + sway * wander(r, n, 1.1)) + wind * (breath * np.minimum(1, t / 0.05) + chiff * np.minimum(1, t / 0.006) * np.exp(-t / 0.035))
    return fade_out(x * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / release)), 20)
def organ_note(p, dur, cents, bright, seed):
    """a chord note: two pipes a few cents apart, one on each side. Neighbouring notes swap sides, as pipes do in an organ case.
    bright: where the upper harmonics start to fall away, in Hz. seed: makes each note's drift and air its own."""
    r = np.random.default_rng([17, p, seed]); f = 440.0 * 2 ** ((p - 69) / 12); side = 1 if p % 2 else -1; out = np.zeros((int((dur + 1.0) * SR), 2))
    amps = [1 / k / np.sqrt(1 + (f * k / bright) ** 4) for k in range(1, 13)]
    for pan, c, g in ((0.96 * side, +5.0, 1.0), (-0.92 * side, -5.0, 0.9)):
        y = g * pipe(p, cents + c, dur, amps, 0.08, 0.2, r, chiff=0.5, breath=0.035, drift=8.0, sway=0.4); a = int(r.uniform(0, 0.012) * SR)      # no two pipes speak at quite the same moment
        out[a:a + len(y), 0] += np.cos((pan + 1) * np.pi / 4) * y; out[a:a + len(y), 1] += np.sin((pan + 1) * np.pi / 4) * y
    return out
def pedal_note(p, dur, cents, seed):
    """a stopped pipe (odd harmonics) with a quieter open pipe an octave above it"""
    r = np.random.default_rng([19, p, seed]); lo = pipe(p, cents, dur, (1, 0, 0.22, 0, 0.07), 0.07, 0.09, r, chiff=0.10, breath=0.009, drift=1.2)
    hi = pipe(p + 12, cents, dur, (0.32, 0.096), 0.06, 0.09, r, chiff=0.02, breath=0.003, drift=1.2); return lo + hi

# ---------- electric piano, after a Rhodes: a struck tine in front of a magnetic pickup ----------
def keys_note(p, dur, vel, r):
    """The tine swings almost purely; the pickup, set a little off its centre, bends that into a warmer tone. A harder stroke swings
    wider, so it barks, and mellows as it dies away. The bright ping at the start is the tine's own second mode."""
    f = 440.0 * 2 ** ((p - 69 + r.uniform(-0.015, 0.015)) / 12)
    n = int((dur + 0.35) * SR); t = np.arange(n) / SR; ring = 4.5 * (261.6 / f) ** 0.5
    swing = (0.35 + 0.75 * vel) * (0.55 * np.exp(-t / 0.35) + 0.45) * env(n, ring) * np.minimum(1, t / 0.0015); ph = 2 * np.pi * f * t
    d = swing * np.sin(ph) + 0.32; x = 1 / (1 + 1.6 * d * d); x = np.diff(x, prepend=x[0]) * SR / (2 * np.pi * f)             # the pickup hears how fast the field changes
    x += 0.10 * vel * np.sin(6.27 * ph) * env(n, 0.35) + 0.035 * vel * np.sin(2 * np.pi * 1.003 * f * t + 1) * env(n, ring)    # the ping, and the tone bar slightly apart
    k = int(0.012 * SR); x[:k] += 0.02 * vel * lp(r.normal(0, 1, k), 1800) * np.hanning(k)                                    # the hammer
    x = lp(x, 2200 + 2600 * vel) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.07)); return fade_out(x, 20)

# ---------- chord stabs: a short, soft organ-like chord whose brightness snaps shut ----------
def stab_note(p, dur, bright, r):
    n = int((dur + 0.5) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2)); side = 1 if p % 2 else -1
    shut = bright * (0.45 + 1.1 * np.exp(-t / 0.09)); e = np.minimum(1, t / 0.004) * np.exp(-t / 0.35) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.09))
    for pan, cents in ((0.75 * side, 6.0), (-0.75 * side, -6.0)):
        f = 440.0 * 2 ** ((p - 69 + cents / 100) / 12); ph = 2 * np.pi * f * t + r.uniform(0, 6.28); x = np.zeros(n)
        for k in range(1, 16):
            if f * k > 6500: break
            x += np.sin(k * ph) / k / np.sqrt(1 + (f * k / shut) ** 4)
        out[:, 0] += np.cos((pan + 1) * np.pi / 4) * x * e; out[:, 1] += np.sin((pan + 1) * np.pi / 4) * x * e
    k = int(0.02 * SR); out[-k:] *= np.linspace(1, 0, k)[:, None]; return out

# ---------- the bass ----------
def bass_note(p, dur, vel, r):
    """a warm, round bass: a plain low tone, plus a few overtones that open and close at the start of each note, so it can be followed on small speakers"""
    f = 440.0 * 2 ** ((p - 69) / 12); n = int((dur + 0.12) * SR); t = np.arange(n) / SR; ph = 2 * np.pi * f * t; x = np.sin(ph)
    bright = 420 + 800 * vel * r.uniform(0.9, 1.1) * np.exp(-t / 0.09)
    for k in range(2, 9): x += np.sin(k * ph) / k * 0.9 / np.sqrt(1 + (f * k / bright) ** 4)
    x = np.tanh(0.9 * x) * np.minimum(1, t / 0.006) * (0.8 + 0.2 * np.exp(-t / 0.15)) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.025)); return vel * fade_out(x, 10)

# ---------- the kit: three small, dry voices, and a far-off knock ----------
_nz = np.random.default_rng(99).normal(0, 1, SR)
# Each hit gets its own generator r (render.py seeds one per hit), so no two are quite alike and none disturbs another.
def soft_kick(vel, r):                               # soft and short: a thump, not a boom. Hardly varies, to keep the low end steady
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = (62 + 130 * r.uniform(0.94, 1.06) * np.exp(-t / 0.012)) * r.uniform(0.993, 1.007)      # starts high enough to be heard on small speakers, settles low
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.07 * r.uniform(0.96, 1.04)))
    return fade_out(lp(np.tanh(1.4 * vel * x) / np.tanh(1.4), 4000 * r.uniform(0.85, 1.15)), 25)
def deep_kick(vel, r):                               # round and deep: a short knock on top of a low thump
    n = int(0.42 * SR); t = np.arange(n) / SR
    f = (49 + 95 * r.uniform(0.97, 1.03) * np.exp(-t / 0.022) + 220 * np.exp(-t / 0.004)) * r.uniform(0.997, 1.003)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.10) * np.minimum(1, (0.42 - t) / 0.12)
    return vel * fade_out(lp(np.tanh(1.5 * x) / np.tanh(1.5), 3800 * r.uniform(0.9, 1.1)), 25)
def clap(vel, r):                                    # several hands, not quite together, then a short wash
    n = int(0.28 * SR); t = np.arange(n) / SR; a = int(r.integers(SR - n)); e = np.zeros(n)
    for d in (0.0, 0.010 + r.uniform(-0.0015, 0.0015), 0.021 + r.uniform(-0.002, 0.002)): e += (t >= d) * np.exp(-(t - d).clip(0) / 0.0045)
    e += 0.75 * (t >= 0.028) * np.exp(-(t - 0.028).clip(0) / 0.055)
    x = lp(hp(bp(_nz[a:a + n], 1250 * r.uniform(0.94, 1.06), 0.9), 500), 7000) * e; return vel * fade_out(fade_in(x / np.abs(x).max(), 0.3), 20)
def snare(vel, r):                                   # small and tight; soft hits are shorter and duller, like a stick barely touching
    n = int(0.16 * SR); t = np.arange(n) / SR; edge = r.uniform(-1, 1); a = int(r.integers(SR - n))      # edge: where the stick lands, from the centre (-1: more drum) outwards (1: thinner, more ring)
    f = (235 + 60 * np.exp(-t / 0.006)) * r.uniform(0.985, 1.015); ph = 2 * np.pi * np.cumsum(f) / SR
    tone = (np.sin(ph) * (1 - 0.15 * edge) + 0.18 * (1 + edge) * np.sin(1.593 * ph)) * np.exp(-t / (0.03 * r.uniform(0.88, 1.12)))
    nz = lp(hp(_nz[a:a + n], 1400), (2000 + 5500 * vel) * r.uniform(0.85, 1.15)) * np.exp(-t / ((0.016 + 0.042 * vel) * r.uniform(0.85, 1.15)))
    x = 0.55 * tone + 0.6 * nz * r.uniform(0.88, 1.12); return fade_out(fade_in(x / np.abs(x).max() * vel, 0.3), 15)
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
def crash(vel, r):                                   # a soft cymbal, washing away over two bars
    n = int(3.2 * SR); t = np.arange(n) / SR; nz = np.random.default_rng([61, int(r.integers(1000))]).normal(0, 1, n)
    x = 0.6 * hp(lp(nz, 9000), 2500) + 1.2 * np.tile(metal(SR), 4)[:n]; x = x * (0.7 * np.exp(-t / 0.75) + 0.3 * np.exp(-t / 0.08)); return vel * fade_out(fade_in(x / np.abs(x).max(), 3), 400)
def open_hat(vel, r):                                # the hiss between the beats
    n = int(0.24 * SR); t = np.arange(n) / SR; a = int(r.integers(SR - n)); c = 9000 * 2 ** r.uniform(-0.15, 0.15)
    x = lp(metal(SR)[a:a + n], c) * np.exp(-t / (0.085 * r.uniform(0.9, 1.1))); x /= np.sqrt((x ** 2).mean()); return vel * 0.12 * fade_out(fade_in(x, 1.0), 40)
def knock(vel, r, f0=70):
    n = int(0.38 * SR); t = np.arange(n) / SR; f = f0 * (1 + 0.45 * np.exp(-t / 0.03)); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.11)
    return fade_out(fade_in(x, 0.4) * vel, 20)
