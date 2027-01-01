# The flute: one player who carries the air through a whole phrase. How strong the overtones and the breath are comes from tables measured on real flutes
# (the University of Iowa samples and TinySOL for single notes, and live recordings for gentle playing), by pitch and by how hard the flute is blown.
import numpy as np
from ..dsp import SR

PITCHES = np.array([62.0, 70.0, 77.0, 84.0]); BLOWN = np.array([0.0, 0.45, 0.8, 1.15])          # where the tables were measured: rows by pitch, and in each row from gentle to loud
# dB of overtones 2 to 10 against the note itself. Low notes blown hard are nearly all overtones, high ones nearly none
TONE = np.array([
    [[-13, -15, -22, -26, -36, -42, -47, -52, -56], [-18, -17, -26, -26, -32, -35, -41, -45, -49], [0, -11, -8, -7, -17, -18, -21, -26, -33], [6, 2, -4, -1, -4, -12, -13, -19, -22]],
    [[-25, -21, -40, -41, -60, -60, -64, -67, -70], [-17, -13, -24, -29, -41, -46, -51, -54, -56], [-11, -9, -14, -20, -32, -35, -38, -46, -48], [2, -4, -10, -14, -22, -26, -32, -36, -37]],
    [[-23, -28, -47, -53, -61, -65, -68, -71, -74], [-17, -16, -35, -42, -48, -52, -53, -56, -56], [-13, -9, -25, -29, -41, -41, -46, -50, -51], [-9, -10, -24, -26, -36, -39, -41, -42, -47]],
    [[-21, -35, -53, -57, -63, -67, -70, -73, -76], [-19, -28, -42, -47, -51, -54, -53, -54, -56], [-20, -23, -36, -37, -45, -46, -50, -49, -48], [-19, -24, -37, -37, -43, -43, -48, -46, -49]]], float)
# dB of the breath against the note, in five bands
AIR = np.array([
    [[-47, -42, -38, -47, -49], [-45, -40, -36, -45, -47], [-43, -35, -31, -36, -39], [-36, -29, -26, -32, -30]],
    [[-51, -47, -43, -48, -51], [-49, -45, -41, -46, -49], [-51, -40, -38, -44, -44], [-47, -35, -33, -37, -34]],
    [[-48, -41, -44, -47, -46], [-46, -39, -42, -45, -44], [-43, -34, -37, -40, -39], [-42, -31, -34, -40, -37]],
    [[-48, -44, -48, -49, -47], [-46, -42, -46, -47, -45], [-43, -35, -39, -45, -42], [-44, -35, -40, -45, -42]]], float)
BANDS = ((200, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 14000))
FINGERS = np.random.default_rng(77).normal(0, 1, (128, 11)) * np.r_[0, 0, 4.0, 3.5, [3.0] * 7]          # dB: every fingering has a colour of its own, always the same
STEP = 32          # samples between two looks at the tables

def soft(x, width):
    """x smoothed by a bell curve of this width in samples"""
    k = int(4 * width + 0.5)
    if k < 1: return x
    w = np.exp(-0.5 * (np.arange(-k, k + 1) / width) ** 2); y = np.pad(x, k, 'symmetric'); N = 1 << int(np.ceil(np.log2(len(y) + 2 * k)))
    return np.convolve(y, w / w.sum(), 'valid') if k < 64 else np.fft.irfft(np.fft.rfft(y, N) * np.fft.rfft(w / w.sum(), N), N)[2 * k:2 * k + len(x)]
def slow(r, n, hz):
    """a line that wanders about as fast as this, about 1 high"""
    c = 64; m = n // c + 8; w = SR / c / hz / 4; x = soft(r.normal(0, 1, m + 200), w)[100:100 + m]; return np.interp(np.arange(n) / c, np.arange(m), x / (x.std() if m > 12 * w else 0.9 / np.sqrt(2 * np.sqrt(np.pi) * w)))
