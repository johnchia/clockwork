# The mixing desk: one fader per group, one shared bus with soft saturation for the kit, one room around
# everything (room.py). No limiter and no clipper: the whole track is trimmed to leave headroom.
import json, wave
import numpy as np
from . import room
from .song import BOWED, BUILD, SINGERS, SONG
from .render import S16, by_bar
from .dsp import SR, a_weight, at_once, crew, db, hp, loudness, lp, lufs, pk999
def load(): return {k: v if SONG.by_loudness else v.astype(np.float64) for k, v in np.load(BUILD / 'stems.npz').items()}          # by loudness they stay small until each is wanted: a long song with many parts would not fit in memory
KIT_DRIVE = SONG.drive     # move this down by as many dB as the kit goes up (and the reverse), to keep the same amount of saturation
WET = SONG.room             # dB: the whole room up or down; where things stand and how much room each one gets is in room.py
STEM = {'glock': 'bells', 'glock1': 'lead', 'glock2': 'follow', 'glock-chords': 'chords', 'rhodes': 'keys', 'hat': 'hats', 'open': 'openhat', 'knock': 'far', 'guitar-wall': 'wall', 'rhodes-chords': 'keychords'}      # the song file's names, where they differ from the stems'
FADERS = {STEM.get(k, k): v for k, v in SONG.levels.items()}     # target peak of each group, dBFS before the trim
NAME = {v: k for k, v in STEM.items()}
BELLS = () if SONG.by_loudness else ('lead', 'follow', 'chords'); KIT = ('kick', 'snare', 'clap', 'hats', 'openhat', 'cymbal', 'hands', 'shaker', 'toms', 'ride', 'foot'); HELD = ('bells', 'organ', 'pedal', 'bass', 'keys', 'stabs', 'kalimba', 'flute', 'pad', 'air', 'guitar1', 'guitar2', 'guitar3', 'wall', 'strings', 'feedback', 'hiss', 'piano', *BOWED, 'continuo', 'bowed-guitar', *SINGERS, 'hidden')
WORN = ('crackle', 'hiss')          # they lie over the finished sound: no room, no wobble, no filter on the mix
BUILT_IN = ('organ', 'stabs', 'pad', 'strings')          # their [filter] is part of how render.py plays them
ECHO = {STEM.get(k, k): v for k, v in SONG.echo.items()}; ECHO_BACK = 0.42      # dB of each part sent to the echo, and how much of each repeat comes round again
def aw_st(x, w=0.05):
    N = 1 << int(np.ceil(np.log2(len(x)))); X = np.fft.rfft(x, N); f = np.fft.rfftfreq(N, 1 / SR); y = np.fft.irfft(X * a_weight(f), N)[:len(x)]
    k = int(w * SR); y = y[:len(y) // k * k].reshape(-1, k); return np.sqrt((y ** 2).mean(1))
def echo(x):
    """repeats three sixteenths apart, crossing from side to side, each one duller than the last"""
    step = int(round(3 * S16 * SR)); out = np.zeros((len(x), 2))
    if not x.any(): return out
    y = hp(lp(x, 3500), 350)
    for i in range(1, 8):
        a = i * step
        if a >= len(x): break
        c = i % 2; out[a:, c] += 0.92 * y[:len(x) - a]; out[a:, 1 - c] += 0.39 * y[:len(x) - a]; y = lp(y, 3500) * ECHO_BACK
    return out
def moved(k, n):
    """what the faders of [moves] do to this stem on the desk, as a gain; 1 when the renderer has already moved them"""
    lines = [SONG.moves[m] for m in (NAME.get(k, k), 'drums' if k in KIT else None) if m in SONG.moves] if SONG.by_loudness else []
    return 10 ** (sum(by_bar(v, n) for v in lines) / 20)[:, None].astype(np.float32) if lines else 1.0
def closing(x, points):
    """a low-pass whose cutoff follows a line of (bar, Hz): between two of a row of fixed filters a third of an octave apart, whichever two are nearest"""
    hz = np.clip(by_bar(points, len(x)), 60, 20000); step = np.log2(hz) * 3; out = np.zeros(x.shape)
    for k in range(int(np.floor(step.min())), int(np.ceil(step.max())) + 1):
        near = np.clip(1 - np.abs(step - k), 0, 1)
        if near.any(): out += np.stack(at_once(lambda c: lp(x[:, c], 2 ** (k / 3)), (0, 1)), 1) * near[:, None]
    return out
def cutoffs(name): unit, pts = SONG.filters[name]; return [(b, 100 * 2 ** v if unit == 'octaves' else v) for b, v in pts]
def on_desk(k, x):
    """a stem at its level -> after its fader and its filter. The filter comes last, so closing it makes a part quieter, as it would on a desk"""
    x = x * moved(k, len(x))
    for name in (NAME.get(k, k), 'drums' if k in KIT else None):
        if name in SONG.filters and name not in BUILT_IN: x = closing(x, cutoffs(name))
    return x
def tape(x):
    """what happens to the whole mix: its filter, and the unsteady speed of an old machine"""
    if 'mix' in SONG.filters: x = closing(x, cutoffs('mix'))
    if SONG.wobble:
        t = np.arange(len(x)) / SR; r = np.random.default_rng(113); depth = SONG.wobble * np.log(2) / 1200; late = np.zeros(len(x))
        for hz, share in ((0.43, 0.45), (0.97, 0.3), (1.7, 0.13), (6.3, 0.12)): late += depth * share / (2 * np.pi * hz) * (1 - np.cos(2 * np.pi * hz * t + r.uniform(0, 6.28)))
        at = np.clip(np.arange(len(x)) - late * SR, 1, len(x) - 3); i = at.astype(int); u = (at - i)[:, None]; a, b, c, d = (x[i + j] for j in (-1, 0, 1, 2)); x = b + 0.5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))
    return x
