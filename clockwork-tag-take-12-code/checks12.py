# Checks on the finished take 12 file (nobody here can listen).
import numpy as np, wave, sys
from synth import SR, db
from mix import lufs
from notation import name
wav = sys.argv[1] if len(sys.argv) > 1 else 'mix12.wav'
w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).astype(np.float64) / 32768
print('length %.1f s (%d:%02d); peak %.2f dBFS; samples at full scale %d' % (len(x) / SR, len(x) / SR // 60, len(x) / SR % 60, db(np.abs(x).max()), int((np.abs(x) >= 0.9999).sum())))
print(lufs(wav))
dx = np.abs(np.diff(x, axis=0)).max(1); print('largest sample-to-sample step %.3f of full scale at %.2f s; steps above 0.3: %d' % (dx.max(), dx.argmax() / SR, int((dx > 0.3).sum())))
ev = np.load('box_events12.npy'); mono = x.mean(1)
def pitch_at(t, lo, hi):
    seg = mono[int(t * SR) + 300:int(t * SR) + 300 + 4096] * np.hanning(4096); X = np.abs(np.fft.rfft(seg, 1 << 17)); f = np.fft.rfftfreq(1 << 17, 1 / SR); m = (f > lo) & (f < hi); return f[m][X[m].argmax()]
print('the tune read back from the file (first time through, lead comb alone; it is tuned about 7 cents sharp on purpose):')
row = []
for t, l, p, g in [e for e in ev if e[1] == 0][:49]:
    f0 = 440 * 2 ** ((p - 69) / 12); f = pitch_at(t, f0 * 0.93, f0 * 1.07); row.append('%s %+.0f' % (name(int(p)), 1200 * np.log2(f / f0)))
print('   ' + ', '.join(row))
bt = np.load('bar_times12.npy'); print('tempo %.1f BPM; bar 1 at %.2f s; last bar starts %.2f s and takes %.2f s (a steady bar takes %.2f); last chord %.2f s' % (240 / (bt[1] - bt[0]), bt[0], bt[-2], bt[-1] - bt[-2], bt[1] - bt[0], bt[-1]))
# beating between the two combs when they meet on an octave: lead D5 against follower D4's second partial
print('combs: lead +7, follower -6, chords -10, bass -2 cents (each tine a further 2 cents either way)')
