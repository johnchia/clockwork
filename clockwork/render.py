# Turns the notes (piece.py) and drum patterns (groove.py) into one sound file per part, using instruments.py.
import numpy as np
from . import BUILD, piece as Z
from .dsp import SR, db, fade_out
from .groove import KEY_AT, drum_events
from .instruments import TUNING, hat, kick, knock, pad_note, pedal_note, ratchet, rng, snare, tine_cal
BPM = 98.0; S16 = 60.0 / BPM / 4; NB = Z.NBARS; LEAD_IN = 3.3      # LEAD_IN: seconds before bar 1, while the key is wound
LAYER_DB = dict(lead=-3.0, follow=-7.2, chords=-13.0)              # the comb chords are only the attack on top of the organ
BASS_TILT, TOP_TILT = 2.5, 1.0                                     # dB per octave softer below A4 and above A5

# ---------- time: steady, until the spring runs down in the last bar ----------
def build_time():
    d = np.full((NB + 1) * 16 + 1, S16)
    for i in range(16): d[(NB - 1) * 16 + i] = S16 * (1 + 1.5 * (i / 15) ** 1.8)
    d[NB * 16:] = S16 * 2.6
    return LEAD_IN + np.r_[0, np.cumsum(d)]
T16 = build_time()
def tg(g): i = int(g); return T16[i] + (g - i) * (T16[i + 1] - T16[i])       # g = sixteenths from the start of bar 1
def tt(b, pos): return tg((b - 1) * 16 + pos)                                # b = bar number from 1

def ramp(points, x):
    xs, ys = zip(*points); return float(np.interp(x, xs, ys))
FADER = dict(   # mixer moves, in dB against bar position: parts are brought in and taken out by hand, not switched
    lead=[(1, 0), (15.5, 0), (17, -5), (25, -3), (26, 0), (62, 0), (65, -6), (73, 0), (113, 0)],
    follow=[(1, 2), (113, 2)],      # blue only solos now, lifted 2 dB as in its first solo
    chords=[(9, 0), (79, 0), (81, -9), (89, -6), (90.5, 0), (100, 0), (105, -10)],
    pedal=[(9, 0), (79.5, 0), (81, -6), (89, -3), (90, 0), (99, 0), (105, -10)])
def box_events():
    ev = []     # (time, layer, pitch, gain_db)
    for b in range(1, NB + 1):
        for layer, bar in (('lead', Z.lead_bar(b)), ('follow', Z.follow_bar(b))):
            if bar is None: continue
            pos = 0
            for p, d in bar:
                if p is not None:
                    acc = 0.7 if pos % 4 == 0 else (0.0 if pos % 2 == 0 else -0.8)
                    ev.append((tt(b, pos), layer, p, acc + ramp(FADER[layer], b + pos / 16)))
                pos += d
        ch = Z.chord_bar(b)
        if ch:
            for pos, g in ((0, 0.0), (10, -4.0)):
                for k, p in enumerate(ch): ev.append((tt(b, pos) + 0.024 * k, 'chords', p, g + ramp(FADER['chords'], b + pos / 16)))
    t0 = tt(NB + 1, 0)      # the last chord, rolled up the lead comb
    for k, p in enumerate((62, 66, 69, 74, 78, 81, 86)): ev.append((t0 + 0.09 * k * (1 + 0.1 * k), 'lead', p, -1.0))
    for k, p in enumerate((50, 57)): ev.append((t0 + 0.02 * k, 'chords', p, 6.0))
    return sorted(ev)
def render_box(events, n):
    out = {l: np.zeros((n, 2)) for l in TUNING}
    ref = np.median([tine_cal('lead', p)[1] for p in set(e[2] for e in events if e[1] == 'lead')])
    idx = {}
    for i, e in enumerate(events): idx.setdefault((e[1], e[2]), []).append(i)
    for (layer, p), ii in idx.items():
        x, lev = tine_cal(layer, p)
        g0 = (ref / lev) * 10 ** ((-BASS_TILT * max(0, 69 - p) - TOP_TILT * max(0, p - 81)) / 12 / 20)
        pan = {'lead': 0.28, 'follow': -0.3, 'chords': 0.0}[layer] + float(np.clip((p - 69) / 60.0, -0.2, 0.2))
        gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        for j, i in enumerate(ii):
            t, _, _, gdb = events[i]; t += rng.normal(0, 0.0018); a = int(t * SR)
            y = x * g0 * 10 ** ((gdb + LAYER_DB[layer] + rng.normal(0, 0.35)) / 20)
            if j + 1 < len(ii):
                stop = int((events[ii[j + 1]][0] - 0.012) * SR) - a
                if 0 < stop < len(y): y = fade_out(y[:stop].copy(), 10)
            y = y[:n - a]; out[layer][a:a + len(y), 0] += gl * y; out[layer][a:a + len(y), 1] += gr * y
    return out


