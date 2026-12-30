# The mixing desk: one fader per group, one shared bus with soft saturation for the kit, one room around
# everything (room.py). No limiter and no clipper: the whole track is trimmed to leave headroom.
import json, wave
import numpy as np
from . import kept, room
from .song import BOWED, BUILD, SINGERS, SONG
from .render import S16, by_bar
from .dsp import SR, a_weight, at_once, crew, db, hp, loudness, lp, lufs, pk999
# A part of a ten-minute song is 0.4 GB as a stereo array, so no more than a few are ever in memory: each is read when its turn comes and added to the mix, and only what is needed again is put aside, on a kept.Shelf.
def stem(k):
    with np.load(BUILD / 'stems.npz') as z: return z[k].astype(np.float64)
def top(x): return max(x.max(), -x.min())          # np.abs(x).max(), without the copy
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
        def pass_(c): out[:, c] += lp(x[:, c], 2 ** (k / 3)) * near
        if near.any(): at_once(pass_, (0, 1), crew(len(x), 3))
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
        r = np.random.default_rng(113); depth = SONG.wobble * np.log(2) / 1200; waves = [(hz, share, r.uniform(0, 6.28)) for hz, share in ((0.43, 0.45), (0.97, 0.3), (1.7, 0.13), (6.3, 0.12))]; out = np.empty(x.shape)
        for i in range(0, len(x), 1 << 18):          # a few seconds at a time
            here = np.arange(i, min(i + (1 << 18), len(x))); t = here / SR; late = np.zeros(len(t))
            for hz, share, turn in waves: late += depth * share / (2 * np.pi * hz) * (1 - np.cos(2 * np.pi * hz * t + turn))
            at = np.clip(here - late * SR, 1, len(x) - 3); k = at.astype(int); u = (at - k)[:, None]; a, b, c, d = (x[k + j] for j in (-1, 0, 1, 2)); out[here[0]:here[-1] + 1] = b + 0.5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))
        x = out
    return x
def level(k, x):
    """what brings a part to its level. [levels loudness]: each part is measured as it was played, set to its level, and only then moved by its fader. So a fader move changes nothing but the bars it covers"""
    if SONG.by_loudness: return 10 ** ((FADERS[k] - loudness(x)) / 20)
    ref = pk999(x) if k in HELD else top(x); return 10 ** (FADERS[k] / 20) / ref if ref > 0 else 0.0
