# Turns the notes and drum patterns of the song file into one sound file per part, using instruments.py.
import numpy as np
from .song import BUILD, SONG
from .dsp import SR, a_rms, db, fade_out
from .groove import drum_events
from .instruments import SOUNDS_UP, TUNING, bass_note, bell_level, bell_take, clap, crash, deep_kick, hat, keys_note, knock, open_hat, organ_note, pedal_note, rng, snare, soft_kick, stab_note
BPM = SONG.tempo; S16 = 60.0 / BPM / 4; NB = SONG.bars; LEAD_IN = SONG.lead_in      # LEAD_IN: seconds before bar 1
PART = dict(lead='glock1', follow='glock2', chords='glock-chords')      # the bells' names in here, and in the song file
LAYER_DB = dict(lead=-3.0, follow=-7.2, chords=-13.0)              # the bell chords are only the attack on top of the organ
BASS_TILT, TOP_TILT = 2.5, 1.0                                     # dB per octave softer below A4 and above A5

# ---------- time: steady, shuffled if the song says so, and slowing down in the last bar if it says so ----------
def shuffle(g):
    """sixteenths from the start of bar 1, as written -> as played. swing is where the second of each pair falls: 0.5 is straight"""
    i, u = divmod(g / 2, 1); return 2 * (i + (u * 2 * SONG.swing if u < 0.5 else SONG.swing + (u - 0.5) * 2 * (1 - SONG.swing)))
def build_time():
    d = np.full((NB + 4) * 16 + 1, S16); last, after = SONG.slow_down
    for i in range(16): d[(NB - 1) * 16 + i] = S16 * (1 + (last - 1) * (i / 15) ** 1.8)
    d[NB * 16:] = S16 * after
    return LEAD_IN + np.r_[0, np.cumsum(d)]
T16 = build_time() if SONG.slow_down else None
def tg(g):
    """seconds at g sixteenths from the start of bar 1"""
    g = shuffle(g)
    if T16 is None: return LEAD_IN + S16 * g
    i = int(g); return T16[i] + (g - i) * (T16[i + 1] - T16[i])
def tt(b, pos): return tg((b - 1) * 16 + pos)                                # b = bar number from 1

def ramp(points, x):
    xs, ys = zip(*points); return float(np.interp(x, xs, ys))
def fader(part, x): return ramp(SONG.moves.get(part, [(1, 0)]), x)      # dB at bar position x: parts are brought in and taken out by hand, not switched
def bright(part, b): unit, pts = SONG.filters[part]; v = ramp(pts, b); return 100 * 2 ** v if unit == 'octaves' else v      # Hz
def ending(part):
    """-> (seconds, pitch, its line of the song file) for each note this part plays after the last bar"""
    for o in SONG.ending:
        if o['who'] == part:
            for k, p in enumerate(o['notes']): yield tt(NB + 1, 0) + o['start'] + o['step'] * k * (1 + o['widen'] * k), p, o
def bell_events():
    ev = []     # (time, layer, sounding pitch, gain_db, hardness of the stroke)
    for b in range(1, NB + 1):
        for layer, bar in (('lead', SONG.line('glock1', b)), ('follow', SONG.line('glock2', b))):
            if bar is None: continue
            pos = 0
            for p, d in bar:
                if p is not None:
                    acc = 0.7 if pos % 4 == 0 else (0.0 if pos % 2 == 0 else -0.8)
                    ev.append((tt(b, pos), layer, p + SOUNDS_UP, acc + fader(PART[layer], b + pos / 16), 0.9 if pos % 4 == 0 else 0.6 if pos % 2 == 0 else 0.35))
                pos += d
        for pos, g in ((0, 0.0), (10, -4.0)):          # the chord struck twice a bar, its notes one after another
            for k, p in enumerate(SONG.chord('glock-chords', b) or ()): ev.append((tt(b, pos) + 0.024 * k, 'chords', p + SOUNDS_UP, g + fader('glock-chords', b + pos / 16), 0.35))
    for layer, part in PART.items(): ev += [(t, layer, p + SOUNDS_UP, o['level'], o['hard']) for t, p, o in ending(part)]
    return sorted(ev)
