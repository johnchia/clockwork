# Take 12 sound: take 10's kit, busier (ghost runs from the first full section, hat flicks from bar 35) and mixed forward; blue only in its solos.
# Take 10 sound: take 9's boxes and organ with a new, lighter kit (three dry voices, three pattern wheels; see below).
# Take 9 sound: take 8 with the kit rebuilt (voices, patterns and fills below; the kit's shared saturation and room are in mix9.py).
# Take 8 sound: take 7 with the blue box 3 dB down on take 6 instead of 5 (lifted 2 dB for its solo).
# Take 7 sound: take 6 with the blue box 5 dB down (lifted 3 dB for its solo), and the organ chords and pedal dropping in at bar 9 with no fade.
# Take 6 sound: as take 5, without the bass line; the chords reach down to an organ pedal instead (piece6.py), and fade in from bar 9.
# Take 5 sound: as take 4, with the boxes' octaves swapped (piece5.py), the new bass line, and a pad that opens a little in the two fullest stretches.
# Take 4 sound: as take 3; only who plays when has changed (piece4.py and the fader moves below).
# Take 3 sound (take 2's, with a softer lead, a held pad under the comb chords and a held bass under the bass tines).
# Take 2 sound. Same instruments as take 1 (plucked comb on a small box, analogue-style kit, all computed), arranged differently:
# three combs tuned a few cents apart (lead, follower, chords), low tines for the bass, five two-bar drum patterns laid out linearly.
import numpy as np, sys
import synth as S
from synth import SR, env, fade_in, fade_out, hp, lp, bp, conv, a_rms, db, kick, snare, clap, rim, hat, tom, ratchet, BODY
import piece12 as Z
BPM = 98.0; S16 = 60.0 / BPM / 4; NB = Z.NBARS; LEAD_IN = 3.3
rng = np.random.default_rng(11)
TUNING = dict(lead=+7.0, follow=-6.0, chords=-10.0, bass=-2.0)       # cents: no two combs agree, and none sits on concert pitch
RING = dict(lead=1.75, follow=1.6, chords=2.0, bass=1.5)             # seconds to -60 dB at C5
LAYER_DB = dict(lead=-3.0, follow=-7.2, chords=-13.0, bass=-5.0)     # lead 3 dB down from take 2; comb chords and bass tines now only the attack on top of the held sounds
BASS_TILT, TOP_TILT = 2.5, 1.0
WOBBLE = {(l, p): rng.normal(0, 2.0) for l in TUNING for p in range(30, 100)}
def tine(layer, p):
    f = 440.0 * 2 ** ((p - 69 + (TUNING[layer] + WOBBLE[(layer, p)]) / 100) / 12)
    if layer == 'bass':     # long weighted tines: a soft thump with real overtones, so it is heard on small speakers too
        t1 = 1.5; n = int(SR * t1 * 1.15); t = np.arange(n) / SR
        parts = [(1.0, 1.0, t1), (2.0, 0.5, t1 * 0.6), (3.0, 0.3, t1 * 0.45), (4.0, 0.12, t1 * 0.3), (5.2, 0.08, 0.2)]
    else:
        t1 = float(np.clip(RING[layer] * (523.0 / f) ** 0.4, 0.6, 2.6)); n = int(SR * t1 * 1.15); t = np.arange(n) / SR
        low = float(np.clip((392.0 - f) / 392.0, 0, 1))
        parts = [(1.0, 1.0, t1), (2.0, 0.035 + 0.22 * low, t1 * 0.45), (3.0, 0.012 + 0.10 * low, t1 * 0.3), (6.27 - 1.3 * low, 0.18, 0.28), (17.55 - 5.0 * low, 0.04, 0.08)]
    x = np.zeros(n)
    for r, a, t60 in parts:
        if f * r < 0.42 * SR: x += a * np.sin(2 * np.pi * f * r * t) * env(n, t60)
    k = int(0.004 * SR); tick = hp(np.random.default_rng(p).normal(0, 1, k * 4) * np.r_[np.hanning(2 * k)[k:], np.zeros(3 * k)], 2500)
    x[:len(tick)] += (0.03 if layer == 'bass' else 0.07) * tick / (np.abs(tick).max() + 1e-9)
    x = fade_out(fade_in(x, 1.0), 60); return 0.55 * x + 0.45 * conv(x, BODY)
_T = {}
def tine_cal(layer, p):
    if (layer, p) not in _T:
        x = tine(layer, p); _T[(layer, p)] = (x, a_rms(np.r_[x[:int(0.25 * SR)], np.zeros(SR)]), np.abs(x).max())
    return _T[(layer, p)]

