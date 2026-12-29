# Sounds that are held: the pad, the flute and the bowed strings.
import numpy as np
from ..dsp import SR, fade_out, fade_both, bp, pk, wander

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
