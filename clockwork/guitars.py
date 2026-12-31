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
# ---------- acoustic guitars: strings, then a wooden box instead of an amp ----------
def nylon(p, dur, vel, r, tune=None, life=0.0, release=0.09, gentle=False):
    """a nylon string plucked with the fingertip, as the force on the bridge: an estimate, no recording was measured. The user liked it as it is.
    gentle: a slower finger, further from the bridge, which is darker and has no click"""
    f = 440.0 * 2 ** ((p - 69 + (tune or 0) * 0.7) / 12); n = int((dur + release * 4) * SR); t = np.arange(n) / SR; x = np.zeros(n); pick = (0.31 if gentle else 0.21) * r.uniform(0.85, 1.2)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.0016 * vel * np.exp(-t / 0.08))) / SR; T = 6.0 * (110 / f) ** 0.35; soft = 1100 + 1900 * vel if gentle else 1500 + 2200 * vel
    for k in range(1, 50):
        fk = f * k * np.sqrt(1 + 2.2e-5 * k * k)
        if fk > 7000: break
        a = np.sin(np.pi * k * pick) / k ** 0.9 * np.exp(-(fk / soft) ** 1.3); t60 = T / (1 + (fk / 1500) ** 1.3)
        x += a * np.sin(ph * (fk / f) + r.uniform(-0.2, 0.2)) * (0.75 * np.exp(-6.908 * t / t60) + 0.25 * np.exp(-6.908 * t / (t60 * 2.2)) * np.cos(2 * np.pi * r.uniform(0.15, 0.7) * t))
    k = int(0.03 * SR); flesh = lp(r.normal(0, 1, k), 1400) * np.exp(-np.arange(k) / SR / 0.005); x[:k] += 0.10 * vel * flesh / (np.abs(flesh).max() + 1e-9)
    return 0.45 * vel * fade_out(x * (np.sin(np.pi / 2 * np.minimum(1, t / 0.007)) ** 2 if gentle else np.minimum(1, t / 0.0025)) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / release)), 8)
def wooden(x):
    """the box: the air in it, the top, and a crowd of smaller resonances above"""
    r = np.random.default_rng(61); m = int(0.35 * SR); t = np.arange(m) / SR; h = np.zeros(m); modes = [(101, 16, 1.0), (196, 22, 1.25), (238, 24, .5), (392, 26, .8), (530, 28, .55)] + [(f * r.uniform(.96, 1.04), 30, 0.55 * (600 / f) ** 0.35) for f in np.geomspace(650, 5000, 34)]
    for f, q, g in modes: h += g * f * np.sin(2 * np.pi * f * t + (0 if f < 600 else r.uniform(0, 6.28))) * np.exp(-np.pi * f * t / q)
    h /= np.sqrt((h ** 2).sum()); n = len(x) + m; size = 1 << int(np.ceil(np.log2(n))); y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(h, size), size)[:len(x)]; return 0.55 * x + 0.45 * y
def steel(p, dur, vel, r, tune=None, life=0.0, release=0.07):
    """a steel string plucked with the fingertip. How long it rings, how it starts and its tone (STEEL) were fitted to a recording of a guitarist, by playing
    the same notes; on the half of it that was left out of the fit, the tone is within 2.4 dB. It swings in two directions, so every overtone breathes"""
    f = 440.0 * 2 ** ((p - 69 + (tune or 0)) / 12); n = int((dur + release * 4) * SR); t = np.arange(n) / SR; x = np.zeros(n); pick = 0.17 * r.uniform(0.8, 1.25)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.0012 * vel * np.exp(-t / 0.07))) / SR; soft = 2600 * (0.65 + 0.7 * vel)
    for k in range(1, 60):
        fk = f * k * np.sqrt(1 + 4e-5 * k * k); comb = np.sin(np.pi * k * pick); a = (abs(comb) + 0.12) / k ** 0.95 * np.exp(-(fk / soft) ** 1.1)
        if fk > 8000: break
        if a < 1e-4: continue
        t60 = 11 * (110 / f) ** 0.12 / (1 + (fk / 900) ** 1.05); b = r.uniform(0.15, 0.35); a *= 1 if comb >= 0 else -1
        x += a * ((1 - b) * np.sin(ph * (fk / f) + r.uniform(-0.2, 0.2)) * np.exp(-6.908 * t / t60) + b * np.sin(ph * (fk / f) * (1 + r.uniform(0.0002, 0.0009)) + r.uniform(0, 6.28)) * np.exp(-6.908 * t / (t60 * 1.6)))
    k = int(0.03 * SR); flesh = lp(r.normal(0, 1, k), 1800) * np.exp(-np.arange(k) / SR / 0.005); x[:k] += 0.05 * vel * flesh / (np.abs(flesh).max() + 1e-9)
    return 0.45 * vel * fade_out(x * np.sin(np.pi / 2 * np.minimum(1, t / 0.004)) ** 2 * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / release)), 8)
