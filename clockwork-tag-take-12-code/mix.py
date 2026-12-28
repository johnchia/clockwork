# The desk: fixed faders, a little room, no limiter and no clipper. The whole track is turned down until its tallest peak has headroom.
import numpy as np, wave, sys, subprocess
from synth import *
def load(): return {k: v.astype(np.float64) for k, v in np.load('stems.npz').items()}
FADERS = dict(box=-9.0, kick=-6.0, snare=-4.5, hats=-10.5, toms=-5.0, wind=-16.0)      # target peak of each group, dBFS before the master trim
SENDS = dict(box=-15.0, snare=-13.0, hats=-22.0, toms=-16.0, wind=-12.0)                # how much of each goes to the room
def pk999(x): return np.percentile(np.abs(x[np.abs(x) > 1e-4]), 99.9)
def mix(out='mix.wav', peak_db=-1.5, verbose=True):
    s = load(); n = len(s['boxU']); g = {}
    groups = dict(box=s['boxU'] + s['boxL'], kick=s['kick'], snare=s['snare'], hats=s['hats'], toms=s['toms'], wind=s['wind'])
    for k, x in groups.items():
        ref = pk999(x) if k == 'box' else np.abs(x).max(); g[k] = 10 ** (FADERS[k] / 20) / ref; groups[k] = x * g[k]
    dry = sum(groups.values()); ir = room_ir()
    send = sum(groups[k] * 10 ** (SENDS[k] / 20) for k in SENDS)
    wet = np.stack([conv(send[:, c], ir[:, c]) for c in (0, 1)], 1)
    m = dry + wet; m = np.stack([hp(m[:, c], 28) for c in (0, 1)], 1)
    # true-peak estimate: 4x oversample by zero-stuffing in the frequency domain
    def tp(x):
        N = 1 << int(np.ceil(np.log2(len(x)))); X = np.fft.rfft(x, N); Y = np.zeros(2 * N + 1, complex); Y[:len(X)] = X; return np.abs(np.fft.irfft(Y, 4 * N) * 4).max()
    t = max(tp(m[:, 0]), tp(m[:, 1])); trim = 10 ** (peak_db / 20) / t; m *= trim
    d = (np.random.default_rng(1).random(m.shape) - np.random.default_rng(2).random(m.shape)) / 32768
    pcm = np.clip(np.round((m + d) * 32767), -32768, 32767).astype('<i2')
    w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
    if verbose:
        print('master trim %.1f dB; sample peak %.2f dBFS; true peak %.2f dBFS; samples at full scale: %d' % (db(trim), db(np.abs(m).max()), db(max(tp(m[:, 0]), tp(m[:, 1]))), int((np.abs(pcm) >= 32767).sum())))
        for k, x in groups.items(): print('  %-6s fader gain %6.1f dB -> peak %6.1f dBFS, rms %6.1f, A-weighted %6.1f (in the master)' % (k, db(g[k]), db(np.abs(x).max() * trim), db(np.sqrt((x ** 2).mean()) * trim), db(a_rms(x.mean(1)) * trim)))
        print('  room   rms %6.1f' % db(np.sqrt((wet ** 2).mean()) * trim))
        for nm in ('boxU', 'boxL'): print('  %-6s A-weighted %6.1f, rms %6.1f' % (nm, db(a_rms(s[nm].mean(1)) * g['box'] * trim), db(np.sqrt((s[nm] ** 2).mean()) * g['box'] * trim)))
    return m, groups, wet, trim
def lufs(fn):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', fn, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    tail = r[r.rfind('Summary:'):]; return ' '.join(tail.split())
if __name__ == '__main__':
    m, groups, wet, trim = mix(); print(lufs('mix.wav'))
    bt = np.load('bar_times.npy')
    print('by section (bars in playing order): A-weighted level of box / kick / snare+rim+clap / hats / toms, and master rms, peak')
    for nm, a, b in (('1-4 box, ticks', 1, 5), ('5-16 light kit', 5, 17), ('17-32 whole kit', 17, 33), ('33-40 minor, half time', 33, 41), ('41-45 G, whole kit', 41, 46), ('47-50 upside down', 47, 51), ('51-54 build', 51, 55), ('55-59 home', 55, 60), ('60-61 winding down', 60, 62)):
        sl = slice(int(bt[a - 1] * SR), int(bt[b - 1] * SR))
        print('  %-24s' % nm + ' '.join('%6.1f' % db(a_rms(groups[k][sl].mean(1)) * trim) for k in ('box', 'kick', 'snare', 'hats', 'toms')) + '   %6.1f %6.1f' % (db(np.sqrt((m[sl] ** 2).mean())), db(np.abs(m[sl]).max())))