def look(table, p, s):
    """the table at pitch p and strength s, both lines over time"""
    a = np.interp(p, PITCHES, range(4)); b = np.interp(s, BLOWN, range(4)); i = np.minimum(a.astype(int), 2); j = np.minimum(b.astype(int), 2); u = (a - i)[:, None]; v = (b - j)[:, None]
    return (1 - u) * ((1 - v) * table[i, j] + v * table[i, j + 1]) + u * ((1 - v) * table[i + 1, j] + v * table[i + 1, j + 1])
def breath(r, n, levels):
    """noise in the five bands, each with its own line of levels (a function of the band)"""
    N = 1 << int(np.ceil(np.log2(n + 2000))); X = np.fft.rfft(r.normal(0, 1, N)); f = np.maximum(np.fft.rfftfreq(N, 1 / SR), 1e-3); out = np.zeros(n)
    for q, (lo, hi) in enumerate(BANDS): y = np.fft.irfft(X / np.sqrt(1 + ((f * f - lo * hi) / (f * (hi - lo))) ** 4), N)[:n]; out += y / y.std() * levels(q)
    return out

def flute_phrase(notes, colour, seed, shaking=None):
    """notes: [(start, end, pitch, strength)] in seconds, played in one breath. colour(seconds): how much harder than that it is blown, for the tone only; shaking(seconds): how much vibrato, 1 is the usual -> (when it starts, the sound)"""
    r = np.random.default_rng([61, seed]); first, last = notes[0][0], notes[-1][1]; t0 = max(0, first - 0.06); m = int((last + 0.4 - t0) * SR); t = np.arange(m) / SR + t0
    pitch, push, dip, cents, shake, puff, click = (np.zeros(m) for _ in range(7)); edges = [0] + [int((q[0] - t0) * SR) for q in notes[1:]] + [m]
    for i, (a, b, p, v) in enumerate(notes):
        e = notes[i + 1][0] if i + 1 < len(notes) else b; s = slice(edges[i], edges[i + 1]); pitch[s] = p; L = e - a; u = ((t[s] - a) / max(L, 0.05)).clip(0, 1)
        push[s] = v * (1 + (r.uniform(-0.10, 0.12) * (2 * u - 1) + r.uniform(0.02, 0.16) * np.sin(np.pi * u ** r.uniform(0.7, 1.3)) if L > 0.3 else r.uniform(-0.06, 0.06)))
        if L > 0.28: shake[s] = np.clip((t[s] - a - r.uniform(0.02, 0.2)) / r.uniform(0.12, 0.4), 0, 1) * r.uniform(0.6, 1.25) * min(1, L / 0.5) * np.clip((e - t[s]) / 0.12, 0, 1)
        leap = abs(p - notes[i - 1][2]); tongued = i == 0 or leap == 0 or r.random() < np.interp(leap, (4, 9), (0.52, 0.2)); near = slice(max(0, edges[i] - int(0.2 * SR)), edges[i] + int(0.3 * SR)); x = t[near]          # the tongue stops the air; a slur only disturbs it
        if i: deep, w = (r.uniform(20, 60), r.uniform(0.014, 0.032)) if tongued else (r.uniform(0.5, 6), r.uniform(0.005, 0.012)); w *= min(1, L / 0.12 + 0.3); dip[near] -= deep * np.exp(-0.5 * ((x - a + 0.6 * w) / w) ** 2)
        off, fade, ahead = (r.normal(-9, 8), r.uniform(0.012, 0.035), 0.03) if tongued else (r.normal(0, 16), r.uniform(0.008, 0.025), 0.006); cents[near] += off * np.exp(-(x - a).clip(0) / fade) * (x >= a - ahead) * (x < a + 0.2)
        if tongued: puff[near] += r.uniform(0.25, 1.2) * np.exp(-0.5 * ((x - a - 0.004) / r.uniform(0.005, 0.012)) ** 2)
        if i and leap and edges[i] < m - 600: k = max(0, edges[i] + int(r.uniform(-200, 120))); click[k:k + 260] += r.uniform(0.2, 1) * r.normal(0, 1, 260) * np.exp(-np.arange(260) / 45)          # the keys
    shake *= 0.5 * (shaking(t) if shaking else 1.0)          # half of what was measured on the real players, which the user found too much in a song
    smooth = soft(pitch, 0.0032 * SR); push = soft(push, 0.014 * SR); dip += 20 * np.log10(np.clip((t - first + 0.012) / r.uniform(0.016, 0.045), 1e-3, 1) ** 1.3) - np.clip(t - last + 0.02, 0, 1) / r.uniform(0.05, 0.09) * 8.7; dip = dip.clip(-70, 0)
    rate = 5.2 + 0.5 * slow(r, m, 1.3) + r.uniform(-0.3, 0.3); vib = np.sin(2 * np.pi * np.cumsum(rate) / SR + r.uniform(0, 6.28)) * soft(shake, 0.02 * SR)
    cents += 17 * vib * (1 + 0.25 * slow(r, m, 1.0)) + 3.5 * slow(r, m, 1.2) + 1.5 * slow(r, m, 7) + 10 * (push - 0.6); push = push * (1 + 0.27 * vib + 0.035 * slow(r, m, 2.5) + 0.02 * slow(r, m, 9))
    s = ((0.075 + 0.5 * push + colour(t)) * 10 ** (0.0175 * dip)).clip(0, 1.15)[::STEP]; at = np.arange(m) / STEP; rows = np.arange(len(s)); low = dip[::STEP]; amp = push * 10 ** (dip / 20); voices = []
    for v in (0, 1):          # two voices take turns, so that one note dies while the next begins. In one voice, sliding from note to note, it was heard as an odd modulation
        mine = np.zeros(m); own = np.full(m, float(notes[min(v, len(notes) - 1)][2]))
        for i, (a, b) in enumerate(zip(edges, edges[1:])):
            if i % 2 == v: mine[a:b] = 1; own[a:b] = notes[i][2]
            elif i: c = (a + b) // 2; own[a:c] = notes[i - 1][2]; own[c:b] = notes[min(i + 1, len(notes) - 1)][2]
        if mine.any(): f = 440 * 2 ** ((own - 69 + cents / 100) / 12); q = own[::STEP]; voices.append((soft(mine, 0.002 * SR), f, 2 * np.pi * np.cumsum(f) / SR, np.c_[np.zeros(len(s)), look(TONE, q, s)] + FINGERS[q.astype(int).clip(0, 127), 1:], np.zeros(m), np.zeros(m)))
    for h in range(1, 11):          # every overtone drifts on its own
        drift = (1.1 if h > 1 else 0.4) * slow(r, m, 3.0) + 0.6 * slow(r, m, 16.0)
        if h > 1: drift += r.uniform(2, 5.5) * np.roll(vib, int(r.uniform(-0.05, 0.05) * SR))
        turn = 0.02 * h ** 0.5 * slow(r, m, 35.0) + r.uniform(0, 6.28)
        for _, f, ph, H, y, power in voices: A = 10 ** ((np.interp(at, rows, H[:, h - 1] + 0.175 * min(h - 1, 4) * low) + drift) / 20) * (f * h < 15000); y += A * np.sin(h * ph + turn); power += A * A
    tone = sum(w * y / np.sqrt(np.maximum(power, 1e-3)) for w, _, _, _, y, power in voices); power = sum(w * power for w, *_, power in voices); N = look(AIR, smooth[::STEP], s)
    air = breath(r, m, lambda q: 10 ** (np.interp(at, rows, N[:, q]) / 20) * (1 + (1.92 if q > 1 else 1.2) * puff)) / np.sqrt(np.maximum(power, 1e-3)) * push * 10 ** (soft(dip, 0.006 * SR) * 0.0225)
    f = 440 * 2 ** ((smooth - 69 + cents / 100) / 12); air *= (1 + 0.35 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * 10 ** (slow(r, m, 4.0) / 8)
    x = tone * amp + air + 0.006 * click * push; x[-400:] *= np.linspace(1, 0, 400); return t0, x
