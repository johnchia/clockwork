# The instruments: each function returns the sound of one note or hit. render.py decides when they play and how loud.
import numpy as np
from .song import SONG
from .dsp import SR, env, fade_in, fade_out, hp, lp, bp, pk, conv, a_rms
from .guitars import string
rng = np.random.default_rng(11)          # one shared stream, also used by render.py for timing and level: adding or removing a draw shifts everything after it

# ---------- glockenspiel: steel bars struck with hard mallets, in a shallow wooden case ----------
TUNING = dict(lead=SONG.tuning.get('glock1', 3.0), follow=SONG.tuning.get('glock2', -3.0), chords=SONG.tuning.get('organ', 0.0))      # cents; 'chords' is the organ and the bells struck with it
RING = dict(lead=2.4, follow=2.6, chords=2.0)             # seconds to -60 dB at C6
SOUNDS_UP = 12                                            # semitones above the written note: like the real instrument, it sounds higher than it is written
WOBBLE = {(l, p): rng.normal(0, 2.0) for l in TUNING for p in range(30, 100)}       # cents, fixed per bar
WOBBLE.update({(l, p): np.random.default_rng([12, i, p]).normal(0, 2.0) for i, l in enumerate(TUNING) for p in range(100, 109)})      # the top bars, added later: their own generator, so nothing above shifts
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
def round_kick(vel, r):                              # a soft, low thump with some body but no click
    n = int(0.40 * SR); t = np.arange(n) / SR; f = (52 + 110 * np.exp(-t / 0.022)) * r.uniform(0.997, 1.003)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.11) * np.sin(np.pi / 2 * np.minimum(1, t / 0.005)) ** 2
    return vel * fade_out(lp(np.tanh(1.3 * x) / np.tanh(1.3), 1200), 60)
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

def sine_bass(p, dur, vel, r):
    """almost a pure tone, with just enough second harmonic to place its pitch; it leans in and lets go gently"""
    f = 440.0 * 2 ** ((p - 69) / 12); n = int((dur + 0.30) * SR); t = np.arange(n) / SR; ph = 2 * np.pi * f * t
    x = (np.sin(ph) + 0.07 * np.sin(2 * ph)) * np.sin(np.pi / 2 * np.minimum(1, t / 0.030)) ** 2 * (0.85 + 0.15 * np.exp(-t / 0.4)) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.06)); return vel * fade_out(x, 30)

# ---------- kalimba: a steel tongue clamped at one end, plucked by a thumb, on a hollow wooden box ----------
def kalimba_note(p, vel, r):
    f = 440.0 * 2 ** ((p - 69 + r.uniform(-0.03, 0.03)) / 12); ring = float(np.clip(2.6 * (440 / f) ** 0.6, 0.9, 4.0)); n = int(ring * 1.05 * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t * (1 + 0.0012 * vel * np.exp(-t / 0.05))) * env(n, ring)
    x += 0.14 * np.sin(2 * np.pi * 2 * f * t + 0.6) * env(n, ring * 0.45)                                        # the box answers an octave up
    for ratio, a, d in ((5.42, 0.16, 0.22), (6.27, 0.07, 0.16), (14.6, 0.02, 0.06)):                              # the tongue's own, unrelated high modes: the pluck
        if f * ratio < 0.4 * SR: x += a * (0.4 + 0.9 * vel) * np.sin(2 * np.pi * f * ratio * t) * env(n, d)
    k = int(0.05 * SR); thumb = lp(r.normal(0, 1, k), 1400) * np.exp(-np.arange(k) / SR / 0.007); x[:k] += 0.10 * thumb / np.abs(thumb).max()
    x[:k] += 0.12 * np.sin(2 * np.pi * 185 * t[:k]) * np.exp(-t[:k] / 0.012)                                      # the knock of the box
    return vel * fade_out(fade_in(x, 0.8), 60)

# ---------- pad: slow, warm strings of no particular kind ----------
def pad_note(p, dur, bright, seed):
    """three slightly mistuned voices, left, middle and right, that take a second and a half to arrive. bright: (start, end) in Hz"""
    r = np.random.default_rng([59, p, seed]); rel = 2.2; n = int((dur + rel) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2)); cut = np.interp(t, (0, dur), bright)
    e = np.sin(np.pi / 2 * np.minimum(1, t / min(1.5, dur / 2))) ** 2 * np.where(t < dur, 1.0, np.cos(np.pi / 2 * ((t - dur) / rel).clip(0, 1)) ** 2)
    for pan, cents in ((-0.8, -7.0), (0.0, 0.5), (0.8, 6.5)):
        f = 440.0 * 2 ** ((p - 69 + cents / 100) / 12); ph = 2 * np.pi * np.cumsum(f * 2 ** (3 * wander(r, n, 0.4) / 1200)) / SR + r.uniform(0, 6.28); z = np.exp(1j * ph); h = np.ones(n, complex); x = np.zeros(n)
        for k in range(1, 25):
            h *= z
            if f * k > 5000: break
            x += h.imag / k / (1 + (f * k / cut) ** 4)
        x *= e * (1 + 0.12 * wander(r, n, 0.3)); out[:, 0] += np.cos((pan + 1) * np.pi / 4) * x; out[:, 1] += np.sin((pan + 1) * np.pi / 4) * x
    return out

