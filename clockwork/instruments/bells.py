# Struck and plucked metal: the glockenspiel, and the kalimba.
import numpy as np
from ..song import SONG
from ..dsp import SR, env, fade_in, fade_out, lp, bp, conv, a_rms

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
