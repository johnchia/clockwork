# Checks on the finished file (nobody here can listen).
import sys, wave
import numpy as np
from . import BUILD
from .dsp import SR, db, lufs
from .notation import name
wav = sys.argv[1] if len(sys.argv) > 1 else str(BUILD / 'mix.wav')
w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).astype(np.float64) / 32768
print('length %.1f s (%d:%02d); peak %.2f dBFS; samples at full scale %d' % (len(x) / SR, len(x) / SR // 60, len(x) / SR % 60, db(np.abs(x).max()), int((np.abs(x) >= 0.9999).sum())))
print(lufs(wav))
dx = np.abs(np.diff(x, axis=0)).max(1); print('largest sample-to-sample step %.3f of full scale at %.2f s; steps above 0.3: %d' % (dx.max(), dx.argmax() / SR, int((dx > 0.3).sum())))
ev = np.load(BUILD / 'bell_events.npy'); mono = x.mean(1)
def pitch_at(t, lo, hi):
    seg = mono[int(t * SR) + 300:int(t * SR) + 300 + 4096] * np.hanning(4096); X = np.abs(np.fft.rfft(seg, 1 << 17)); f = np.fft.rfftfreq(1 << 17, 1 / SR); m = (f > lo) & (f < hi); return f[m][X[m].argmax()]
print('the song read back from the file, where the bells play it alone in the breakdown (tuned 3 cents sharp on purpose):')
row = []
for t, l, p, g in [e for e in ev if e[1] == 0][:29]:
    f0 = 440 * 2 ** ((p - 69) / 12); f = pitch_at(t, f0 * 0.95, f0 * 1.05); row.append('%s %+.0f' % (name(int(p)), 1200 * np.log2(f / f0)))
print('   ' + ', '.join(row))
bt = np.load(BUILD / 'bar_times.npy'); print('tempo %.1f BPM; bar 1 at %.2f s; last chord %.2f s' % (240 / (bt[1] - bt[0]), bt[0], bt[-1]))