# ---------- a wooden flute ----------
def flute_note(p, dur, vel, r):
    """mostly breath turned into a near-pure tone. The note is approached from just below, and the vibrato only starts once it has settled."""
    f = 440.0 * 2 ** ((p - 69) / 12); n = int((dur + 0.18) * SR); t = np.arange(n) / SR
    vib = np.clip((t - 0.35) / 0.6, 0, 1) * np.sin(2 * np.pi * np.cumsum(4.6 + 0.5 * wander(r, n, 1.0)) / SR + r.uniform(0, 6.28))
    cents = -28 * np.exp(-t / 0.045) + 9 * vib + 5 * wander(r, n, 1.3); ph = 2 * np.pi * np.cumsum(f * 2 ** (cents / 1200)) / SR
    push = np.minimum(1, t / 0.07) ** 0.8 * (0.86 + 0.14 * np.sin(np.pi * (t / dur).clip(0, 1))) * (1 + 0.10 * vib + 0.06 * wander(r, n, 2.0)); x = np.zeros(n)
    for k, a in ((1, 1.0), (2, 0.16 + 0.12 * vel), (3, 0.10 * vel + 0.03), (4, 0.025), (5, 0.012)):
        if f * k < 9000: x += a * np.sin(k * ph + 0.4 * k) * push ** (0.6 + 0.6 * k)                               # blown harder, the overtones grow faster than the note
    nz = r.normal(0, 1, n); breath = bp(nz, min(2.0 * f, 5000), 1.2) + 0.35 * bp(nz, 3800, 0.7); breath /= np.sqrt((breath ** 2).mean())
    x += breath * (0.030 * push + 0.09 * np.minimum(1, t / 0.008) * np.exp(-t / 0.045))
    return vel * fade_out(x * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.05)), 20)

# ---------- air: wind a long way off, rising and falling on its own ----------
def air_bed(n):
    out = np.zeros((n, 2)); shared = np.random.default_rng(67); slow = 0.6 + 0.4 * wander(shared, n, 0.09)
    for c in (0, 1):
        r = np.random.default_rng([67, c]); nz = r.normal(0, 1, n); low = hp(lp(nz, 420), 90); high = bp(nz, 1500, 0.5)
        out[:, c] = low * slow + 0.30 * high * slow ** 2 * (0.7 + 0.3 * wander(r, n, 0.25))
    return out / np.sqrt((out ** 2).mean())

# ---------- hand drums and shaker ----------
def _hand(vel, r, f, decay, slap):
    """a skin struck by a hand: it starts a little sharp, and only the edge of the skin gives the other modes"""
    n = int(0.55 * SR); t = np.arange(n) / SR; f = f * r.uniform(0.99, 1.01); ph = 2 * np.pi * np.cumsum(f * (1 + 0.10 * vel * np.exp(-t / 0.018))) / SR
    x = np.sin(ph) * np.exp(-t / decay) + 0.30 * np.sin(1.59 * ph) * np.exp(-t / (decay * 0.45)) + 0.14 * np.sin(2.3 * ph) * np.exp(-t / (decay * 0.3))
    k = bp(r.normal(0, 1, n), 1900 if slap else 900, 0.7) * np.exp(-t / (0.018 if slap else 0.006)); x += (0.9 if slap else 0.22) * k / np.abs(k).max()
    return vel * fade_out(fade_in(lp(x, 2500 + 4000 * vel), 0.8), 40)
def drum_low(vel, r): return _hand(vel, r, 147.0, 0.13, False)
def drum_high(vel, r): return _hand(vel, r, 220.0, 0.09, False)
def drum_slap(vel, r): return 0.8 * _hand(vel, r, 262.0, 0.03, True)
def shaker(vel, r):
    """seeds sliding across the shell, then landing"""
    n = int(0.12 * SR); t = np.arange(n) / SR; e = 0.5 * np.exp(-((t - 0.018) / 0.012) ** 2) + (t >= 0.03) * np.exp(-(t - 0.03).clip(0) / (0.012 + 0.014 * vel))
    x = lp(hp(r.normal(0, 1, n), 4200), 10500) * e; return vel * 0.5 * fade_out(x / np.abs(x).max(), 10)

