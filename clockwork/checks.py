# Checks on the finished file (nobody here can listen).
import sys, wave
import numpy as np
from .song import BOWED, BUILD, SINGERS, SONG
from .instruments.bells import SOUNDS_UP
from .render import tt
from .dsp import SR, db, lufs
from .notation import name
wav = sys.argv[2] if len(sys.argv) > 2 else str(BUILD / 'mix.wav')
w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).astype(np.float64) / 32768
print('length %.1f s (%d:%02d); peak %.2f dBFS; samples at full scale %d' % (len(x) / SR, len(x) / SR // 60, len(x) / SR % 60, db(np.abs(x).max()), int((np.abs(x) >= 0.9999).sum())))
print(lufs(wav))
dx = np.abs(np.diff(x, axis=0)).max(1); print('largest sample-to-sample step %.3f of full scale at %.2f s; steps above 0.3: %d' % (dx.max(), dx.argmax() / SR, int((dx > 0.3).sum())))
mono = x.mean(1)
def pitch_at(t, lo, hi):
    seg = mono[int(t * SR) + 300:int(t * SR) + 300 + 4096] * np.hanning(4096); X = np.abs(np.fft.rfft(seg, 1 << 17)); f = np.fft.rfftfreq(1 << 17, 1 / SR); m = (f > lo) & (f < hi); return f[m][X[m].argmax()]
def alone(part, b): return SONG.line(part, b) and not any(SONG.line(o, b) for o in ('glock1', 'glock2', 'rhodes', 'kalimba', 'flute', *BOWED, 'continuo') if o != part) and not (part == 'rhodes' and SONG.line('bass', b)) and not SONG.stabs(b) and not SONG.chord('glock-chords', b)
for part, up in (('glock1', SOUNDS_UP), ('glock2', SOUNDS_UP), ('rhodes', 0), ('kalimba', 0), ('flute', 0)):      # up to eight bars of each, from the first place where no other tune, stab or (for the Rhodes) bass covers it
    first = next((b for b in range(1, SONG.bars + 1) if alone(part, b)), None)
    if first is None:
        if any(SONG.line(part, b) for b in range(1, SONG.bars + 1)): print('%s not read back: something else plays over it all the way through' % part)
        continue
    row = []; b = first
    while b < first + 8 and b <= SONG.bars and alone(part, b):
        pos = 0
        for p, d in SONG.line(part, b):
            if p is not None: f0 = 440 * 2 ** ((p + up - 69) / 12); f = pitch_at(tt(b, pos), f0 * 0.95, f0 * 1.05); row.append('%s %+.0f' % (name(p + up), 1200 * np.log2(f / f0)))
            pos += d
        b += 1
    print('%s read back from the file in bars %d-%d (note, and cents away from concert pitch):' % (part, first, b - 1)); print('   ' + ', '.join(row))
def tuning(x, p):
    """cents by which a sound is off pitch p, over its whole length so that vibrato evens out; None if there is nothing at that pitch. x: one note, mono"""
    f0 = 440 * 2 ** ((p - 69) / 12); n = len(x); X = np.fft.rfft(x * np.hanning(n)); f = np.fft.rfftfreq(n, 1 / SR); best = None; power = []
    for h in (1, 2, 3, 4):          # the strongest of the first four overtones, alone: how fast its phase runs is its frequency
        Y = np.zeros(n, complex); near = np.abs(f / (f0 * h) - 1) < 0.045; Y[:len(X)][near] = X[near]; z = np.fft.ifft(Y); e = (np.abs(z) ** 2).sum(); power.append(e)
        if best is None or e > best[0]: best = (e, h, z)
    e, h, z = best
    if e < 1e-12 or max(power[0], power[2]) < 1e-3 * max(power): return None          # only even overtones: it sounds an octave up
    return 1200 * np.log2(np.angle((z[1:] * np.conj(z[:-1])).sum()) * SR / (2 * np.pi) / (f0 * h))
def tuned(part, stems):
    """how well a part whose notes are steered, not computed from their pitch, is in tune: each note of its own stem of a fifth of a second or more, except trills and chords"""
    y = stems[part].mean(1); off = []; lost = []; left = 0
    for b in range(1, SONG.bars + 1):
        pos = 0; bar = SONG.line(part, b) or ()
        for (p, d), (under, _), (*_, trill) in zip(bar, *((SONG.hand(part, b), SONG.bowing(part, b)) if bar else ((), ()))):
            if p is not None:
                a, z = tt(b, pos), tt(b, pos + d); a += min(0.12, (z - a) * 0.3)          # not the start, where it finds its pitch
                if under or trill or z - a < 0.14: left += 1
                else: c = tuning(y[int(a * SR):int(z * SR)], p); (lost if c is None else off).append((abs(c or 0), c, '%s in bar %d' % (name(p), b)))
            pos += d
    if not off and not lost: return '%s not read back: it has only chords, trills or short notes' % part
    out = '%s, %d notes read back from its stem' % (part, len(off) + len(lost)) + (' (%d short notes, trills or chords left out)' % left if left else '')
    if off: out += ': half are within %.0f cents, the furthest off is %s, %+.0f' % (np.median([o[0] for o in off]), max(off)[2], max(off)[1])
    far = [o for o in sorted(off, reverse=True) if o[0] > 25]
    if far: out += '. More than 25 cents off: %d, such as %s' % (len(far), ', '.join('%s %+.0f' % (w, c) for _, c, w in far[:6]))
    if lost: out += '. NOT AT THEIR PITCH: %d, such as %s' % (len(lost), ', '.join(w for *_, w in lost[:6]))
    return out
def struck(y):
    """whether the piano's notes are there and in tune, chords and all: for each key the clearest of its overtones that no other key struck with it has, looked for where a stretched and stiff string should put it"""
    from .instruments.piano import pitch, stiffness
    keys = {}; off = []; lost = []; left = 0
    for part in ('piano-left', 'piano'):
        for b in range(1, SONG.bars + 1):
            pos = 0; bar = SONG.line(part, b) or ()
            for (p, d), (under, _) in zip(bar, SONG.hand(part, b) if bar else ()):
                if p is not None:
                    for q in (*under, p): keys.setdefault((b, pos), {})[q] = max(d, keys.get((b, pos), {}).get(q, 0))
                pos += d
    tone = lambda p, h: h * pitch(p) * np.sqrt(1 + stiffness(p) * h * h)
    for (b, pos), chord in keys.items():
        a = tt(b, pos) + 0.03 + SONG.late
        for p, d in chord.items():
            long = min(tt(b, pos + d) - a, 0.6); hs = [h for h in range(1, 13) if 120 < tone(p, h) < 4000 and all(abs(tone(q, j) / tone(p, h) - 1) > 0.05 for q in chord if q != p for j in range(1, 13))]
            if long < 0.15 or len(hs) < 4: left += 1; continue
            seg = y[int(a * SR):int((a + long) * SR)]; X = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 1 << 17)); hz = SR / (1 << 17); best = None; right = 0
            for h in hs:
                f = tone(p, h); i, j = int(f * 0.966 / hz), int(f * 1.035 / hz) + 1; k = i + int(X[i:j].argmax()); cents = 1200 * np.log2(k * hz / f)
                if abs(cents) < 30: right += 1; best = max(best or (0, 0), (X[k], cents))
            if right < 0.5 * len(hs): best = None          # most of its overtones have to be where they belong: one alone can be a neighbour's
            where = '%s in bar %d' % (name(p), b)
            if best is None: lost.append(where)
            else: off.append((abs(best[1]), best[1], where))
    if not off and not lost: return 'piano not read back: its notes are too short'
    out = 'piano, %d notes read back from its stem' % (len(off) + len(lost)) + (' (%d left out: too short, or hidden by the rest of their chord)' % left if left else '')
    if off: out += ': half are within %.0f cents, the furthest off is %s, %+.0f' % (np.median([o[0] for o in off]), max(off)[2], max(off)[1])
    if lost: out += '. NOT FOUND: %d, such as %s' % (len(lost), ', '.join(lost[:6]))
    return out