# ---------- time: steady, until the spring runs down in the last bar ----------
def build_time():
    d = np.full((NB + 1) * 16 + 1, S16)
    for i in range(16): d[(NB - 1) * 16 + i] = S16 * (1 + 1.5 * (i / 15) ** 1.8)
    d[NB * 16:] = S16 * 2.6
    return LEAD_IN + np.r_[0, np.cumsum(d)]
T16 = build_time()
def tt(b, pos): g = (b - 1) * 16 + pos; i = int(g); return T16[i] + (g - i) * (T16[i + 1] - T16[i])       # b = bar number from 1

def ramp(points, x):
    xs, ys = zip(*points); return float(np.interp(x, xs, ys))
FADER = dict(   # mixer moves, in dB against bar position: parts are brought in and taken out by hand, not switched
    lead=[(1, 0), (15.5, 0), (17, -5), (25, -3), (26, 0), (62, 0), (65, -6), (73, 0), (113, 0)],
    follow=[(1, 2), (113, 2)],      # blue only solos now, lifted 2 dB as in its first solo
    chords=[(9, 0), (79, 0), (81, -9), (89, -6), (90.5, 0), (100, 0), (105, -10)],
    pedal=[(9, 0), (79.5, 0), (81, -6), (89, -3), (90, 0), (99, 0), (105, -10)],
    bass=[(25, -6), (27, 0), (79.5, 0), (81, -6), (89, -3), (90, 0), (95, 0), (97, -6)])
def box_events():
    ev = []     # (time, layer, pitch, gain_db)
    for b in range(1, NB + 1):
        for layer, bar in (('lead', Z.lead_bar(b)), ('follow', Z.follow_bar(b)), ('bass', Z.bass_bar(b))):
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
    refpk = np.median([tine_cal('lead', p)[2] * ref / tine_cal('lead', p)[1] for p in set(e[2] for e in events if e[1] == 'lead')])
    idx = {}
    for i, e in enumerate(events): idx.setdefault((e[1], e[2]), []).append(i)
    for (layer, p), ii in idx.items():
        x, lev, pk = tine_cal(layer, p)
        if layer == 'bass': g0 = refpk / pk * 1.25                       # bass tines set by size, not by the ear's curve (which would make them huge)
        else: g0 = (ref / lev) * 10 ** ((-BASS_TILT * max(0, 69 - p) - TOP_TILT * max(0, p - 81)) / 12 / 20)
        pan = {'lead': 0.28, 'follow': -0.3, 'chords': 0.0, 'bass': 0.0}[layer] + float(np.clip((p - 69) / 60.0, -0.2, 0.2)) * (layer != 'bass')
        gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        for j, i in enumerate(ii):
            t, _, _, gdb = events[i]; t += rng.normal(0, 0.0018); a = int(t * SR)
            y = x * g0 * 10 ** ((gdb + LAYER_DB[layer] + rng.normal(0, 0.35)) / 20)
            if j + 1 < len(ii):
                stop = int((events[ii[j + 1]][0] - 0.012) * SR) - a
                if 0 < stop < len(y): y = fade_out(y[:stop].copy(), 10)
            y = y[:n - a]; out[layer][a:a + len(y), 0] += gl * y; out[layer][a:a + len(y), 1] += gr * y
    return out

# ---------- held sounds: a soft pad for the chords, a round bass ----------
def pad_fc(b): return 1400.0 if (57 <= b <= 64 or 89 <= b <= 96) else 1000.0      # the pad's filter opens a little where everything plays
def pad_note(f, dur, fc0=1000.0):
    """two slightly detuned sawtooth-like tones through a low, fixed filter, slow in and slow out; left and right differ"""
    n = int((dur + 0.7) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2))
    e = np.minimum(1, t / 0.18) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.22)); e *= 1 + 0.06 * np.sin(2 * np.pi * 0.23 * t + f)
    for c, cents in ((0, +5.0), (1, -5.0)):
        fc = f * 2 ** (cents / 1200); x = np.zeros(n)
        for k in range(1, 13):
            if fc * k > 5000: break
            x += np.sin(2 * np.pi * fc * k * t + 0.7 * k * c) / k / np.sqrt(1 + (fc * k / fc0) ** 4)
        out[:, c] = x * e
    return out
def pedal_note(f, dur):
    """an organ pedal pipe: a stopped pipe (odd overtones) with a quieter open pipe an octave above it; it speaks slowly"""
    n = int((dur + 0.5) * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.22 * np.sin(2 * np.pi * 3 * f * t) + 0.07 * np.sin(2 * np.pi * 5 * f * t) + 0.32 * (np.sin(2 * np.pi * 2 * f * t + 0.5) + 0.3 * np.sin(2 * np.pi * 4 * f * t))
    e = np.minimum(1, t / 0.10) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.09)); return x * e