# ---------- a band's rhythm section: picked bass, and a big kit in a room ----------
def picked_bass(p, dur, vel, r):
    """a clean electric bass: a pick, a round low end, and only the hardest notes leaning on the amp"""
    x = string(p, dur, vel, r, ring=11.0, top=3000, pick=0.16, pickup=0.24, life=0.25); x = lp(x, 1100, 0.6) + 0.25 * x; return np.tanh(0.7 * x) / 0.7
def live_kick(vel, r):
    n = int(0.6 * SR); t = np.arange(n) / SR; f = (54 + 70 * np.exp(-t / 0.016)) * r.uniform(0.99, 1.01); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.13) + 0.25 * np.sin(2 * np.pi * 96 * t) * np.exp(-t / 0.07)
    k = bp(r.normal(0, 1, n) * np.exp(-t / 0.004), 2800, 0.7); x = np.tanh(1.6 * x) / np.tanh(1.6) + (0.15 + 0.25 * vel) * k / np.abs(k).max(); return vel * fade_out(lp(x, 3000 + 3000 * vel), 60)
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
def live_snare(vel, r):
    """a deep wooden snare: the skin's modes, then the wires, which rattle longer the harder it is hit"""
    n = int(0.6 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for f, a, d in ((182, 1.0, 0.075), (290, 0.6, 0.05), (388, 0.35, 0.035), (522, 0.2, 0.025)): x += a * np.sin(2 * np.pi * f * r.uniform(0.99, 1.01) * t * (1 + 0.04 * np.exp(-t / 0.01))) * np.exp(-t / d)
    w = lp(hp(r.normal(0, 1, n), 900), 5000 + 4500 * vel) * (np.exp(-t / (0.05 + 0.06 * vel)) + 0.25 * np.exp(-t / 0.18)); c = bp(r.normal(0, 1, n), 2200, 0.6) * np.exp(-t / 0.005)
    x = 0.55 * x + (0.35 + 0.4 * vel) * w / np.abs(w).max() + 0.5 * vel * c / np.abs(c).max(); return vel * fade_out(np.tanh(1.3 * x) / np.tanh(1.3), 60)
def _tom(vel, r, f):
    n = int(1.1 * SR); t = np.arange(n) / SR; f *= r.uniform(0.993, 1.007); ph = 2 * np.pi * np.cumsum(f * (1 + 0.22 * vel * np.exp(-t / 0.035))) / SR; d = 0.20 * (110 / f) ** 0.5
    x = np.sin(ph) * np.exp(-t / d) + 0.35 * np.sin(1.59 * ph) * np.exp(-t / (0.4 * d)) + 0.15 * np.sin(2.14 * ph) * np.exp(-t / (0.3 * d)); k = bp(r.normal(0, 1, n), 1500, 0.6) * np.exp(-t / 0.007)
    return vel * fade_out(np.tanh(1.3 * (x + 0.3 * k / np.abs(k).max())) / np.tanh(1.3), 80)
def tom_high(vel, r): return _tom(vel, r, 158.0)
def tom_mid(vel, r): return _tom(vel, r, 116.0)
def tom_low(vel, r): return _tom(vel, r, 80.0)
_RIDE = np.random.default_rng(71); _RIDE = [(f, _RIDE.uniform(0.3, 1.0), _RIDE.uniform(0, 6.28)) for f in np.geomspace(420, 10500, 70) * _RIDE.uniform(0.96, 1.04, 70)]
def ride(vel, r):
    """a thick cymbal: dozens of unrelated tones, a clear ping from the stick, and a wash that builds when it is hit hard"""
    n = int(2.4 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for f, a, ph in _RIDE: x += a * r.uniform(0.7, 1.3) * np.sin(2 * np.pi * f * t + ph) * np.exp(-t / (0.9 / (1 + f / 4000))) * (1.0 if f > 2500 else 0.45)
    x /= np.abs(x).max(); k = bp(r.normal(0, 1, n), 5200, 0.8) * np.exp(-t / 0.004); return vel * fade_out(0.75 * x * (0.35 + 0.65 * np.exp(-t / 0.12)) + 0.5 * k / np.abs(k).max(), 100)

# ---------- bowed strings: four players to a note ----------
def strings_note(p, dur, bright, seed):
    """each player is a few cents off, with a vibrato of their own that comes in late, and bow noise. bright: (start, end) in Hz"""
    r = np.random.default_rng([73, p, seed]); rel = 0.9; n = int((dur + rel) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2)); cut = np.interp(t, (0, dur), bright)
    for i, pan in enumerate((-0.8, -0.3, 0.3, 0.8)):
        f = 440.0 * 2 ** ((p - 69 + r.normal(0, 5) / 100) / 12); late = r.uniform(0, 0.09); e = np.sin(np.pi / 2 * ((t - late) / min(0.8, dur / 3)).clip(0, 1)) ** 2 * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.22))
        cents = 11 * np.clip((t - 0.5) / 0.8, 0, 1) * np.sin(2 * np.pi * r.uniform(4.9, 5.9) * t + r.uniform(0, 6.28)) + 4 * wander(r, n, 1.5); z = np.exp(2j * np.pi * np.cumsum(f * 2 ** (cents / 1200)) / SR + 1j * r.uniform(0, 6.28)); h = np.ones(n, complex); x = np.zeros(n)
        for k in range(1, 31):
            h *= z
            if f * k > 7000: break
            x += h.imag / k / np.sqrt(1 + (f * k / cut) ** 4)
        x = x * (1 + 0.15 * wander(r, n, 1.2)) + 0.05 * bp(r.normal(0, 1, n), 2600, 0.5); x = pk(pk(x, 290, 1.5, 3), 1100, 1.2, 2.5) * e
        out[:, 0] += np.cos((pan + 1) * np.pi / 4) * x; out[:, 1] += np.sin((pan + 1) * np.pi / 4) * x
    return fade_both(out, 40)
