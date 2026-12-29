# The pipe organ.
import numpy as np
from ..dsp import SR, fade_out, bp, wander

# ---------- the organ: chords on two ranks of soft pipes, and a pedal ----------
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
