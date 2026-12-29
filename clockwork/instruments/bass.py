# The basses.
import numpy as np
from ..dsp import SR, fade_out, lp
from ..guitars import string

# ---------- the bass ----------
def bass_note(p, dur, vel, r):
    """a warm, round bass: a plain low tone, plus a few overtones that open and close at the start of each note, so it can be followed on small speakers"""
    f = 440.0 * 2 ** ((p - 69) / 12); n = int((dur + 0.12) * SR); t = np.arange(n) / SR; ph = 2 * np.pi * f * t; x = np.sin(ph)
    bright = 420 + 800 * vel * r.uniform(0.9, 1.1) * np.exp(-t / 0.09)
    for k in range(2, 9): x += np.sin(k * ph) / k * 0.9 / np.sqrt(1 + (f * k / bright) ** 4)
    x = np.tanh(0.9 * x) * np.minimum(1, t / 0.006) * (0.8 + 0.2 * np.exp(-t / 0.15)) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.025)); return vel * fade_out(x, 10)
def sine_bass(p, dur, vel, r):
    """almost a pure tone, with just enough second harmonic to place its pitch; it leans in and lets go gently"""
    f = 440.0 * 2 ** ((p - 69) / 12); n = int((dur + 0.30) * SR); t = np.arange(n) / SR; ph = 2 * np.pi * f * t
    x = (np.sin(ph) + 0.07 * np.sin(2 * ph)) * np.sin(np.pi / 2 * np.minimum(1, t / 0.030)) ** 2 * (0.85 + 0.15 * np.exp(-t / 0.4)) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.06)); return vel * fade_out(x, 30)
def picked_bass(p, dur, vel, r):
    """a clean electric bass: a pick, a round low end, and only the hardest notes leaning on the amp"""
    x = string(p, dur, vel, r, ring=11.0, top=3000, pick=0.16, pickup=0.24, life=0.25); x = lp(x, 1100, 0.6) + 0.25 * x; return np.tanh(0.7 * x) / 0.7