WIDE = ('organ', 'stabs', 'pad', 'air', 'guitar3', 'wall', 'strings')          # wide parts stand in two places in the room
def mix(out=BUILD / 'mix.wav', peak_db=-1.5 - SONG.quieter, look=slice(0)):
    """-> the mix, the parts as they are in the samples `look`, the trim, and what every part was multiplied by. Every sum is added up in the same order as if all parts were in memory, so that it is the same to the last bit"""
    with np.load(BUILD / 'stems.npz') as z: names = z.files
    bells = [k for k in BELLS if k in names]; groups = [k for k in names if k not in BELLS] + ['bells'] * bool(bells); g, seen, mono, shelf = {}, {}, {}, kept.Shelf(BUILD)          # mono: each part for the echo and the room; seen: what the report looks at
    def one(k):
        x = stem(k) if k != 'bells' else 0.0
        if k == 'bells':
            for b in bells: x = x + stem(b)
        v = level(k, x); x *= v; x = on_desk(k, x)
        if k in WIDE: mono[k + 'L'] = shelf.put(x[:, 0] * 0.707); mono[k + 'R'] = shelf.put(x[:, 1] * 0.707)
        if k != 'bells': mono[k] = shelf.put(x.mean(1))
        return v, x
    def add(some):
        """the sum of these parts, played side by side as far as the memory goes"""
        total = 0.0; team = crew(LENGTH, 6)
        for i in range(0, len(some), team):
            done = at_once(one, some[i:i + team], team)
            for k in some[i:i + team]:
                g[k], x = done.pop(0); seen[k] = shelf.put(x[look])
                if np.ndim(total): total += x
                else: x += 0.0; total = x          # the first
                del x
        return total
    LENGTH = len(stem(names[0]))
    worn = [k for k in WORN if k in groups]
    if worn: worn = [shelf.put(add(worn))]
    dry = add([k for k in groups if k not in KIT + WORN]); drums = [k for k in KIT if k in groups]
    if drums:
        kit = add(drums); drive = KIT_DRIVE / max(1e-9, top(kit)) if SONG.by_loudness else KIT_DRIVE          # by loudness the levels can be anywhere, so the saturation follows the loudest hit
        kit *= drive; np.tanh(kit, out=kit); kit /= drive; seen['kitbus'] = shelf.put(kit[look]); dry = dry + kit; del kit                         # soft saturation: rounds the tallest hits by a dB or two, no hard clipping
    for k in bells: x = stem(k); seen[k] = shelf.put(x[look]); x *= g['bells']; mono[k] = shelf.put(x.mean(1)); del x
    double = lambda sends: {**sends, **({'keychords': sends['keys']} if SONG.by_loudness and 'keys' in sends else {})}          # what the Rhodes sends, its chords send too
    def sent(sends):
        x = np.zeros(LENGTH)
        for k, v in double({STEM.get(k, k): v for k, v in sends.items()}).items():
            if k == 'echo' or k in names: x += mono[k] * 10 ** (v / 20)
        return x
    x = echo(sent(SONG.echo)); seen['echo'] = shelf.put(x[look]); dry += x
    if SONG.reverb:
        mono['echo'] = shelf.put(x.mean(1)); x[:] = 0; room.add_room(x, sent(SONG.reverb), room.long_tail(SONG.reverb_seconds), 1 << 20); seen['reverb'] = shelf.put(x[look]); dry += x
    x[:] = 0; wet = x; late = room.tail()
    for k in bells + [k for k in groups if k not in ('bells', *WIDE, *WORN)] + [k + side for k in WIDE if k in groups for side in 'LR']: room.add_room(wet, mono[k], room.response({'keychords': 'keys'}.get(k, k), late, WET))
    m = dry; m += wet; del x, wet, dry
    def rumble(c): m[:, c] = hp(m[:, c], 28)
    at_once(rumble, (0, 1), crew(LENGTH, 4)); m = tape(m)
    for x in worn: m += x
    def tp(x):
        N = 1 << int(np.ceil(np.log2(len(x)))); Y = np.zeros(2 * N + 1, complex); Y[:N // 2 + 1] = np.fft.rfft(x, N); y = np.fft.irfft(Y, 4 * N); y *= 4; return top(y)
    trim = 10 ** (peak_db / 20) / max(at_once(lambda c: tp(m[:, c]), (0, 1), crew(LENGTH, 10))); m *= trim
    w = wave.open(str(out), 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); full = 0; one_, other = np.random.default_rng(1), np.random.default_rng(2)
    for i in range(0, len(m), 1 << 18):
        x = m[i:i + (1 << 18)]; d = (one_.random(x.shape) - other.random(x.shape)) / 32768
        pcm = np.clip(np.round((x + d) * 32767), -32768, 32767).astype('<i2'); w.writeframesraw(pcm.tobytes()); full += int((np.abs(pcm) >= 32767).sum())
    w.close()
    print('master trim %.1f dB; sample peak %.2f dBFS; samples at full scale: %d' % (db(trim), db(top(m)), full))
    return m, {k: seen[k] for k in bells + [k for k in groups if k != 'bells'] + ['kitbus', 'echo', 'reverb'] if k in seen}, trim, {k: g['bells' if k in BELLS else k] for k in names}
if __name__ == '__main__':
    bt = np.load(BUILD / 'bar_times.npy'); sec = lambda a, b: slice(int(bt[a - 1] * SR), int(bt[b] * SR)); rms = lambda x: db(np.sqrt((x ** 2).mean()))      # bars a to b
    _, a, b = SONG.fullest; sl = sec(a, b)
    m, parts, trim, g = mix(look=sl); print(lufs(BUILD / 'mix.wav')); (BUILD / 'gains.json').write_text(json.dumps({k: v * trim for k, v in g.items()}))          # for heard.py
    print('levels in bars %d-%d: A-weighted (50 ms windows, 95th percentile of sounding windows), peak, rms' % (a, b))
    for k, x in parts.items():
        if top(x) < 1e-4: continue          # silent here
        x = (x * g[k] if k in BELLS else x) * trim; v = aw_st(x.mean(1))
        if v.max() <= 1e-5: continue          # only the end of a note from before
        print('  %-12s %6.1f %6.1f %6.1f' % ({'kitbus': 'all drums'}.get(k, NAME.get(k, k)), db(np.percentile(v[v > 1e-5], 95)), db(np.abs(x).max()), rms(x)))
    print('by section: master rms and peak, dBFS')
    for nm, a, b in SONG.sections: x = m[sec(a, b)]; print('  %3d-%-3d %-24s %6.1f %6.1f' % (a, b, nm, rms(x), db(np.abs(x).max())))
    seg = m[sl].mean(1); N = 1 << 21; X = np.abs(np.fft.rfft(seg, N)) ** 2; f = np.fft.rfftfreq(N, 1 / SR)
    b = np.array([10 * np.log10(X[(f >= c / 1.414) & (f < c * 1.414)].sum()) for c in (31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)])
    print('octave bands there:   31    63   125   250   500    1k    2k    4k    8k   16k'); print('                   ' + ' '.join('%5.1f' % v for v in b - b.max()))
    print('left %.1f dB, right %.1f dB; mono playback loses %.1f dB' % (rms(m[:, 0]), rms(m[:, 1]), rms(m) - rms(m.mean(1))))