def bass_note(f, dur):
    n = int((dur + 0.15) * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) + 0.2 * np.sin(2 * np.pi * 3 * f * t) + 0.07 * np.sin(2 * np.pi * 4 * f * t)
    e = np.minimum(1, t / 0.012) * (0.78 + 0.22 * np.exp(-t / 0.12)) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.03))
    return x * e
def render_held(n):
    pad = np.zeros((n, 2)); bass = np.zeros((n, 2))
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
                    bass[a:a + len(y), 0] += y; bass[a:a + len(y), 1] += y
                pos += d
    return pad, bass

# ---------- the kit for take 10: three small, dry voices and three wheels of patterns ----------
# John (Dec 27): take 9's drums "lean too generic rock"; wants something more like Flim, or more minimal.
# Taken from that manner only: a kit of kick, snare and hat; light, short hits; a busy syncopated kick; a snare that is never
# on a steady backbeat; ghost-note runs; patterns that change every bar. Every pattern below is written for this piece.
_nz = np.random.default_rng(99).normal(0, 1, SR)
def kick(vel=1.0):                                   # soft and short: a thump, not a boom
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 62 + 130 * np.exp(-t / 0.012)                # starts high enough to be heard on small speakers, settles low
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.07)
    return fade_out(lp(np.tanh(1.4 * vel * x) / np.tanh(1.4), 4000), 25)
def snare(vel=1.0):                                  # small and tight; soft hits are shorter and duller, like a stick barely touching
    n = int(0.16 * SR); t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * np.cumsum(235 + 60 * np.exp(-t / 0.006)) / SR) * np.exp(-t / 0.03)
    nz = lp(hp(_nz[1000:1000 + n], 1400), 3500 + 4000 * vel) * np.exp(-t / (0.018 + 0.04 * vel))
    x = 0.55 * tone + 0.6 * nz; return fade_out(fade_in(x / np.abs(x).max() * vel, 0.3), 15)
def hat(vel=1.0, open_=False):                       # a tick
    n = int(0.07 * SR); t = np.arange(n) / SR
    x = lp(lp(S.metal(n), 9500), 9500) * np.exp(-t / (0.006 + 0.014 * vel)); return fade_out(fade_in(x, 0.3) * vel, 10)
def shaker(vel=1.0): return np.zeros(8)
def tom(f0, vel=1.0): return np.zeros(8)
# Three wheels, one per voice, each a ring of one-bar cells (sixteenth-note steps; .5 is a thirty-second).
# The kick wheel has 6 cells, the snare wheel 5, the hat wheel 4, and each turns one cell per bar,
# so the three line up the same way only every 60 bars: the beat never settles into a loop.
KICK_WHEEL = ((0, 3, 10), (0, 6, 7, 13), (0, 5, 8, 11), (2, 3, 9, 14), (0, 7, 10, 11, 14), (0, 1, 6, 12, 15))
SNARE_WHEEL = ((6, 13), (3, 11), (5, 14), (4, 9, 15), (7, 10))
HAT_WHEEL = (((0, 2, 4, 6, 7, 8, 10, 12, 14, 15), (2, 10)), ((0, 2, 3, 4, 6, 8, 10, 11, 12, 14), (6, 14)),
             ((0, 1, 2, 4, 6, 8, 9, 10, 12, 13, 14), (4, 13)), ((0, 2, 4, 5, 6, 8, 10, 12, 13, 14, 15), (0, 8)))
#  how much of each wheel plays at each level of the layout (piece4.drum_pattern)
LEVEL = {'ticks':  dict(hat=0.5, thin=True),
         'ticks+': dict(hat=0.55, thin=True, taps=0.3),
         1: dict(hat=0.55, kick=3, taps=0.32),
         2: dict(hat=0.6, kick=9, snare=0.85, runs=1),
         3: dict(hat=0.62, kick=9, snare=0.9, runs=1, doubles=True),
         4: dict(hat=0.6, kick=2, taps=0.4, runs=1),
         5: dict(hat=0.65, kick=9, snare=0.95, runs=2, doubles=True)}