def render_bells(events, n):
    out = {l: np.zeros((n, 2)) for l in TUNING}
    if not events: return out
    ref = np.median([bell_level('lead', p) for p in set(e[2] for e in events if e[1] == 'lead') or set(e[2] for e in events)])
    idx = {}
    for i, e in enumerate(events): idx.setdefault((e[1], e[2]), []).append(i)
    for (layer, p), ii in idx.items():
        g0 = (ref / bell_level(layer, p)) * 10 ** ((-BASS_TILT * max(0, 69 - p) - TOP_TILT * max(0, p - 81)) / 12 / 20)
        pan = {'lead': 0.28, 'follow': -0.3, 'chords': 0.0}[layer] + float(np.clip((p - SOUNDS_UP - 69) / 60.0, -0.2, 0.2))
        gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        for j, i in enumerate(ii):
            t, _, _, gdb, hard = events[i]; t += rng.normal(0, 0.0018); a = int(t * SR)
            y = bell_take(layer, p, hard, j) * g0 * 10 ** ((gdb + LAYER_DB[layer] + rng.normal(0, 0.35)) / 20)
            if j + 1 < len(ii):         # the next stroke on the same bar takes over from this one
                stop = int((events[ii[j + 1]][0] + 0.03) * SR) - a
                if 0 < stop < len(y): y = fade_out(y[:stop].copy(), 40)
            y = y[:n - a]; out[layer][a:a + len(y), 0] += gl * y; out[layer][a:a + len(y), 1] += gr * y
    return out

# ---------- held sounds ----------
EARLY = 0.025      # seconds: pipes take a moment to speak, so the organ is played this much ahead to sound on the beat
def render_held(n):
    organ = np.zeros((n, 2)); pedal = np.zeros((n, 2))
    for b in range(1, NB + 1):
        ch = SONG.chord('organ', b)
        if ch:
            g = 10 ** (fader('organ', b + 0.5) / 20); a = int((tt(b, 0) - EARLY) * SR); dur = tt(b + 1, 0) - tt(b, 0) - 0.05
            pd = SONG.line('pedal', b)
            for p in ch + ([pd[0][0] + 12] if pd and pd[0][0] is not None else []):          # with the pedal, the chord also gets its root an octave above the pedal note
                y = organ_note(p, dur, TUNING['chords'], bright('organ', b), b) * g * (0.6 if p not in ch else 1.0); y = y[:n - a]; organ[a:a + len(y)] += y
        bb = SONG.line('pedal', b)
        if bb:
            pos = 0
            for p, d in bb:
                if p is not None:
                    a = int((tt(b, pos) - EARLY) * SR); dur = tt(b, pos + d) - tt(b, pos) - 0.03
                    y = pedal_note(p, dur + 0.03, TUNING['chords'], 16 * b + pos) * 10 ** (fader('pedal', b + pos / 16) / 20); y = y[:n - a]
                    pedal[a:a + len(y), 0] += y; pedal[a:a + len(y), 1] += y
                pos += d
    return organ, pedal

def render_drums(events, n):
    """events: (sixteenths, voice, strength)"""
    V = {'kick': {'soft': soft_kick, 'deep': deep_kick}[SONG.sound.get('kick', 'deep')], 'snare': snare, 'clap': clap, 'ch': hat, 'oh': open_hat, 'crash': crash, 'swell': crash, 'far': knock}
    PAN = {'kick': 0, 'snare': 0.05, 'clap': -0.05, 'ch': 0.25, 'oh': -0.15, 'crash': 0.1, 'swell': -0.1, 'far': -0.4} | SONG.pan; STEM = {'kick': 'kick', 'snare': 'snare', 'clap': 'clap', 'ch': 'hats', 'oh': 'openhat', 'crash': 'cymbal', 'swell': 'cymbal', 'far': 'far'}
    out = {g: np.zeros((n, 2)) for g in STEM.values()}
    for i, (g, v, vel) in enumerate(events):
        a = int(tg(g) * SR); y = V[v](vel, np.random.default_rng([41, i]))
        if v == 'swell': y = y[::-1]; a -= len(y)
        y = y[:n - a]; gl, gr = np.cos((PAN[v] + 1) * np.pi / 4), np.sin((PAN[v] + 1) * np.pi / 4)
        out[STEM[v]][a:a + len(y), 0] += gl * y; out[STEM[v]][a:a + len(y), 1] += gr * y
    return out

# ---------- bass, and the pump that makes room for the kick ----------
def pump(n, events, depth_db, back=0.20):
    """a gain that dips by depth_db at each kick and has recovered after back seconds"""
    g = np.zeros(n); k = int(back * SR); u = np.arange(k) / k; shape = -depth_db * (1 - u * u * (3 - 2 * u)); rise = int(0.004 * SR); shape[:rise] *= np.linspace(0, 1, rise)
    for s, v, _ in events:
        if v == 'kick': a = int(tg(s) * SR); m = min(k, n - a); g[a:a + m] = np.minimum(g[a:a + m], shape[:m])
    return 10 ** (g / 20)
