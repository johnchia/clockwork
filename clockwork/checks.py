# Checks on the finished file (nobody here can listen).
import sys, wave
import numpy as np
from .song import BUILD, SONG
from .instruments import SOUNDS_UP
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
def alone(part, b): return SONG.line(part, b) and not any(SONG.line(o, b) for o in ('glock1', 'glock2', 'rhodes', 'kalimba', 'flute') if o != part) and not (part == 'rhodes' and SONG.line('bass', b)) and not SONG.stabs(b) and not SONG.chord('glock-chords', b)
for part, up in (('glock1', SOUNDS_UP), ('glock2', SOUNDS_UP), ('rhodes', 0), ('kalimba', 0), ('flute', 0)):      # up to eight bars of each, from the first place where no other tune, stab or (for the Rhodes) bass covers it
    first = next((b for b in range(1, SONG.bars + 1) if alone(part, b)), None)
    if first is None: continue
    row = []; b = first
    while b < first + 8 and b <= SONG.bars and alone(part, b):
        pos = 0
        for p, d in SONG.line(part, b):
            if p is not None: f0 = 440 * 2 ** ((p + up - 69) / 12); f = pitch_at(tt(b, pos), f0 * 0.95, f0 * 1.05); row.append('%s %+.0f' % (name(p + up), 1200 * np.log2(f / f0)))
            pos += d
        b += 1
    print('%s read back from the file in bars %d-%d (note, and cents away from concert pitch):' % (part, first, b - 1)); print('   ' + ', '.join(row))
bt = np.load(BUILD / 'bar_times.npy'); print('tempo %.1f BPM; bar 1 at %.2f s; end of the last bar %.2f s' % (240 / (bt[1] - bt[0]), bt[0], bt[-1]))