HOP_AT = (16, 32, 48, 64, 72, 88)      # bars that end with the snare tapping out the tune's hop
KEY_AT = (24, 56, 80, 104)             # bars that end with a twist of the winding key
FAR_AT = (40, 68, 96)                  # one far-off knock
def drum_events():
    ev = []; r = np.random.default_rng(21)
    def put(b, pos, v, vel): ev.append((tt(b, pos), v, float(np.clip(vel * (1 + r.normal(0, 0.08)), 0.05, 1.0))))
    for b in range(1, NB + 1):
        pid = Z.drum_pattern(b)
        if pid == 0: continue
        L = LEVEL[pid]; hop = b in HOP_AT; lim = 8 if hop else 16
        kc = KICK_WHEEL[b % 6]; sc = SNARE_WHEEL[b % 5]; hc, acc = HAT_WHEEL[b % 4]
        sn = [s for s in sc if s < lim]
        for s in hc:
            if s >= lim or (L.get('thin') and s % 2 and s not in acc): continue
            put(b, s, 'ch', L['hat'] * (1.0 if s in acc else 0.55 if s % 2 == 0 else 0.4))
            if L.get('doubles') and s in acc: put(b, s + 0.5, 'ch', L['hat'] * 0.35)                 # a flick after each accent
        for i, s in enumerate(kc[:L.get('kick', 0)]):
            if s < lim and s not in sn: put(b, s, 'kick', 0.9 if i == 0 else 0.6)
        if 'snare' in L:
            for i, s in enumerate(sn): put(b, s, 'snare', L['snare'] * (1.0 if i == 0 else 0.7))
        if 'taps' in L:
            for s in sn: put(b, s, 'snare', L['taps'])
        for i in range(L.get('runs', 0)):                                                            # ghost runs: three quick, quiet taps climbing into a snare note
            if i < len(sn) and (b + i) % 2 == 0 and sn[i] >= 2:
                for k, v in enumerate((0.16, 0.2, 0.26)): put(b, sn[i] - 1.5 + 0.5 * k, 'snare', v)
        if hop:
            for s, a in ((8, 0.55), (10, 0.35), (11, 0.45), (12, 0.6), (14, 0.8)): put(b, s, 'snare', a)
            put(b, 8, 'kick', 0.7); put(b, 12, 'ch', 0.4); put(b, 14, 'ch', 0.5)
        if b in FAR_AT: put(b, 12, 'far', 1.0)
    return sorted(ev)
def render_drums(events, n):
    V = {'kick': kick, 'snare': snare, 'clap': clap, 'rim': rim, 'ch': lambda v: hat(v), 'oh': lambda v: hat(v, True),
         't1': lambda v: tom(85, v), 't2': lambda v: tom(120, v), 't3': lambda v: tom(165, v), 'far': lambda v: S.tom(70, v), 'sh': shaker}
    PAN = {'kick': 0, 'snare': 0.05, 'clap': -0.1, 'rim': 0.25, 'ch': 0.2, 'oh': 0.2, 't1': -0.3, 't2': 0.0, 't3': 0.3, 'far': -0.4, 'sh': -0.25}
    GROUP = {'kick': 'kick', 'snare': 'snare', 'clap': 'snare', 'rim': 'snare', 'ch': 'hats', 'oh': 'hats', 't1': 'toms', 't2': 'toms', 't3': 'toms', 'far': 'far', 'sh': 'hats'}
    out = {g: np.zeros((n, 2)) for g in ('kick', 'snare', 'hats', 'toms', 'far')}; cache = {}
    hat_times = np.array(sorted(t for t, v, _ in events if v in ('ch', 'oh')))
    for t, v, vel in events:
        key = (v, round(vel * 20) / 20)
        if key not in cache: cache[key] = V[v](key[1])
        y = cache[key]; a = int(t * SR)
        if v == 'oh':
            j = np.searchsorted(hat_times, t + 1e-4)
            if j < len(hat_times) and int((hat_times[j] - t) * SR) < len(y): y = fade_out(y[:int((hat_times[j] - t) * SR)].copy(), 8)
        y = y[:n - a]; p = PAN[v]; gl, gr = np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)
        out[GROUP[v]][a:a + len(y), 0] += gl * y; out[GROUP[v]][a:a + len(y), 1] += gr * y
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
    pad, sbass = render_held(n)
    stems = dict(wind=wind, pad=pad, pedal=sbass, **box, **dr)
    np.savez('stems12.npz', **{k: v.astype(np.float32) for k, v in stems.items()})
    L = list(TUNING); np.save('box_events12.npy', np.array([(t, L.index(l), p, g) for t, l, p, g in ev]))
    np.save('bar_times12.npy', np.array([tt(b, 0) for b in range(1, NB + 2)]))
    print('rendered %.1f s; %d comb notes, %d drum hits; bar 1 at %.2f s, last chord at %.2f s' % (n / SR, len(ev), len(dev), tt(1, 0), tt(NB + 1, 0)))
    for k, v in stems.items(): print('  %-6s peak %6.1f dB  rms %6.1f dB' % (k, db(np.abs(v).max()), db(np.sqrt((v ** 2).mean()))))
