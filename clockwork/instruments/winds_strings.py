# Sounds that are held: the pad and the bowed strings.
import numpy as np
from ..dsp import SR, fade_both, bp, pk, wander

# ---------- pad: slow, warm strings of no particular kind ----------
GLINT = 0.11          # how strong the shimmer of `sound glow` is, against the note itself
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

def glow_note(p, dur, bright, seed, at):
    """the pad with `sound glow`. Warmth: a fourth voice in the middle with only the two lowest overtones. Movement: the filter opens and closes every ten seconds, and more slowly the brightness leans from one side to the other.
    Shimmer: high overtones, each on one side, that come and go by themselves. at: when the note starts, so that the wave runs on from chord to chord and is the same for all its notes"""
    r = np.random.default_rng([60, p, seed]); rel = 2.2; n = int((dur + rel) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2)); now = t + at
    e = np.sin(np.pi / 2 * np.minimum(1, t / min(1.5, dur / 2))) ** 2 * np.where(t < dur, 1.0, np.cos(np.pi / 2 * ((t - dur) / rel).clip(0, 1)) ** 2); base = np.interp(t, (0, dur), bright)
    wave = 0.55 * np.sin(2 * np.pi * now / 10.0); lean = 0.3 * np.sin(2 * np.pi * now / 20.7); sides = (2 ** (wave + lean), 2 ** (wave - lean)); f0 = 440.0 * 2 ** ((p - 69) / 12)
    for pan, cents in ((-0.8, -7.0), (0.0, 0.5), (0.8, 6.5)):
        f = f0 * 2 ** (cents / 1200); z = np.exp(1j * (2 * np.pi * np.cumsum(f * 2 ** (3 * wander(r, n, 0.4) / 1200)) / SR + r.uniform(0, 6.28))); h = np.ones(n, complex); x = np.zeros(n); cut = base * (sides[0] * (1 - pan) + sides[1] * (1 + pan)) / 2
        for k in range(1, 25):
            h *= z
            if f * k > 5000: break
            x += h.imag / k / (1 + (f * k / cut) ** 4)
        x *= e * (1 + 0.12 * wander(r, n, 0.3)); out[:, 0] += np.cos((pan + 1) * np.pi / 4) * x; out[:, 1] += np.sin((pan + 1) * np.pi / 4) * x
    ph = 2 * np.pi * np.cumsum(f0 * 2 ** (4 * wander(r, n, 0.3) / 1200)) / SR + r.uniform(0, 6.28); out += ((0.4 * np.sin(ph) + 0.2 * np.sin(2 * ph)) * e)[:, None] * 0.707
    late = np.sin(np.pi / 2 * ((t - 0.8) / 2.5).clip(0, 1)) ** 2 * e * np.sqrt(base / 1600)          # it comes after the chord, and there is less of it while the pad is dark
    for i, k in enumerate((4, 5, 6, 8, 10, 12)):
        f = f0 * k * 2 ** (r.uniform(-5, 5) / 1200)
        if f < 5500: x = np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * (0.5 + 0.5 * np.sin(2 * np.pi * t / r.uniform(2.6, 5.2) + r.uniform(0, 6.28))) ** 2 * late * GLINT * (4 / k) ** 0.5; s = 0.9 if i % 2 else -0.9; out[:, 0] += np.cos((s + 1) * np.pi / 4) * x; out[:, 1] += np.sin((s + 1) * np.pi / 4) * x
    return out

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
