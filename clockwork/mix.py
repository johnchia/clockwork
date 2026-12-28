# The mixing desk: one fader per group, one shared bus with soft saturation for the kit, one room around
# everything (room.py). No limiter and no clipper: the whole track is trimmed to leave headroom.
import json, wave
import numpy as np
from . import room
from .song import BUILD, SONG
from .render import S16, by_bar
from .dsp import SR, a_weight, db, hp, loudness, lp, lufs, pk999
def load(): return {k: v.astype(np.float64) for k, v in np.load(BUILD / 'stems.npz').items()}
KIT_DRIVE = SONG.drive     # move this down by as many dB as the kit goes up (and the reverse), to keep the same amount of saturation
WET = SONG.room             # dB: the whole room up or down; where things stand and how much room each one gets is in room.py
STEM = {'glock': 'bells', 'glock1': 'lead', 'glock2': 'follow', 'glock-chords': 'chords', 'rhodes': 'keys', 'hat': 'hats', 'open': 'openhat', 'knock': 'far', 'guitar-wall': 'wall', 'rhodes-chords': 'keychords'}      # the song file's names, where they differ from the stems'
FADERS = {STEM.get(k, k): v for k, v in SONG.levels.items()}     # target peak of each group, dBFS before the trim
NAME = {v: k for k, v in STEM.items()}
BELLS = () if SONG.by_loudness else ('lead', 'follow', 'chords'); KIT = ('kick', 'snare', 'clap', 'hats', 'openhat', 'cymbal', 'hands', 'shaker', 'toms', 'ride'); HELD = ('bells', 'organ', 'pedal', 'bass', 'keys', 'stabs', 'kalimba', 'flute', 'pad', 'air', 'guitar1', 'guitar2', 'guitar3', 'wall', 'strings', 'feedback')
ECHO = {STEM.get(k, k): v for k, v in SONG.echo.items()}; ECHO_BACK = 0.42      # dB of each part sent to the echo, and how much of each repeat comes round again
def aw_st(x, w=0.05):
    N = 1 << int(np.ceil(np.log2(len(x)))); X = np.fft.rfft(x, N); f = np.fft.rfftfreq(N, 1 / SR); y = np.fft.irfft(X * a_weight(f), N)[:len(x)]
    k = int(w * SR); y = y[:len(y) // k * k].reshape(-1, k); return np.sqrt((y ** 2).mean(1))
def echo(x):
    """repeats three sixteenths apart, crossing from side to side, each one duller than the last"""
    step = int(round(3 * S16 * SR)); out = np.zeros((len(x), 2)); y = hp(lp(x, 3500), 350)
    for i in range(1, 8):
        a = i * step
        if a >= len(x): break
        c = i % 2; out[a:, c] += 0.92 * y[:len(x) - a]; out[a:, 1 - c] += 0.39 * y[:len(x) - a]; y = lp(y, 3500) * ECHO_BACK
    return out
def moved(k, n):
    """what the faders of [moves] do to this stem on the desk, as a gain; 1 when the renderer has already moved them"""
    lines = [SONG.moves[m] for m in (NAME.get(k, k), 'drums' if k in KIT else None) if m in SONG.moves] if SONG.by_loudness else []
    return 10 ** (sum(by_bar(v, n) for v in lines) / 20)[:, None].astype(np.float32) if lines else 1.0
def by_ear(groups, g):
    """[levels loudness]: each part is measured as it was played, set to its level, and only then moved by its fader. So a fader move changes nothing but the bars it covers"""
    for k, x in groups.items():
        g[k] = 10 ** ((FADERS[k] - loudness(x)) / 20); groups[k] = x * g[k] * moved(k, len(x))
def mix(out=BUILD / 'mix.wav', peak_db=-1.5):
    s = load(); g = {}
    groups = {k: x for k, x in s.items() if k not in BELLS}
    if any(k in s for k in BELLS): groups['bells'] = sum(s[k] for k in BELLS if k in s)
    if SONG.by_loudness: by_ear(groups, g)
    for k, x in groups.items() if not SONG.by_loudness else ():
        ref = pk999(x) if k in HELD else np.abs(x).max(); g[k] = 10 ** (FADERS[k] / 20) / ref if ref > 0 else 0.0; groups[k] = x * g[k]
    kit = sum(groups[k] for k in KIT if k in groups)
    drive = KIT_DRIVE / max(1e-9, np.abs(kit).max()) if SONG.by_loudness and any(k in groups for k in KIT) else KIT_DRIVE          # by loudness the levels can be anywhere, so the saturation follows the loudest hit
    if any(k in groups for k in KIT): groups['kitbus'] = np.tanh(drive * kit) / drive                         # soft saturation: rounds the tallest hits by a dB or two, no hard clipping
    dry = sum(v for k, v in groups.items() if k not in KIT)
    parts = {k: (s[k] * g['bells']).mean(1) for k in BELLS if k in s} | {k: x.mean(1) for k, x in groups.items() if k not in ('bells', 'organ', 'kitbus')}
    for k in ('organ', 'stabs', 'pad', 'air', 'guitar3', 'wall', 'strings'):          # wide parts stand in two places
        if k in groups: parts.pop(k, None); parts |= {k + 'L': groups[k][:, 0] * 0.707, k + 'R': groups[k][:, 1] * 0.707}
    double = lambda sends: {**sends, **({'keychords': sends['keys']} if SONG.by_loudness and 'keys' in sends else {})}          # what the Rhodes sends, its chords send too
    sent = sum(((s[k] * g['bells'] if k in BELLS else groups[k]).mean(1) * 10 ** (v / 20) for k, v in double(ECHO).items() if k in s), np.zeros(len(dry)))
    groups['echo'] = echo(sent); dry = dry + groups['echo']
    if SONG.reverb:
        sent = sum(((groups['echo'] if k == 'echo' else s[k] * g['bells'] if k in BELLS else groups[k]).mean(1) * 10 ** (v / 20) for k, v in double({STEM.get(k, k): v for k, v in SONG.reverb.items()}).items() if k == 'echo' or k in s), np.zeros(len(dry)))
        groups['reverb'] = np.zeros_like(dry); room.add_room(groups['reverb'], sent, room.long_tail(SONG.reverb_seconds), 1 << 20); dry = dry + groups['reverb']
    late = room.tail(); wet = np.zeros_like(dry)
    for k, x in parts.items(): room.add_room(wet, x, room.response({'keychords': 'keys'}.get(k, k), late, WET))
    m = dry + wet; m = np.stack([hp(m[:, c], 28) for c in (0, 1)], 1)
    def tp(x):
        N = 1 << int(np.ceil(np.log2(len(x)))); X = np.fft.rfft(x, N); Y = np.zeros(2 * N + 1, complex); Y[:len(X)] = X; return np.abs(np.fft.irfft(Y, 4 * N) * 4).max()
    trim = 10 ** (peak_db / 20) / max(tp(m[:, 0]), tp(m[:, 1])); m *= trim
    d = (np.random.default_rng(1).random(m.shape) - np.random.default_rng(2).random(m.shape)) / 32768
    pcm = np.clip(np.round((m + d) * 32767), -32768, 32767).astype('<i2')
    w = wave.open(str(out), 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
    print('master trim %.1f dB; sample peak %.2f dBFS; samples at full scale: %d' % (db(trim), db(np.abs(m).max()), int((np.abs(pcm) >= 32767).sum())))
    return m, groups, wet, trim, s, g
if __name__ == '__main__':
    m, groups, wet, trim, s, g = mix(); print(lufs(BUILD / 'mix.wav')); (BUILD / 'gains.json').write_text(json.dumps({k: g[('bells' if k in BELLS else k)] * trim for k in s}))          # for heard.py
    bt = np.load(BUILD / 'bar_times.npy'); sec = lambda a, b: slice(int(bt[a - 1] * SR), int(bt[b] * SR)); rms = lambda x: db(np.sqrt((x ** 2).mean()))      # bars a to b
    _, a, b = SONG.fullest; sl = sec(a, b)
    print('levels in bars %d-%d: A-weighted (50 ms windows, 95th percentile of sounding windows), peak, rms' % (a, b))
    for k in [k for k in BELLS if k in s] + [k for k in groups if k != 'bells']:
        if np.abs((s if k in BELLS else groups)[k][sl]).max() < 1e-4: continue          # silent here
        x = (s[k][sl] * g['bells'] if k in BELLS else groups[k][sl]) * trim; v = aw_st(x.mean(1)); print('  %-12s %6.1f %6.1f %6.1f' % ({'kitbus': 'all drums'}.get(k, NAME.get(k, k)), db(np.percentile(v[v > 1e-5], 95)), db(np.abs(x).max()), rms(x)))
    print('by section: master rms and peak, dBFS')
    for nm, a, b in SONG.sections: x = m[sec(a, b)]; print('  %3d-%-3d %-24s %6.1f %6.1f' % (a, b, nm, rms(x), db(np.abs(x).max())))
    seg = m[sl].mean(1); N = 1 << 21; X = np.abs(np.fft.rfft(seg, N)) ** 2; f = np.fft.rfftfreq(N, 1 / SR)
    b = np.array([10 * np.log10(X[(f >= c / 1.414) & (f < c * 1.414)].sum()) for c in (31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)])
    print('octave bands there:   31    63   125   250   500    1k    2k    4k    8k   16k'); print('                   ' + ' '.join('%5.1f' % v for v in b - b.max()))
    print('left %.1f dB, right %.1f dB; mono playback loses %.1f dB' % (rms(m[:, 0]), rms(m[:, 1]), rms(m) - rms(m.mean(1))))
