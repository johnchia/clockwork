# The instruments: each function returns the sound of one note or hit. render.py decides when they play and how loud.
import numpy as np
from .dsp import SR, env, fade_in, fade_out, hp, lp, bp, conv, a_rms
rng = np.random.default_rng(11)          # one shared stream, also used by render.py for timing and level: adding or removing a draw shifts everything after it

# ---------- glockenspiel: steel bars struck with hard mallets, in a shallow wooden case ----------
TUNING = dict(lead=+7.0, follow=-6.0, chords=-10.0)       # cents: no two sets of bars agree, and none sits on concert pitch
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

# ---------- held sounds: the organ chords and their pedal ----------
def pad_note(f, dur, fc0=1000.0):
    """two slightly detuned sawtooth-like tones through a low, fixed filter, slow in and slow out; left and right differ"""
    n = int((dur + 0.7) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2))
    e = np.minimum(1, t / 0.18) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.22)); e *= 1 + 0.06 * np.sin(2 * np.pi * 0.23 * t + f)
    for c, cents in ((0, +5.0), (1, -5.0)):
        fc = f * 2 ** (cents / 1200); x = np.zeros(n)
        for k in range(1, 13):
            if fc * k > 5000: break
            x += np.sin(2 * np.pi * fc * k * t + 0.7 * k * c) / k / np.sqrt(1 + (fc * k / fc0) ** 4)
        out[:, c] = x * e
    return out
def pedal_note(f, dur):
    """an organ pedal pipe: a stopped pipe (odd overtones) with a quieter open pipe an octave above it; it speaks slowly"""
    n = int((dur + 0.5) * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.22 * np.sin(2 * np.pi * 3 * f * t) + 0.07 * np.sin(2 * np.pi * 5 * f * t) + 0.32 * (np.sin(2 * np.pi * 2 * f * t + 0.5) + 0.3 * np.sin(2 * np.pi * 4 * f * t))
    e = np.minimum(1, t / 0.10) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.09)); return x * e

# ---------- the kit: three small, dry voices, and a far-off knock ----------
_nz = np.random.default_rng(99).normal(0, 1, SR)
def kick(vel=1.0):                                   # soft and short: a thump, not a boom
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 62 + 130 * np.exp(-t / 0.012)                # starts high enough to be heard on small speakers, settles low
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.07)
    return fade_out(lp(np.tanh(1.4 * vel * x) / np.tanh(1.4), 4000), 25)
def snare(vel=1.0):                                  # small and tight; soft hits are shorter and duller, like a stick barely touching
    n = int(0.16 * SR); t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * np.cumsum(235 + 60 * np.exp(-t / 0.006)) / SR) * np.exp(-t / 0.03)
    nz = lp(hp(_nz[1000:1000 + n], 1400), 3500 + 4000 * vel) * np.exp(-t / (0.018 + 0.04 * vel))
    x = 0.55 * tone + 0.6 * nz; return fade_out(fade_in(x / np.abs(x).max() * vel, 0.3), 15)
_METAL = None
def metal(n):
    """six square waves at the classic unrelated frequencies: the hiss of an analogue hi-hat"""
    global _METAL
    if _METAL is None or len(_METAL) < n:
        t = np.arange(max(n, SR)) / SR; x = sum(np.sign(np.sin(2 * np.pi * f * 1.9 * t + i)) for i, f in enumerate((205.3, 304.4, 369.6, 522.7, 540.0, 800.0)))
        x = lp(hp(bp(x, 8200, 0.9), 6000), 11000); _METAL = x / np.abs(x).max()
    return _METAL[:n].copy()
def hat(vel=1.0):                       # a tick
    n = int(0.07 * SR); t = np.arange(n) / SR
    x = lp(lp(metal(n), 9500), 9500) * np.exp(-t / (0.006 + 0.014 * vel)); return fade_out(fade_in(x, 0.3) * vel, 10)
def knock(vel=1.0, f0=70):
    n = int(0.38 * SR); t = np.arange(n) / SR; f = f0 * (1 + 0.45 * np.exp(-t / 0.03)); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.11)
    return fade_out(fade_in(x, 0.4) * vel, 20)