def by_ear(groups, g):
    """[levels loudness]: each part is measured as it was played, set to its level, and only then moved by its fader. So a fader move changes nothing but the bars it covers"""
    def one(k): x = groups[k].astype(np.float64); v = 10 ** ((FADERS[k] - loudness(x)) / 20); return v, on_desk(k, x * v)
    names = list(groups)
    for k, (v, x) in zip(names, at_once(one, names, crew(len(groups[names[0]]), 6))): g[k] = v; groups[k] = x
def mix(out=BUILD / 'mix.wav', peak_db=-1.5 - SONG.quieter):
    s = load(); g = {}
    groups = {k: x for k, x in s.items() if k not in BELLS}
    if any(k in s for k in BELLS): groups['bells'] = sum(s[k] for k in BELLS if k in s)
    if SONG.by_loudness: by_ear(groups, g); s = dict.fromkeys(s)          # from here on only their names are needed
    for k, x in groups.items() if not SONG.by_loudness else ():
        ref = pk999(x) if k in HELD else np.abs(x).max(); g[k] = 10 ** (FADERS[k] / 20) / ref if ref > 0 else 0.0; groups[k] = on_desk(k, x * g[k])
    kit = sum(groups[k] for k in KIT if k in groups)
    drive = KIT_DRIVE / max(1e-9, np.abs(kit).max()) if SONG.by_loudness and any(k in groups for k in KIT) else KIT_DRIVE          # by loudness the levels can be anywhere, so the saturation follows the loudest hit
    if any(k in groups for k in KIT): groups['kitbus'] = np.tanh(drive * kit) / drive                         # soft saturation: rounds the tallest hits by a dB or two, no hard clipping
    dry = sum(v for k, v in groups.items() if k not in KIT + WORN)
    parts = {k: (s[k] * g['bells']).mean(1) for k in BELLS if k in s} | {k: x.mean(1) for k, x in groups.items() if k not in ('bells', 'organ', 'kitbus') + WORN}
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
    m = dry + wet; m = np.stack(at_once(lambda c: hp(m[:, c], 28), (0, 1)), 1)
    m = tape(m) + sum(groups[k] for k in WORN if k in groups)
    def tp(x):
        N = 1 << int(np.ceil(np.log2(len(x)))); X = np.fft.rfft(x, N); Y = np.zeros(2 * N + 1, complex); Y[:len(X)] = X; return np.abs(np.fft.irfft(Y, 4 * N) * 4).max()
    trim = 10 ** (peak_db / 20) / max(at_once(lambda c: tp(m[:, c]), (0, 1), crew(len(m), 6))); m *= trim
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
        x = (s[k][sl] * g['bells'] if k in BELLS else groups[k][sl]) * trim; v = aw_st(x.mean(1))
        if v.max() <= 1e-5: continue          # only the end of a note from before
        print('  %-12s %6.1f %6.1f %6.1f' % ({'kitbus': 'all drums'}.get(k, NAME.get(k, k)), db(np.percentile(v[v > 1e-5], 95)), db(np.abs(x).max()), rms(x)))
    print('by section: master rms and peak, dBFS')
    for nm, a, b in SONG.sections: x = m[sec(a, b)]; print('  %3d-%-3d %-24s %6.1f %6.1f' % (a, b, nm, rms(x), db(np.abs(x).max())))
    seg = m[sl].mean(1); N = 1 << 21; X = np.abs(np.fft.rfft(seg, N)) ** 2; f = np.fft.rfftfreq(N, 1 / SR)
    b = np.array([10 * np.log10(X[(f >= c / 1.414) & (f < c * 1.414)].sum()) for c in (31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)])
    print('octave bands there:   31    63   125   250   500    1k    2k    4k    8k   16k'); print('                   ' + ' '.join('%5.1f' % v for v in b - b.max()))
    print('left %.1f dB, right %.1f dB; mono playback loses %.1f dB' % (rms(m[:, 0]), rms(m[:, 1]), rms(m) - rms(m.mean(1))))