def pad_fc(b): return 1400.0 if (57 <= b <= 64 or 89 <= b <= 96) else 1000.0      # the pad's filter opens a little where everything plays
def render_held(n):
    pad = np.zeros((n, 2)); pedal = np.zeros((n, 2))
    for b in range(1, NB + 1):
        ch = Z.chord_bar(b)
        if ch:
            g = 10 ** (ramp(FADER['chords'], b + 0.5) / 20); a = int(tt(b, 0) * SR); dur = tt(b + 1, 0) - tt(b, 0) - 0.05
            pd = Z.pedal_bar(b)
            for p in ch + ([pd[0][0] + 12] if pd else []):          # with the pedal, the chord also gets its root an octave above the pedal note
                y = pad_note(440.0 * 2 ** ((p - 69 + TUNING['chords'] / 100) / 12), dur, pad_fc(b)) * g * (0.6 if p not in ch else 1.0); y = y[:n - a]; pad[a:a + len(y)] += y
        bb = Z.pedal_bar(b)
        if bb:
            pos = 0
            for p, d in bb:
                if p is not None:
                    a = int(tt(b, pos) * SR); dur = tt(b, pos + d) - tt(b, pos) - 0.03
                    y = pedal_note(440.0 * 2 ** ((p - 69 + TUNING['chords'] / 100) / 12), dur + 0.03) * 10 ** (ramp(FADER['pedal'], b + pos / 16) / 20); y = y[:n - a]
                    pedal[a:a + len(y), 0] += y; pedal[a:a + len(y), 1] += y
                pos += d
    return pad, pedal

def render_drums(events, n):
    """events: (sixteenths, voice, strength)"""
    V = {'kick': kick, 'snare': snare, 'ch': hat, 'far': knock}
    PAN = {'kick': 0, 'snare': 0.05, 'ch': 0.2, 'far': -0.4}; STEM = {'kick': 'kick', 'snare': 'snare', 'ch': 'hats', 'far': 'far'}
    out = {g: np.zeros((n, 2)) for g in STEM.values()}; cache = {}
    for g, v, vel in events:
        key = (v, round(vel * 20) / 20)
        if key not in cache: cache[key] = V[v](key[1])
        a = int(tg(g) * SR); y = cache[key][:n - a]; gl, gr = np.cos((PAN[v] + 1) * np.pi / 4), np.sin((PAN[v] + 1) * np.pi / 4)
        out[STEM[v]][a:a + len(y), 0] += gl * y; out[STEM[v]][a:a + len(y), 1] += gr * y
    return out

if __name__ == '__main__':
    ev = box_events(); n = int((ev[-1][0] + 5.0) * SR); box = render_box(ev, n)
    dev = drum_events(); dr = render_drums(dev, n)
    wind = np.zeros((n, 2))
    def key(t0, clicks, span, g=1.0):
        y = ratchet(clicks, span); a = int(t0 * SR); y = y[:n - a]; wind[a:a + len(y), 0] += 0.8 * g * y; wind[a:a + len(y), 1] += 0.6 * g * y
    for t0, cl, sp in ((0.25, 9, 0.62), (1.15, 10, 0.66), (2.05, 11, 0.7)): key(t0, cl, sp)
    for b in KEY_AT: key(tt(b, 12), 6, 4 * S16 * 0.95, 0.8)
    key(tt(NB + 1, 0) + 3.4, 1, 0.01, 0.6)
    pad, pedal = render_held(n)
    stems = dict(wind=wind, pad=pad, pedal=pedal, **box, **dr)
    np.savez(BUILD / 'stems.npz', **{k: v.astype(np.float32) for k, v in stems.items()})
    L = list(TUNING); np.save(BUILD / 'box_events.npy', np.array([(t, L.index(l), p, g) for t, l, p, g in ev]))
    np.save(BUILD / 'bar_times.npy', np.array([tt(b, 0) for b in range(1, NB + 2)]))
    print('rendered %.1f s; %d comb notes, %d drum hits; bar 1 at %.2f s, last chord at %.2f s' % (n / SR, len(ev), len(dev), tt(1, 0), tt(NB + 1, 0)))
    for k, v in stems.items(): print('  %-6s peak %6.1f dB  rms %6.1f dB' % (k, db(np.abs(v).max()), db(np.sqrt((v ** 2).mean()))))
