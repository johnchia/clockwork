# Drums with a skin, and what is played with them: clap, rim click and shaker. The cymbals and hi-hats are in cymbals.py.
import numpy as np
from ..dsp import SR, fade_in, fade_out, hp, lp, bp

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
def knock(vel, r, f0=70):
    n = int(0.38 * SR); t = np.arange(n) / SR; f = f0 * (1 + 0.45 * np.exp(-t / 0.03)); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.11)
    return fade_out(fade_in(x, 0.4) * vel, 20)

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
def live_kick(vel, r):
    n = int(0.6 * SR); t = np.arange(n) / SR; f = (54 + 70 * np.exp(-t / 0.016)) * r.uniform(0.99, 1.01); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.13) + 0.25 * np.sin(2 * np.pi * 96 * t) * np.exp(-t / 0.07)
    k = bp(r.normal(0, 1, n) * np.exp(-t / 0.004), 2800, 0.7); x = np.tanh(1.6 * x) / np.tanh(1.6) + (0.15 + 0.25 * vel) * k / np.abs(k).max(); return vel * fade_out(lp(x, 3000 + 3000 * vel), 60)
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

# ---------- a small jazz kit: open and tuned high, and quiet when it is played quietly ----------
def jazz_kick(vel, r):
    """a small bass drum with nothing in it: it has a note, and rings"""
    n = int(0.9 * SR); t = np.arange(n) / SR; f = (66 + 26 * vel * np.exp(-t / 0.02)) * r.uniform(0.99, 1.01); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.17) + 0.4 * np.sin(2 * np.pi * 107 * t) * np.exp(-t / 0.11) + 0.2 * np.sin(2 * np.pi * 163 * t) * np.exp(-t / 0.06)
    k = bp(r.normal(0, 1, n), 1100, 0.7) * np.exp(-t / 0.006); return vel ** 1.3 * fade_out(fade_in(x / 1.3 + (0.05 + 0.2 * vel) * k / np.abs(k).max(), 1.0), 80)
def jazz_snare(vel, r):
    """thin and tuned high. A ghost note is mostly wires; a real stroke brings in the skin, and a hard one the rim"""
    n = int(0.5 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for f, a, d in ((224, 1.0, 0.06), (357, 0.7, 0.045), (478, 0.4, 0.03), (640, 0.3 * vel, 0.03), (915, 0.35 * vel ** 2, 0.05)): x += a * np.sin(2 * np.pi * f * r.uniform(0.99, 1.01) * t * (1 + 0.03 * np.exp(-t / 0.008))) * np.exp(-t / d)
    w = lp(hp(r.normal(0, 1, n), 1500), 6000 + 5000 * vel) * (np.exp(-t / (0.028 + 0.05 * vel)) + 0.12 * np.exp(-t / 0.14)); c = bp(r.normal(0, 1, n), 3000, 0.6) * np.exp(-t / 0.003)
    y = (0.25 + 0.45 * vel) * x / 1.5 + 0.6 * w / np.abs(w).max() + 0.4 * vel * c / np.abs(c).max(); return vel ** 1.3 * fade_out(np.tanh(1.2 * y) / np.tanh(1.2), 60)
def rim(vel, r):
    """the stick laid across the drum and knocked on its hoop: a dry wooden click"""
    n = int(0.2 * SR); t = np.arange(n) / SR; x = sum(a * np.sin(2 * np.pi * f * r.uniform(0.985, 1.015) * t + 0.6) * np.exp(-t / d) for f, a, d in ((415, 0.5, 0.022), (1090, 1.0, 0.018), (1730, 0.8, 0.012), (2620, 0.5, 0.008), (4100, 0.25, 0.004)))
    c = bp(r.normal(0, 1, n), 2500, 0.6) * np.exp(-t / 0.0015); return vel ** 1.2 * fade_out(x / 1.8 + 0.4 * c / np.abs(c).max(), 20)
def _jazz_tom(vel, r, f):
    n = int(1.3 * SR); t = np.arange(n) / SR; f *= r.uniform(0.995, 1.005); ph = 2 * np.pi * np.cumsum(f * (1 + 0.09 * vel * np.exp(-t / 0.03))) / SR; d = 0.24 * (130 / f) ** 0.5
    x = np.sin(ph) * np.exp(-t / d) + 0.4 * np.sin(1.593 * ph) * np.exp(-t / (0.5 * d)) + 0.22 * np.sin(2.136 * ph) * np.exp(-t / (0.35 * d)) + 0.12 * np.sin(2.65 * ph) * np.exp(-t / (0.25 * d)); k = bp(r.normal(0, 1, n), 2000, 0.6) * np.exp(-t / 0.004)
    return vel ** 1.3 * fade_out(x / 1.5 + 0.2 * vel * k / np.abs(k).max(), 80)
JAZZ_TOMS = {'tom-high': lambda vel, r: _jazz_tom(vel, r, 208.0), 'tom-mid': lambda vel, r: _jazz_tom(vel, r, 152.0), 'tom-low': lambda vel, r: _jazz_tom(vel, r, 104.0)}