STEEL = (-8.5, -7.4, -6.7, -6.7, -4.4, -2.9, -7.2, -4.4, -1.8, -0.4, -2.8, -8.9, -8.2, -13, -20.9, -5.5, 1.8, 0.7, 2.6, -1.8, -3.9, -5.9, -11.5, -7.8, 7.1, 2.8, -0.9, 10, 5.3, -0.5, -6.3, -6.6, -0.5, -7.5, -10.8, -9.7, -7.5, -4.2, -4.9, -3.6, -3.8, -1.9, -1.6, -3.8, -4.7, -3.4, -7.3, -12.3, -4.9, -2.4, -9, -11.6, -9.5, -8.9, -5.2, -6.7, -18, -19.1, -17.4, -17.6, -19)          # dB, from 60 to 9000 Hz in equal steps of pitch
def steel_body(x):
    """the box of the nylon guitar, bent to the tone of the one in the recording"""
    size = 1 << 15; f = np.fft.rfftfreq(size, 1 / SR); c = np.fft.irfft(np.interp(np.log(f.clip(1)), np.linspace(np.log(60), np.log(9000), len(STEEL)), STEEL) * np.log(10) / 20, size)
    c[1:size // 2] *= 2; c[size // 2 + 1:] = 0; h = np.fft.irfft(np.exp(np.fft.rfft(c)), size)[:6000] * np.concatenate([np.ones(4000), np.linspace(1, 0, 2000)])          # no pre-echo: all of it comes after the note
    size = 1 << int(np.ceil(np.log2(len(x) + 6000))); return np.fft.irfft(np.fft.rfft(wooden(x), size) * np.fft.rfft(h, size), size)[:len(x)]
ACOUSTIC = {'nylon': (nylon, wooden), 'nylon-soft': (lambda *a, **k: nylon(*a, gentle=True, **k), wooden), 'steel': (steel, steel_body)}
# ---------- touch: what the fingers do that the notes don't say ----------
def fingers(line, bar):
    """how hard a guitarist plays each note of a bar, in dB: the bass and the tune stand out, what lies between is tucked under them. line: [(pitch or None, length)].
    Tried on 440 notes measured in a recording: the guesses follow the player's strengths with a correlation of 0.5; a table made by hand for that piece reached 0.6"""
    at, notes = 0, []
    for p, d in line:
        if p is not None: notes.append((at, p, d))
        at += d
    if len(notes) < 4: return {a: -2.0 if a % (bar // 2) == 0 else -3.5 for a, _, _ in notes}          # a slow line, all of it tune or bass
    low, usual, out = min(p for _, p, _ in notes), sorted(d for _, _, d in notes)[len(notes) // 2], {}
    for i, (a, p, d) in enumerate(notes):
        near = [q for _, q, _ in notes[max(0, i - 1):i + 2]]; beat = a % (bar // 2) == 0; top = p == max(near)
        if usual < bar / 8 and not beat: out[a] = -6.3 if p == min(near) else -8.2; continue          # fast picking: the high note that keeps coming back is not a tune
        out[a] = -1.5 if p == min(near) and max(near) - p >= 7 and (beat or p == low and a == 0) else -3.0 if top and (beat or d >= usual) else -5.0 if top else -7.5 if d >= usual else -8.5
    return out
def astray(steps, sixteenth):
    """how far the hands are from the beat at each sixteenth, in seconds: it wanders and comes back, about 14 ms either way, and never far enough to pass the next note.
    The recording strayed about 17 ms, as far as it could be measured. One player's two parts drift together"""
    r = np.random.default_rng(83); z, out = 0.0, np.zeros(steps); most = min(0.035, 0.3 * sixteenth)
    for i in range(steps): z = 0.74 * z + r.normal(0, 0.0095); out[i] = np.clip(z, -most, most)
    return out
