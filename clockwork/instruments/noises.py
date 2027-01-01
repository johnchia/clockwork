# What is there without being played: air, an amp left on, a worn record.
import numpy as np
from ..dsp import SR, hp, lp, bp, pk, wander

# ---------- air: wind a long way off, rising and falling on its own ----------
def air_bed(n):
    out = np.zeros((n, 2)); shared = np.random.default_rng(67); slow = 0.6 + 0.4 * wander(shared, n, 0.09)
    for c in (0, 1):
        r = np.random.default_rng([67, c]); nz = r.normal(0, 1, n); low = hp(lp(nz, 420), 90); high = bp(nz, 1500, 0.5)
        out[:, c] = low * slow + 0.30 * high * slow ** 2 * (0.7 + 0.3 * wander(r, n, 0.25))
    return out / np.sqrt((out ** 2).mean())

def air_waves(n, spans):
    """the same wind in single waves with silence between. spans: (start, when it breaks, end) in seconds. A wave gathers slowly and then quickly; its bright part comes last and goes first, and leaves a low wash that runs out"""
    out = np.zeros((n, 2)); noise = []
    for c in (0, 1): nz = np.random.default_rng([211, c]).normal(0, 1, n); noise.append((hp(lp(nz, 420), 90), bp(nz, 1500, 0.5)))
    for i, (start, top, end) in enumerate(spans):
        r = np.random.default_rng([211, 2, i]); a = int(start * SR); z = min(n, int(end * SR)); t = a / SR + np.arange(z - a) / SR; up = ((t - start) / (top - start)).clip(0, 1); down = ((t - top) / (end - top)).clip(0, 1); size = r.uniform(0.85, 1.0); side = r.choice((-1, 1)) * r.uniform(0.1, 0.25)
        rise = np.sin(np.pi / 2 * up) ** 2; low, high = (rise ** p * np.exp(-q * down) * np.cos(np.pi / 2 * down) for p, q in ((1.0, 0.5), (2.0, 3.0)))
        for c in (0, 1): out[a:z, c] += size * (1 + (2 * c - 1) * side * (2 * (t - start) / (end - start) - 1)) * (low * noise[c][0][a:z] + 0.14 * high * noise[c][1][a:z])
    return out / np.sqrt((out ** 2).mean())

# ---------- an amp left on: its hum, and the howl when a guitar is held up to it ----------
def amp_hum(n):
    out = np.zeros((n, 2)); t = np.arange(n) / SR; hum = sum(a * np.sin(2 * np.pi * 60 * k * t + k) for k, a in ((1, 0.5), (2, 1.0), (3, 0.35), (4, 0.4), (6, 0.2), (8, 0.1)))
    for c in (0, 1): r = np.random.default_rng([101, c]); out[:, c] = 0.5 * hum + 0.8 * lp(hp(r.normal(0, 1, n), 700), 5200)
    return out / np.sqrt((out ** 2).mean())
def feedback_note(p, dur, vel, r):
    """a string kept ringing by its own amp: it swells from nothing, and the octave above slowly takes over from the note"""
    f = 440.0 * 2 ** ((p - 69) / 12); n = int((dur + 3.0) * SR); t = np.arange(n) / SR; cents = 7 * np.sin(2 * np.pi * 4.3 * t + r.uniform(0, 6.28)) * np.clip((t - 1) / 2, 0, 1) + 5 * wander(r, n, 0.8); ph = 2 * np.pi * np.cumsum(f * 2 ** (cents / 1200)) / SR
    turn = np.clip(t / (dur + 1.5), 0, 1); x = np.sin(ph) * (1 - 0.6 * turn) + 0.7 * turn * np.sin(2 * ph + 1) + 0.18 * np.sin(3 * ph); x = np.tanh(1.5 * x * (1 + 0.2 * wander(r, n, 1.5)))
    return vel * lp(x, 4200) * np.sin(np.pi / 2 * np.minimum(1, t / 1.8)) ** 2 * np.where(t < dur, 1.0, np.cos(np.pi / 2 * ((t - dur) / 3.0).clip(0, 1)) ** 2)

# ---------- a worn record ----------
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
