# Take 12 desk: the kit about 4 dB forward of take 10, level with the red box.
# Take 10 desk: the kit is drier (drive 0.8, room -20) and sits under the boxes.
# Take 9 desk: take 8's balances; the four drum groups now share one bus with gentle tape-style saturation and one small room: fixed group faders, a small room, no limiter and no clipper; the whole track is trimmed to leave headroom.
import numpy as np, wave, sys
from synth import SR, conv, hp, db, a_rms, room_ir
from mix import lufs, pk999
def load(): return {k: v.astype(np.float64) for k, v in np.load('stems12.npz').items()}
KIT_DRIVE, KIT_ROOM = 0.8, -20.0
FADERS = dict(box=-8.8, pad=-12.0, bass=-17.0, kick=-2.5, snare=-4.0, hats=-8.7, toms=-5.7, wind=-15.0, far=-14.0)     # target peak of each group, dBFS before the trim
SENDS = dict(box=-14.0, pad=-12.0, snare=-13.0, hats=-22.0, toms=-15.0, wind=-11.0, far=-2.0)
def aw_st(x, w=0.05):
    from synth import a_weight
    N = 1 << int(np.ceil(np.log2(len(x)))); X = np.fft.rfft(x, N); f = np.fft.rfftfreq(N, 1 / SR); y = np.fft.irfft(X * a_weight(f), N)[:len(x)]
    k = int(w * SR); y = y[:len(y) // k * k].reshape(-1, k); return np.sqrt((y ** 2).mean(1))
def mix(out='mix12.wav', peak_db=-1.5):     # the usual headroom; the lighter kit leaves the take within half a dB of take 9's loudness
    s = load(); g = {}
    groups = dict(box=s['lead'] + s['follow'] + s['chords'], pad=s['pad'], bass=s['pedal'], kick=s['kick'], snare=s['snare'], hats=s['hats'], toms=s['toms'], wind=s['wind'], far=s['far'])
    for k, x in groups.items():
        ref = pk999(x) if k in ('box', 'bass', 'pad') else np.abs(x).max(); g[k] = 10 ** (FADERS[k] / 20) / ref if ref > 0 else 0.0; groups[k] = x * g[k]
    KIT = ('kick', 'snare', 'hats', 'toms'); kit = sum(groups[k] for k in KIT)
    kit_sat = np.tanh(KIT_DRIVE * kit) / KIT_DRIVE                                  # soft saturation: rounds the tallest hits by a dB or two, no hard clipping
    kit_room = np.stack([conv(kit_sat[:, c], room_ir(0.32, 5)[:, c]) for c in (0, 1)], 1) * 10 ** (KIT_ROOM / 20)
    groups['kitbus'] = kit_sat + kit_room
    dry = sum(v for k, v in groups.items() if k not in KIT); ir = room_ir()
    send = sum(groups[k] * 10 ** (SENDS[k] / 20) for k in SENDS); wet = np.stack([conv(send[:, c], ir[:, c]) for c in (0, 1)], 1)
    m = dry + wet; m = np.stack([hp(m[:, c], 28) for c in (0, 1)], 1)
    def tp(x):
        N = 1 << int(np.ceil(np.log2(len(x)))); X = np.fft.rfft(x, N); Y = np.zeros(2 * N + 1, complex); Y[:len(X)] = X; return np.abs(np.fft.irfft(Y, 4 * N) * 4).max()
    trim = 10 ** (peak_db / 20) / max(tp(m[:, 0]), tp(m[:, 1])); m *= trim
    d = (np.random.default_rng(1).random(m.shape) - np.random.default_rng(2).random(m.shape)) / 32768
    pcm = np.clip(np.round((m + d) * 32767), -32768, 32767).astype('<i2')
    w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
    print('master trim %.1f dB; sample peak %.2f dBFS; samples at full scale: %d' % (db(trim), db(np.abs(m).max()), int((np.abs(pcm) >= 32767).sum())))
    return m, groups, wet, trim, s, g
if __name__ == '__main__':
    m, groups, wet, trim, s, g = mix(); print(lufs('mix12.wav'))
    bt = np.load('bar_times12.npy'); sec = lambda a, b: slice(int(bt[a - 1] * SR), int(bt[b - 1] * SR))
    print('short-term loudness (A-weighted, 50 ms windows; 95th percentile of sounding windows) in bars 89-96, everything playing:')
    sl = sec(89, 97)
    for k in ('lead', 'chords'): v = aw_st(s[k][sl].mean(1)) * g['box'] * trim; print('  %-7s %6.1f' % (k, db(np.percentile(v[v > 1e-5], 95))))
    for k in ('pad', 'bass', 'kick', 'snare', 'hats', 'kitbus'): v = aw_st(groups[k][sl].mean(1)) * trim; print('  %-7s %6.1f   peak %6.1f  rms %6.1f' % (k, db(np.percentile(v[v > 1e-5], 95)), db(np.abs(groups[k][sl]).max() * trim), db(np.sqrt((groups[k][sl] ** 2).mean()) * trim)))
    print('by section: master rms and peak, dBFS')
    for nm, a, b in (('1-8 red alone', 1, 9), ('9-16 + kit', 9, 17), ('17-24 blue has the tune', 17, 25), ('25-40 tune turned over', 25, 41), ('41-48 first tune', 41, 49), ('49-64 second tune', 49, 65), ('65-72 red out', 65, 73), ('73-80 first tune, all', 73, 81), ('81-88 two boxes alone', 81, 89), ('89-96 all', 89, 97), ('97-104 thinning', 97, 105), ('105-112 red alone', 105, 113)):
        x = m[sec(a, b)]; print('  %-24s %6.1f %6.1f' % (nm, db(np.sqrt((x ** 2).mean())), db(np.abs(x).max())))
    seg = m[sec(89, 97)].mean(1); N = 1 << 21; X = np.abs(np.fft.rfft(seg, N)) ** 2; f = np.fft.rfftfreq(N, 1 / SR)
    b = np.array([10 * np.log10(X[(f >= c / 1.414) & (f < c * 1.414)].sum()) for c in (31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)])
    print('octave bands, bars 89-96:   31    63   125   250   500    1k    2k    4k    8k   16k'); print('                         ' + ' '.join('%5.1f' % v for v in b - b.max()))
    print('left %.1f dB, right %.1f dB' % (db(np.sqrt((m[:, 0] ** 2).mean())), db(np.sqrt((m[:, 1] ** 2).mean()))))