steered = [p for p in BOWED + SINGERS if p in SONG.layout]
if 'piano' in SONG.layout or 'piano-left' in SONG.layout: print(struck(np.load(BUILD / 'stems.npz')['piano'].mean(1)))
if steered:
    stems = np.load(BUILD / 'stems.npz')
    for part in steered: print(tuned(part, stems))
bt = np.load(BUILD / 'bar_times.npy'); print(('tempo in bar 1' if SONG.tempos else 'tempo') + ' %.1f BPM; bar 1 at %.2f s; end of the last bar %.2f s' % (60 * SONG.beats / (bt[1] - bt[0]), bt[0], bt[-1]))
hop = SR // 10; e = np.r_[0, np.cumsum((x ** 2).sum(1))]; a = np.arange(0, max(1, len(x) - 5 * hop), hop); v = e[a + 5 * hop] - e[a]; t = (a[v.argmax()] + 2.5 * hop) / SR; b = int(np.searchsorted(bt, t, 'right'))
print('loudest half second: around %d:%04.1f, in bar %d' % (t // 60, t % 60, min(b, SONG.bars)))
print('rms of each bar, dBFS:'); level = [db(np.sqrt((x[int(p * SR):int(q * SR)] ** 2).mean())) for p, q in zip(bt, bt[1:])]
for b in range(0, len(level), 16): print('  from bar %-3d ' % (b + 1) + ' '.join('%4.0f' % v for v in level[b:b + 16]))
