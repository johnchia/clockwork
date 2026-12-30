# Which parts can be heard, section by section. For each part it asks how much of its loudness is left once everything else plays over it, band by
# band along the ear's own scale. 100 would be a part playing alone. The limits come from one listener's verdicts on eight versions of parts in the
# crescendo of Load-Bearing: bells at 0.7 and 2.8 and strings at 4.1 were not heard, an arpeggio at 5.5 was not but bells at 5.5 were 'perfect',
# bells at 7.2 'could be quieter', strings and arpeggio at 7.7 and 7.9 were heard. So between LOST and FAINT it depends on the part; trust an ear over this.
# Half-Heard: a voice at 8.3 over the full band 'works for me'; one crash left to ring alone, at 13.0, 'could be a bit quieter'.
import json, multiprocessing, wave
import numpy as np
from .song import BUILD, MELODIC, SONG
from .dsp import SR, a_weight, crew, curve, gated, k_weight
from .groove import drum_events
from .mix import NAME, WORN, on_desk, tape
LOST, FAINT = 3.0, 6.0
N, HOP = 4096, 2048
F = np.fft.rfftfreq(N, 1 / SR); BAND = 21.4 * np.log10(1 + 0.00437 * F); E = np.arange(1, 40)      # 39 bands, each about as wide as the ear can tell apart
EDGES = np.searchsorted(BAND, np.r_[E - 0.5, E[-1] + 0.5]); WEIGHT = a_weight(F) ** 2
SPREAD = np.array([[10 ** (-(10 * (heard - by) if heard >= by else 27 * (by - heard)) / 10) for heard in E] for by in E])      # a sound also covers its neighbours, mostly the higher ones
def bands(x):
    k = (len(x) - N) // HOP; out = np.zeros((max(k, 0), len(E))); w = np.hanning(N)
    for c in (0, 1):
        for a in range(0, k, 512): X = np.fft.rfft(x[np.arange(a, min(k, a + 512))[:, None] * HOP + np.arange(N), c] * w, axis=1); out[a:a + 512] += np.add.reduceat((X.real ** 2 + X.imag ** 2) * WEIGHT, EDGES, axis=1)[:, :-1]
    return out / N / N * 8
def left(part, whole):
    """per cent of the part's loudness that the rest leaves over, in its better moments; None if it hardly plays"""
    P = bands(part); power = P.sum(1)
    if not len(P) or power.max() < 1e-10: return None
    on = power > np.percentile(power, 95) * 10 ** -2.5
    if on.sum() < 4: return None
    P = P[on] @ SPREAD; M = bands(whole - part)[on] @ SPREAD; a, q = 0.23, 1e-10
    return 100 * np.percentile(((P + M + q) ** a - (M + q) ** a).sum(1) / ((P + q) ** a - q ** a).sum(1), 75)
HITS = {}          # the bars in which each drum is struck
for at, v, _ in drum_events(): HITS.setdefault({'ch': 'hat', 'oh': 'open', 'far': 'knock', 'crash': 'cymbal', 'swell': 'cymbal'}.get(v, 'snare' if v == 'rim' else 'hands' if v.startswith('drum-') else 'toms' if v.startswith('tom-') else v), set()).add(int(at // SONG.bar) + 1)
def written(name, a, b):
    """is this part meant to play in bars a to b? Without this, a note ringing on from the bars before would be reported as lost"""
    if name == 'piano': own = ('piano', 'piano-left')
    else: own = {'rhodes': ('rhodes', 'rhodes-chords')}.get(name, (name,)) if not SONG.by_loudness else (name,)
    if name == 'hidden': return any(SONG.around(k) for k in range(a, b + 1))
    if name in HITS: return any(a <= b1 <= b for b1 in HITS[name])
    if not any(p in SONG.layout for p in own): return b == SONG.bars          # it only plays in the ending
    return any(x <= b and a <= y and any(SONG.line(p, k) for k in range(max(a, x), min(b, y) + 1)) if p in MELODIC else x <= b and a <= y for p in own for x, y, *_ in SONG.layout.get(p, ()))
def both(x):
    """loudness as it is, and on something that plays little below 200 Hz, as a phone or a laptop"""
    M = 1 << int(np.ceil(np.log2(len(x)))); f = np.fft.rfftfreq(M, 1 / SR); k = k_weight(f); thin = curve('hp', 200, 0.707, f) ** 2; full, less = 0.0, 0.0
    del f
    for c in (0, 1): X = np.fft.rfft(x[:, c], M) * k; full = full + np.fft.irfft(X, M)[:len(x)] ** 2; X *= thin; less = less + np.fft.irfft(X, M)[:len(x)] ** 2; del X
    return gated(full), gated(less)
def one(k):
    with np.load(BUILD / 'stems.npz') as z: x = z[k]
    x = on_desk(k, x * np.float32(GAINS[k])); x = x if k in WORN else tape(x); w = wave.open(str(BUILD / 'mix.wav')); bt = np.load(BUILD / 'bar_times.npy'); row = []
    for _, a, b in SONG.sections:
        i, j = int(bt[a - 1] * SR), int(bt[b] * SR); w.setpos(i); row.append(None if not written(NAME.get(k, k), a, b) else left(x[i:j].astype(np.float64), np.frombuffer(w.readframes(j - i), '<i2').reshape(-1, 2) / 32768))
    full, less = both(x); return NAME.get(k, k), row, full - less, less
if __name__ == '__main__':
    GAINS = json.loads((BUILD / 'gains.json').read_text())
    with wave.open(str(BUILD / 'mix.wav')) as w: LENGTH = w.getnframes()
    with multiprocessing.get_context('fork').Pool(min(len(GAINS), crew(LENGTH, 4.9))) as pool: rows = pool.map(one, GAINS, chunksize=1)
    print('what can be heard: per cent of each part\'s loudness left by the others. Below %g it is probably lost, from %g to %g faint (fine for a background)' % (LOST, LOST, FAINT))
    print(' ' * 14 + ''.join('%9s' % ('%d-%d' % (a, b)) for _, a, b in SONG.sections))
    for name, row, *_ in rows: print('  %-12s' % name + ''.join('        .' if v is None else '%8.1f%s' % (v, '!' if v < LOST else '?' if v < FAINT else ' ') for v in row))
    for word, low, high in (('probably lost', -1, LOST), ('faint', LOST, FAINT)):
        for name, row, *_ in rows:
            at = ['%d-%d %s' % (a, b, nm) for (nm, a, b), v in zip(SONG.sections, row) if v is not None and low < v < high]
            if at: print('%s: %s in %s' % (word, name, ', '.join(at)))
    top = max(v for *_, v in rows); gone = ['%s (loses %.0f dB)' % (name, lost) for name, _, lost, v in rows if lost > 8 and top - v > 18]
    print('on a phone or laptop, which play little below 200 Hz: ' + ('nearly gone: ' + ', '.join(gone) if gone else 'every part still has a place'))