def render_bass(n):
    out = np.zeros(n)
    for b in range(1, NB + 1):
        pos = 0
        for p, d in SONG.line('bass', b) or ():
            if p is not None:
                r = np.random.default_rng([43, b, pos]); a = int(tt(b, pos) * SR); y = bass_note(p, (tt(b, pos + d) - tt(b, pos)) * 0.88, 1.0 if d > 1 else 0.85, r)[:n - a]; out[a:a + len(y)] += y * 10 ** (fader('bass', b) / 20)
            pos += d
    for t, p, o in ending('bass'): y = bass_note(p, o['length'], o['hard'], np.random.default_rng(44)) * o['gain']; y *= np.exp(-np.arange(len(y)) / SR / 1.6); a = int(t * SR); y = y[:n - a]; out[a:a + len(y)] += y
    return np.stack([out, out], 1)

# ---------- Rhodes and stabs ----------
def render_keys(n):
    out = np.zeros(n); level = {}
    for b in range(1, NB + 1):
        pos = 0
        for p, d in SONG.line('rhodes', b) or ():
            if p is not None:
                r = np.random.default_rng([47, b, pos]); vel = (0.75 if pos % 4 == 0 else 0.62 if pos % 2 == 0 else 0.5) * r.uniform(0.9, 1.1)
                if p not in level: level[p] = a_rms(np.r_[keys_note(p, 0.25, 0.65, np.random.default_rng(0))[:int(0.25 * SR)], np.zeros(SR)])      # so the tune is even from note to note
                y = keys_note(p, (tt(b, pos + d) - tt(b, pos)) * 0.97, vel, r) / level[p] * 0.1 * 10 ** (fader('rhodes', b + pos / 16) / 20); a = int((tt(b, pos) + r.normal(0, 0.002)) * SR); y = y[:n - a]; out[a:a + len(y)] += y
            pos += d
    for t, p, o in ending('rhodes'): y = keys_note(p, o['length'], o['hard'], np.random.default_rng([48, p])) * o['gain']; a = int(t * SR); y = y[:n - a]; out[a:a + len(y)] += y
    sway = 0.16 * np.sin(2 * np.pi / (4 * S16) * np.arange(n) / SR)      # the gentle left-right tremolo of a stage piano, in time: once a beat
    return np.stack([out * np.sqrt((1 + sway) / 2), out * np.sqrt((1 - sway) / 2)], 1)
def render_stabs(n):
    out = np.zeros((n, 2))
    for b in range(1, NB + 1):
        chord, rhythm, strength = SONG.stabs(b) or ((), (), 1.0); g = 10 ** (fader('stabs', b + 0.5) / 20) * strength
        for pos, d in rhythm:
            for p in chord:
                y = stab_note(p, (tt(b, pos + d) - tt(b, pos)) * 0.8, bright('stabs', b), np.random.default_rng([53, b, pos, p])); a = int(tt(b, pos) * SR); y = y[:n - a]; out[a:a + len(y)] += y * g * (1.0 if d > 1 else 0.75)
    return out

if __name__ == '__main__':
    n = int((tt(NB + 1, 0) + SONG.tail) * SR); ev = bell_events(); bells = render_bells(ev, n)
    dev = drum_events(); dr = render_drums(dev, n); organ, pedal = render_held(n)
    parts = dict(organ=organ, pedal=pedal, bass=render_bass(n), stabs=render_stabs(n), keys=render_keys(n), **bells, **dr)
    for part, (depth, back) in SONG.pump.items(): parts[{'rhodes': 'keys'}.get(part, part)] *= pump(n, dev, depth, back)[:, None]
    stems = {k: v for k, v in parts.items() if v.any()}          # parts that never play are left out
    np.savez(BUILD / 'stems.npz', **{k: v.astype(np.float32) for k, v in stems.items()})
    L = list(TUNING); np.save(BUILD / 'bell_events.npy', np.array([(t, L.index(l), p, g) for t, l, p, g, _ in ev]))
    np.save(BUILD / 'bar_times.npy', np.array([tt(b, 0) for b in range(1, NB + 2)]))
    print('rendered %.1f s; %d bell notes, %d drum hits; bar 1 at %.2f s, end of last bar at %.2f s' % (n / SR, len(ev), len(dev), tt(1, 0), tt(NB + 1, 0)))
    for k, v in stems.items(): print('  %-7s peak %6.1f dB  rms %6.1f dB' % (k, db(np.abs(v).max()), db(np.sqrt((v ** 2).mean()))))
