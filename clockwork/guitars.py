# Electric guitars: strings, and the amplifier they go through. An amp bends everything that reaches it together, so render.py first
# mixes the bare strings of one player and only then sends them through amp().
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from .dsp import SR, bp, fade_out, hp, lp, pk
def string(p, dur, vel, r, ring=7.0, release=0.06, top=6500, pick=0.13, pickup=0.17, life=0.0, tune=None):
    """one plucked steel string as a pickup hears it. pick, pickup: where along the string they are, which removes some overtones.
    ring: seconds for a low string to fall 60 dB; the overtones go sooner, and stand a little sharp because steel is stiff.
    tune: semitones off, for strokes that must share one tuning.
    life: a string swings in two directions at once, each with its own pitch and decay, so every overtone slowly beats against itself"""
    f = 440.0 * 2 ** ((p - 69 + (r.uniform(-0.03, 0.03) if tune is None else tune)) / 12); n = int((dur + release * 4) * SR); t = np.arange(n) / SR; x = np.zeros(n)
    pick = pick * r.uniform(0.8, 1.25); bend = f * (1 + 0.0025 * vel * np.exp(-t / 0.06)); ph = 2 * np.pi * np.cumsum(bend) / SR; T = ring * (110 / f) ** 0.35
    for k in range(1, 61):
        fk = f * k * np.sqrt(1 + 6e-5 * k * k)
        if fk > top: break
        a = np.sin(np.pi * k * pick) * np.sin(np.pi * k * pickup) / k ** (1.15 - 0.35 * vel); t60 = T / (1 + (fk / 1500) ** 1.2)
        m = min(n, int(t60 * 1.1 * SR)); x[:m] += a * np.sin(ph[:m] * (fk / f) + r.uniform(-0.3, 0.3)) * np.exp(-6.908 * t[:m] / t60)
        if life: x[:m] += life * a * np.sin(ph[:m] * (fk / f) * (1 + r.uniform(0.0006, 0.0022)) + r.uniform(0, 6.28)) * np.exp(-6.908 * t[:m] / (t60 * 1.5))
    k = min(n, int(0.02 * SR)); scrape = bp(r.normal(0, 1, k) * np.exp(-np.arange(k) / SR / 0.003), 2600, 0.8); x[:k] += 0.10 * vel * scrape / (np.abs(scrape).max() + 1e-9)
    return 0.45 * vel * fade_out(x * np.minimum(1, t / 0.0012) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / release)), 8)
def oversampled(x, bend, up=8, block=1 << 17, lap=1 << 11):
    """bend(x) worked out at several times the sample rate, so the overtones it makes do not fold back as false notes. In overlapping blocks."""
    out = np.zeros(len(x)); step = block - 2 * lap; N = block
    def work(a):
        i, j = max(a, 0), min(a + block, len(x)); seg = np.zeros(N); seg[i - a:j - a] = x[i:j]
        if not seg.any(): return
        X = np.fft.rfft(seg); Y = np.zeros(up * N // 2 + 1, complex); Y[:len(X)] = X; y = bend(np.fft.irfft(Y, up * N) * up)
        y = np.fft.irfft(np.fft.rfft(y)[:N // 2 + 1], N) / up; keep = y[lap:lap + step]; b = a + lap; m = min(step, len(x) - b)
        if m > 0: out[b:b + m] = keep[:m]
    with ThreadPoolExecutor(6) as pool: list(pool.map(work, range(-lap, len(x), step)))
    return out
def grit(x, drive, tone=0.0, fuzz=False):
    """a small amp turned up (overdrive), or the same amp with a fuzz pedal in front. One stage that gives more on one side than the other,
    and some of the untouched string kept underneath, so the pick and the separate strings can still be heard"""
    g = 10 ** (np.asarray(drive) / 20); s = 2 ** tone; y = pk(hp(x, 70), 900 * s, 0.5, 4.0)
    if fuzz:          # transistors: a hard, uneven corner that flattens one side first and sputters as the note dies
        v = lambda u: np.where(u > 0, u / (1 + np.abs(u / 0.55) ** 4) ** 0.25, u / (1 + np.abs(u / 1.1) ** 4) ** 0.25) - 0.10 * np.exp(-(u / 0.12) ** 2); wet = oversampled(y * g * 1.6, v); wet = lp(hp(wet, 80), 6500); clean = 0.25
    else:             # valves: a soft bend that comes on gradually
        v = lambda u: np.where(u > 0, u / (1 + np.abs(u) ** 1.5) ** (1 / 1.5), u / (1 + np.abs(u / 1.6) ** 2.2) ** (1 / 2.2)); wet = hp(oversampled(y * g, v), 60); clean = 0.35
    y = 0.6 * wet / (0.3 * g / (1 + 0.3 * g) / 0.3) + clean * y
    y = pk(pk(pk(hp(y, 70), 120 * s, 1.0, 2.5), 450 * s, 0.8, -2.0), 2700 * s, 0.8, 4.0); return lp(lp(y, 5400 * s, 0.8), 7500)
def amp(x, drive, tone=0.0):
    """two valve stages and a cabinet with twelve-inch speakers. drive: dB into the amp (a number, or one for each sample): 0 is clean, 15 breaks up, 30 roars.
    tone: shifts the cabinet's resonances a little, so two amps are not the same amp"""
    g = 10 ** (np.asarray(drive) / 20); s = 2 ** tone
    y = pk(hp(x, 95), 800 * s, 0.6, 5.0) * g; y = lp(y, 7000)                                    # less low end into the amp keeps chords clear
    y = oversampled(y, lambda v: np.tanh(v + 0.18) - np.tanh(0.18)); y = hp(y, 60)               # lopsided, which adds the warm even overtones
    y = oversampled(pk(y, 600 * s, 0.7, 2.0) * np.minimum(g, 10) ** 0.5, np.tanh)
    y = y / (np.tanh(0.3 * g) / 0.3 * np.minimum(g, 10) ** 0.25)                                 # about as loud at any drive
    y = pk(pk(pk(hp(y, 75), 115 * s, 1.1, 3.5), 420 * s, 0.9, -4.0), 2300 * s, 1.0, 4.5)          # the cabinet: a thump, a scoop, a bite, and nothing much above 5 kHz
    return lp(lp(lp(y, 4600 * s, 0.8), 5200 * s, 0.7), 7000)