def fade_both(x, ms): k = int(ms * SR / 1000); x[-k:] *= np.linspace(1, 0, k)[:, None]; return x

# ---------- an amp left on: its hum, and the howl when a guitar is held up to it ----------
def crackle(n):
    """a worn record: many faint ticks, some clear pops, and a little surface noise under them"""
    out = np.zeros((n, 2)); r = np.random.default_rng(107); t = np.arange(int(0.004 * SR)) / SR
    for rate, low, high, pan in ((22, 0.02, 0.12, 0.7), (1.6, 0.12, 0.4, 0.35)):
        for a in r.integers(0, max(1, n - len(t)), int(rate * n / SR)):
            tick = r.uniform(low, high) * r.choice((-1, 1)) * np.exp(-t / r.uniform(0.00008, 0.0006)) * np.cos(2 * np.pi * r.uniform(900, 5000) * t); p = r.uniform(-pan, pan); out[a:a + len(t)] += tick[:, None] * (np.sqrt((1 - p) / 2), np.sqrt((1 + p) / 2))
    for c in (0, 1): out[:, c] = lp(hp(out[:, c] + 0.0025 * lp(r.normal(0, 1, n), 5000), 250), 9000)
    return out
def hiss(n):
    out = np.stack([pk(lp(hp(np.random.default_rng([109, c]).normal(0, 1, n), 900), 9500), 5000, 0.7, 4.0) for c in (0, 1)], 1); return out / np.sqrt((out ** 2).mean())
def amp_hum(n):
    out = np.zeros((n, 2)); t = np.arange(n) / SR; hum = sum(a * np.sin(2 * np.pi * 60 * k * t + k) for k, a in ((1, 0.5), (2, 1.0), (3, 0.35), (4, 0.4), (6, 0.2), (8, 0.1)))
    for c in (0, 1): r = np.random.default_rng([101, c]); out[:, c] = 0.5 * hum + 0.8 * lp(hp(r.normal(0, 1, n), 700), 5200)
    return out / np.sqrt((out ** 2).mean())
def feedback_note(p, dur, vel, r):
    """a string kept ringing by its own amp: it swells from nothing, and the octave above slowly takes over from the note"""
    f = 440.0 * 2 ** ((p - 69) / 12); n = int((dur + 3.0) * SR); t = np.arange(n) / SR; cents = 7 * np.sin(2 * np.pi * 4.3 * t + r.uniform(0, 6.28)) * np.clip((t - 1) / 2, 0, 1) + 5 * wander(r, n, 0.8); ph = 2 * np.pi * np.cumsum(f * 2 ** (cents / 1200)) / SR
    turn = np.clip(t / (dur + 1.5), 0, 1); x = np.sin(ph) * (1 - 0.6 * turn) + 0.7 * turn * np.sin(2 * ph + 1) + 0.18 * np.sin(3 * ph); x = np.tanh(1.5 * x * (1 + 0.2 * wander(r, n, 1.5)))
    return vel * lp(x, 4200) * np.sin(np.pi / 2 * np.minimum(1, t / 1.8)) ** 2 * np.where(t < dur, 1.0, np.cos(np.pi / 2 * ((t - dur) / 3.0).clip(0, 1)) ** 2)
