# Turns the notes and drum patterns of the song file into one sound file per part, using the sounds in instruments/.
import multiprocessing, multiprocessing.connection, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from . import kept
from .notation import Swell
from .song import BOWED, BUILD, SINGERS, SONG
from .dsp import SR, a_rms, at_once, conv, cores, crew, db, fade_out, free_memory, wander
from .groove import drum_events
from .guitars import ACOUSTIC, amp, astray, fingers, grit, string
from .instruments.bass import bass_amp, bass_note, clean_amp, fingered_bass, picked_bass, sine_bass
from .instruments.bells import SOUNDS_UP, TUNING, bell_level, bell_take, kalimba_note, rng
from .instruments.bowed import FS, OPEN, body, cut, hush_all, line, stroke, strokes
from .instruments.cloud import breath, cloud_note
from .instruments.cymbals import bloom_crash, crash, foot, hat, jazz_ride, live_crash, open_hat, ride, wash_crash
from .instruments.bigkit import drum as big, tight_snare
from .instruments.drums import JAZZ_TOMS, clap, deep_kick, drum_high, drum_low, drum_slap, jazz_kick, jazz_snare, knock, live_kick, live_snare, rim, round_kick, shaker, snare, soft_kick, tom_high, tom_low, tom_mid
from .instruments.keys import keys_note, stab_note
from .instruments.noises import air_bed, air_waves, amp_hum, crackle, feedback_note, hiss
from .instruments.organ import organ_note, pedal_note
from .instruments.piano import board, piano_body, piano_note, thud, zone
from .instruments.voice import sing
from .instruments.flute import flute_phrase
from .instruments.winds_strings import glow_note, pad_note, strings_note
BPM = SONG.tempo; S16 = 60.0 / BPM / 4; NB = SONG.bars; BAR = SONG.bar; LEAD_IN = SONG.lead_in      # BAR: sixteenths in one; LEAD_IN: seconds before bar 1
PART = dict(lead='glock1', follow='glock2', chords='glock-chords')      # the bells' names in here, and in the song file
LAYER_DB = dict(lead=-3.0, follow=-7.2, chords=-13.0)              # the bell chords are only the attack on top of the organ
def lean(vel, w): return vel if w == 1 else min(vel * w, max(vel, 1.0))      # a note's own strength from the song file; no harder than the instrument goes
BASS_TILT, TOP_TILT = 2.5, 1.0                                     # dB per octave softer below A4 and above A5

# ---------- time: steady, shuffled if the song says so, and slowing down in the last bar if it says so ----------
def shuffle(g):
    """sixteenths from the start of bar 1, as written -> as played. swing is where the second of each pair falls: 0.5 is straight"""
    i, u = divmod(g / 2, 1); return 2 * (i + (u * 2 * SONG.swing if u < 0.5 else SONG.swing + (u - 0.5) * 2 * (1 - SONG.swing)))
def build_time():
    d = np.full((NB + 4) * BAR + 1, S16); last, after = SONG.slow_down or (1.0, 1.0)
    for i in range(BAR): d[(NB - 1) * BAR + i] = S16 * (1 + (last - 1) * (i / (BAR - 1)) ** 1.8)
    d[NB * BAR:] = S16 * after
    if SONG.tempos: d *= BPM / np.interp(1 + (np.arange(len(d)) + 0.5) / BAR, *zip(*SONG.tempos))
    for bar, seconds in SONG.pauses: d[max(0, int(round((bar - 1) * BAR)) - 1)] += seconds          # the sixteenth before it waits, and whatever sounds is held
    return LEAD_IN + np.r_[0, np.cumsum(d)]
T16 = build_time() if SONG.slow_down or SONG.tempos or SONG.pauses else None
def tg(g):
    """seconds at g sixteenths from the start of bar 1"""
    g = shuffle(g)
    if T16 is None: return LEAD_IN + S16 * g
    i = int(g); return T16[i] + (g - i) * (T16[i + 1] - T16[i])
def tt(b, pos): return tg((b - 1) * BAR + pos)                                # b = bar number from 1

def ramp(points, x):
    xs, ys = zip(*points); return float(np.interp(x, xs, ys))
def fader(part, x): return ramp(SONG.moves.get(part, [(1, 0)]), x)      # dB at bar position x: parts are brought in and taken out by hand, not switched
def written(part): return [(1, 0)] if SONG.by_loudness else SONG.moves.get(part, [(1, 0)])      # with [levels loudness] the mixing desk moves the faders, after it has measured each part
GRID = np.arange(1, NB + 1.01, 1 / BAR if SONG.tempos or SONG.pauses else 1)      # where the clock is read to turn seconds back into bars
def played(part, x): return ramp(written(part), x)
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
            for (p, d), w in zip(bar, SONG.strengths(PART[layer], b)):
                if p is not None:
                    acc = 0.7 if pos % 4 == 0 else (0.0 if pos % 2 == 0 else -0.8)
                    ev.append((tt(b, pos), layer, p + SOUNDS_UP, acc + (17 * np.log10(w) if w != 1 else 0) + played(PART[layer], b + pos / BAR), lean(0.9 if pos % 4 == 0 else 0.6 if pos % 2 == 0 else 0.35, w)))
                pos += d
        for pos, g in ((0, 0.0), (10, -4.0)):          # the chord struck twice a bar, its notes one after another
            for k, p in enumerate(SONG.chord('glock-chords', b) or ()): ev.append((tt(b, pos) + 0.024 * k, 'chords', p + SOUNDS_UP, g + played('glock-chords', b + pos / BAR), 0.35))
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
            g = 10 ** (played('organ', b + 0.5) / 20); a = int((tt(b, 0) - EARLY) * SR); dur = tt(b + 1, 0) - tt(b, 0) - 0.05
            pd = SONG.line('pedal', b)
            low = pd[0][0] if pd and pd[0][0] is not None else SONG.held('pedal', b)
            for p in ch + ([low + 12] if low is not None else []):          # with the pedal, the chord also gets its root an octave above the pedal note
                y = organ_note(p, dur, TUNING['chords'], bright('organ', b), b) * g * (0.6 if p not in ch else 1.0); y = y[:n - a]; organ[a:a + len(y)] += y
        bb = SONG.line('pedal', b)
        if bb:
            pos = 0
            for (p, d), w in zip(bb, SONG.strengths('pedal', b)):
                if p is not None:
                    a = int((tt(b, pos) - EARLY) * SR); dur = tt(b, pos + d) - tt(b, pos) - 0.03
                    y = pedal_note(p, dur + 0.03, TUNING['chords'], BAR * b + pos) * w * 10 ** (played('pedal', b + pos / BAR) / 20); y = y[:n - a]
                    pedal[a:a + len(y), 0] += y; pedal[a:a + len(y), 1] += y
                pos += d
    return organ, pedal

def render_drums(events, n):
    """events: (sixteenths, voice, strength)"""
    cymbal = {'soft': crash, 'live': live_crash, 'wash': wash_crash, 'wash-small': lambda vel, r: wash_crash(vel, r, 'wash-small'), 'bloom': lambda vel, r: bloom_crash(vel, r, 'big', SONG.ring), 'bloom-thin': lambda vel, r: bloom_crash(vel, r, 'thin', SONG.ring)}[SONG.sound.get('crash', 'soft')]
    V = {'kick': {'soft': soft_kick, 'deep': deep_kick, 'round': round_kick, 'live': live_kick, 'jazz': jazz_kick, 'big': big('kick')}[SONG.sound.get('kick', 'deep')], 'snare': {'small': snare, 'live': live_snare, 'jazz': jazz_snare, 'big': big('snare'), 'tight': tight_snare}[SONG.sound.get('snare', 'small')], 'clap': clap, 'ch': hat, 'oh': open_hat, 'crash': cymbal, 'swell': cymbal, 'far': knock, 'drum-low': drum_low, 'drum-high': drum_high, 'drum-slap': drum_slap, 'shaker': shaker, 'tom-high': tom_high, 'tom-mid': tom_mid, 'tom-low': tom_low, 'ride': {'rock': ride, 'jazz': jazz_ride}[SONG.sound.get('ride', 'rock')], 'foot': foot, 'rim': rim} | ({'jazz': JAZZ_TOMS, 'big': {k: big(k) for k in ('tom-high', 'tom-mid', 'tom-low')}}.get(SONG.sound.get('toms'), {}))
    PAN = {'kick': 0, 'snare': 0.05, 'clap': -0.05, 'ch': 0.25, 'oh': -0.15, 'crash': 0.1, 'swell': -0.1, 'far': -0.4, 'drum-low': -0.35, 'drum-high': -0.2, 'drum-slap': -0.28, 'shaker': 0.35, 'tom-high': -0.35, 'tom-mid': 0.0, 'tom-low': 0.4, 'ride': 0.45, 'foot': -0.3, 'rim': 0.05} | SONG.pan; STEM = {'kick': 'kick', 'snare': 'snare', 'clap': 'clap', 'ch': 'hats', 'oh': 'openhat', 'crash': 'cymbal', 'swell': 'cymbal', 'far': 'far', 'drum-low': 'hands', 'drum-high': 'hands', 'drum-slap': 'hands', 'shaker': 'shaker', 'tom-high': 'toms', 'tom-mid': 'toms', 'tom-low': 'toms', 'ride': 'ride', 'foot': 'foot', 'rim': 'snare'}
    out = {g: np.zeros((n, 2)) for g in STEM.values()}
    def strike(i): _, v, vel = events[i]; return V[v](vel, np.random.default_rng([41, i]))          # each hit has its own random numbers, so they can be made side by side
    loose = SONG.drum_timing; lean = SONG.drums_lean; late = SONG.drums_late; every = 8; pull = np.random.default_rng(45).normal(0, 1.2 * lean, int(BAR * NB / every) + 3)          # the whole kit pushes and pulls together: a new target every half bar or so
    def drift(g): k = g / every; j = int(k); u = k - j; u = u * u * (3 - 2 * u); return pull[j] * (1 - u) + pull[j + 1] * u
    sounds = (y for i in range(0, len(events), 64) for y in at_once(strike, range(i, min(i + 64, len(events)))))
    for (i, (g, v, vel)), y in zip(enumerate(events), sounds):
        a = int((tg(g) + (np.random.default_rng([42, i]).normal(0, loose) if loose and g else 0)) * SR)
        if g and (lean or v in late): a = max(0, a + int((drift(g) + late.get(v, 0.0)) * SR))
        if v == 'swell': y = y[::-1]; a -= len(y)
        y = y[:n - a]; gl, gr = np.cos((PAN[v] + 1) * np.pi / 4), np.sin((PAN[v] + 1) * np.pi / 4)
        left, right = (y, y) if y.ndim == 1 else (y[:, 0], y[:, 1]); out[STEM[v]][a:a + len(y), 0] += gl * left; out[STEM[v]][a:a + len(y), 1] += gr * right
    return out

# ---------- bass, and the pump that makes room for the kick ----------
def pump(n, events, depth_db, back=0.20):
    """a gain that dips by depth_db at each kick and has recovered after back seconds"""
    g = np.zeros(n); k = int(back * SR); u = np.arange(k) / k; shape = -depth_db * (1 - u * u * (3 - 2 * u)); rise = int(0.004 * SR); shape[:rise] *= np.linspace(0, 1, rise)
    for s, v, _ in events:
        if v == 'kick': a = int(tg(s) * SR); m = min(k, n - a); g[a:a + m] = np.minimum(g[a:a + m], shape[:m])
    return 10 ** (g / 20)
def render_bass(n):
    fingers = SONG.sound.get('bass') == 'fingered'; pickup, tone = SONG.pickup, SONG.bass_tone; out = np.zeros(n); play = {'warm': bass_note, 'sine': sine_bass, 'picked': picked_bass, 'fingered': lambda *a: fingered_bass(*a, pickup, tone)}[SONG.sound.get('bass', 'warm')]
    for b in range(1, NB + 1):
        pos = 0
        for (p, d), w in zip(SONG.line('bass', b) or (), SONG.strengths('bass', b) if SONG.line('bass', b) else ()):
            if p is not None:
                r = np.random.default_rng([43, b, pos]); a = int(tt(b, pos) * SR); y = play(p, (tt(b, pos + d) - tt(b, pos)) * 0.88, (1.0 if d > 1 else 0.85) * min(w, 1.25), r)[:n - a]; out[a:a + len(y)] += y * (1.0 if fingers else 10 ** (played('bass', b) / 20))
            pos += d
    for t, p, o in ending('bass'): y = play(p, o['length'], o['hard'], np.random.default_rng(44)) * o['gain']; y *= np.exp(-np.arange(len(y)) / SR / 1.6); a = int(t * SR); y = y[:n - a]; out[a:a + len(y)] += y
    if fingers: out = (bass_amp(out, by_bar(SONG.amp.get('bass', [(1, 4.0)]), n)) if SONG.bass_amp == 'tube' else clean_amp(out)) * 10 ** (by_bar(written('bass'), n) / 20)          # the fader comes after the amp
    return np.stack([out, out], 1)

# ---------- Rhodes and stabs ----------
def render_keys(n):
    out = np.zeros(n); struck = np.zeros(n) if SONG.by_loudness else out; level = {}          # struck: the chords, kept apart from the tune if each has a level of its own
    for b in range(1, NB + 1):
        pos = 0
        for (p, d), w in zip(SONG.line('rhodes', b) or (), SONG.strengths('rhodes', b) if SONG.line('rhodes', b) else ()):
            if p is not None:
                r = np.random.default_rng([47, b, pos]); vel = (0.75 if pos % 4 == 0 else 0.62 if pos % 2 == 0 else 0.5) * r.uniform(0.9, 1.1); vel = lean(vel, w)
                if p not in level: level[p] = a_rms(np.r_[keys_note(p, 0.25, 0.65, np.random.default_rng(0))[:int(0.25 * SR)], np.zeros(SR)])      # so the tune is even from note to note
                y = keys_note(p, (tt(b, pos + d) - tt(b, pos)) * 0.97, vel, r) / level[p] * 0.1 * 10 ** (played('rhodes', b + pos / BAR) / 20); a = int((tt(b, pos) + r.normal(0, 0.002)) * SR); y = y[:n - a]; out[a:a + len(y)] += y
            pos += d
    for b in range(1, NB + 1):          # chords: rolled a little, softer than the tune
        chord, rhythm, strength = SONG.stabs(b, 'rhodes-chords') or ((), (), 1.0)
        for pos, d in rhythm:
            for i, p in enumerate(chord):
                r = np.random.default_rng([49, b, pos, p]); y = keys_note(p, tt(b, pos + d) - tt(b, pos), 0.5 * strength * r.uniform(0.9, 1.1), r) * 0.45 * 10 ** (played('rhodes-chords', b + pos / BAR) / 20)
                a = int((tt(b, pos) + 0.012 * i + r.uniform(0, 0.004)) * SR); y = y[:n - a]; struck[a:a + len(y)] += y
    for t, p, o in ending('rhodes'): y = keys_note(p, o['length'], o['hard'], np.random.default_rng([48, p])) * o['gain']; a = int(t * SR); y = y[:n - a]; out[a:a + len(y)] += y
    sway = 0.16 * np.sin(2 * np.pi / (4 * S16) * np.arange(n) / SR)      # the gentle left-right tremolo of a stage piano, in time: once a beat
    stage = lambda x: np.stack([x * np.sqrt((1 + sway) / 2), x * np.sqrt((1 - sway) / 2)], 1); return dict(keys=stage(out), keychords=stage(struck)) if SONG.by_loudness else stage(out)
def lifted(g):
    """sixteenths from the start of bar 1 -> where the sustain pedal next comes up, or None if it isn't down"""
    for a, z, every in SONG.sustain:
        a, z = (a - 1) * BAR, z * BAR
        if a <= g < z: return min(z, a + (int(g - a) // every + 1) * every)
def comes_up(g):
    """when the pedal comes up at sixteenth g, in seconds: never, if the song lets its last chord ring"""
    return tg(g) + (60.0 if SONG.rings and g == NB * BAR else 0.0)
def pianist():
    """what two hands add to the written strengths and times, from the key data of 134 performances (MAESTRO, calm and livelier pieces). There the strength swells by about 0.05 within a gesture of a few seconds and as much again over a phrase,
    a tune gets louder as it climbs and differs by 0.04 from note to note, notes stray 10 to 20 ms from an even beat, and the top of a chord lands 13 ms before the rest of it. Without this a listener heard a machine.
    -> touch(part, sixteenths from the start, pitch): what to add to the strength, and a function for how late the key goes down: of None for the whole chord, of True for a note under the tune"""
    r = np.random.default_rng(89); both = np.zeros(NB * BAR + 1); own = {k: np.zeros(NB * BAR + 1) for k in ('piano', 'piano-left')}; at = np.arange(NB * BAR + 1)
    def swells(out, bars, depth):
        for a in range(0, NB * BAR, bars * BAR): x = (at[a:a + bars * BAR] - a) / (bars * BAR); top = r.uniform(0.35, 0.75); out[a:a + bars * BAR] += depth * r.uniform(0.5, 1.5) * (np.where(x < top, np.sin(np.pi / 2 * x / top), np.cos(np.pi / 2 * (x - top) / (1 - top))) - 0.64)
    short = max(1, round(3.0 / (BAR * S16))); swells(both, 4 * short, 0.15); swells(both, short, 0.08)
    for line in own.values(): swells(line, short, 0.11)
    drift = 0.7 * astray(NB * BAR + 1, S16); tunes = {k: {} for k in own}
    for k in own:          # the pitch of each note against those around it
        line = []
        for b in range(1, NB + 1):
            pos = 0
            for p, d in SONG.line(k, b) or ():
                if p is not None: line.append(((b - 1) * BAR + pos, p))
                pos += d
        for i, (g, p) in enumerate(line): near = [q for h, q in line[max(0, i - 3):i + 4] if abs(h - g) <= 2 * BAR]; tunes[k][g] = p - sum(near) / len(near)
    def touch(part, g, p):
        i = min(int(g), NB * BAR); mine = np.random.default_rng([97, len(part), int(g * 48)]); lean = both[i] + own[part][i] + mine.normal(0, 0.028) + (0.0064 * float(np.clip(tunes[part].get(g, 0.0), -9, 9)) if part == 'piano' else 0.0)
        def late(under): return drift[i] + mine.normal(0, 0.004) if under is None else 0.0 if not under else mine.uniform(0.003, 0.023) if part == 'piano' else mine.uniform(-0.006, 0.008)
        return lean, late
    return touch
def render_piano(n):
    """both hands on one piano. A key that is still sounding when it is struck again starts afresh, and the pedal holds everything until it comes up"""
    keys = {}; touch = pianist() if 'piano' in SONG.touch else None
    for part in ('piano-left', 'piano'):
        for b in range(1, NB + 1):
            pos = 0; bar = SONG.line(part, b)
            for (p, d), w, (chord, crushed) in zip(bar or (), SONG.strengths(part, b) if bar else (), SONG.hand(part, b) if bar else ()):
                if p is not None:
                    r = np.random.default_rng([149, len(part), b, pos]); g = (b - 1) * BAR + pos; start = tg(g) + SONG.late + r.normal(0, 0.0035); up = lifted(g); end = max(tg(g + d) - 0.012, comes_up(up) if up else 0); force = 10 ** (played('piano', b + pos / BAR) / 20)
                    lean, late = touch(part, g, p) if touch else (0.0, None); start += late(None) if late else 0.0
                    for i, q in enumerate((*chord, p)): keys.setdefault(q, []).append((start + (late(q != p) if late else i * r.uniform(0.001, 0.005)), end, float(np.clip(0.62 * w * r.uniform(0.93, 1.07) * (0.84 if chord and q != p else 1.0) + lean, 0.05, 1.0)), force, r))
                    for i, q in enumerate(crushed): at = start - 0.052 * (len(crushed) - i); keys.setdefault(q, []).append((max(0.0, at), at + 0.075, min(1.0, 0.45 * w), force, r))
                pos += d
    if not keys: return np.zeros((n, 2))
    probes = {p: thud(p, 0.4, np.random.default_rng(0)) for p in keys}; todo = []
    for p, struck in sorted(keys.items()):          # the random numbers first, in order
        struck.sort(key=lambda e: e[0]); notes = []
        for (start, end, vel, force, r), after in zip(struck, struck[1:] + [(1e9,)]): long = max(0.05, min(end, after[0]) - start); notes.append((start, long, vel, force, thud(p, long, r)))
        todo.append((p, notes))
    wood = board()
    def play(job):
        p, notes = job; where = zone(p); probe = piano_note(p, 0.4, 0.62, probes[p])[:int(0.4 * SR)]; probe = sum(w * conv(np.r_[probe, np.zeros(SR // 2)], b.mean(0)) for w, b in zip(where, wood) if w)
        level = a_rms(probe) ** 0.75          # evened out most of the way: a real piano's bass and top are not as loud as its middle
        return [(int(start * SR), 0.05 / level * force * piano_note(p, long, vel, noise)[:max(0, n - int(start * SR))]) for start, long, vel, force, noise in notes]
    dry = np.zeros((n, len(zone(60))))
    for i in range(0, len(todo), 16):          # sixteen keys at a time, added up in order
        for (p, _), played_notes in zip(todo[i:i + 16], at_once(play, todo[i:i + 16])):
            for a, y in played_notes: dry[a:a + len(y)] += y[:, None] * zone(p)
    downs = []; g = 0
    while g < NB * BAR:
        up = lifted(g)
        if up: downs.append((int(tg(g) * SR), int(comes_up(up) * SR)))
        g = up or g + 1
    return piano_body(dry, downs)
def render_stabs(n):
    out = np.zeros((n, 2))
    for b in range(1, NB + 1):
        chord, rhythm, strength = SONG.stabs(b) or ((), (), 1.0); g = 10 ** (played('stabs', b + 0.5) / 20) * strength
        for pos, d in rhythm:
            for p in chord:
                y = stab_note(p, (tt(b, pos + d) - tt(b, pos)) * 0.8, bright('stabs', b), np.random.default_rng([53, b, pos, p])); a = int(tt(b, pos) * SR); y = y[:n - a]; out[a:a + len(y)] += y * g * (1.0 if d > 1 else 0.75)
    return out

# ---------- kalimba, flute, pad and air ----------
def render_line(part, n, play, pan, jitter):
    """a tune on an instrument whose notes are evened out in loudness. play(pitch, seconds, strength, generator) -> mono"""
    out = np.zeros(n); level = {}
    for b in range(1, NB + 1):
        pos = 0
        for (p, d), w in zip(SONG.line(part, b) or (), SONG.strengths(part, b) if SONG.line(part, b) else ()):
            if p is not None:
                r = np.random.default_rng([sum(map(ord, part)), b, pos]); vel = (0.75 if pos % 4 == 0 else 0.65 if pos % 2 == 0 else 0.55) * r.uniform(0.88, 1.12); vel = lean(vel, w)
                if p not in level: level[p] = a_rms(np.r_[play(p, 0.4, 0.65, np.random.default_rng(0))[:int(0.4 * SR)], np.zeros(SR)])
                y = play(p, tt(b, pos + d) - tt(b, pos), vel, r) / level[p] * 0.1 * 10 ** (played(part, b + pos / BAR) / 20); a = int((tt(b, pos) + r.uniform(0, jitter)) * SR); y = y[:n - a]; out[a:a + len(y)] += y
            pos += d
    for t, p, o in ending(part):
        even = a_rms(np.r_[play(p, 0.4, 0.65, np.random.default_rng(0))[:int(0.4 * SR)], np.zeros(SR)]); y = play(p, o['length'], o['hard'], np.random.default_rng([50, p])) / even * 0.1 * o['gain']; a = int(t * SR); y = y[:n - a]; out[a:a + len(y)] += y
    return np.stack([out * np.cos((pan + 1) * np.pi / 4), out * np.sin((pan + 1) * np.pi / 4)], 1)
def render_flute(n):
    """the flute's notes, gathered into breaths: a rest ends one. [moves] also makes the tone brighter or duller, because a player who gets louder blows harder"""
    notes = []; out = np.zeros(n); pan = -0.12; points = SONG.moves.get('flute', [(1, 0)])
    for b in range(1, NB + 1):
        pos = 0
        for (p, d), w in zip(SONG.line('flute', b) or (), SONG.strengths('flute', b) if SONG.line('flute', b) else ()):
            if p is not None: notes.append((tt(b, pos), tt(b, pos + d), float(p), 0.9 * (min(float(w), 1.3) if w != 1 else 1.06 if pos % 4 == 0 else 1.0 if pos % 2 == 0 else 0.94), b + pos / BAR, d))
            pos += d
    if not notes: return np.zeros((n, 2))
    usual = np.average([ramp(points, x + 0.5 * d / BAR) for *_, x, d in notes], weights=[d for *_, d in notes]); bars = [tg((k - 1) * BAR) for k in GRID]
    def colour(t): return 0.04 * (np.interp(np.interp(t, bars, GRID), *zip(*points)) - usual)
    shaking = (lambda t, v=SONG.vibrato['flute']: np.interp(np.interp(t, bars, GRID), *zip(*v))) if 'flute' in SONG.vibrato else None
    phrases = []
    for q in notes:
        if phrases and q[0] - phrases[-1][-1][1] < 0.1: phrases[-1].append(q)
        else: phrases.append([q])
    for some in phrases: at, y = flute_phrase([q[:4] for q in some], colour, int(round(some[0][4] * BAR * 4)), shaking); a = int(at * SR); y = y[:n - a]; out[a:a + len(y)] += y
    out *= 10 ** (by_bar(written('flute'), n) / 20)
    for t, p, o in ending('flute'): at, y = flute_phrase([(t, t + o['length'], float(p), 0.9 * o['hard'] * o['gain'])], lambda t: 0.0, p, shaking); a = int(at * SR); y = y[:n - a]; out[a:a + len(y)] += y
    return np.stack([out * np.cos((pan + 1) * np.pi / 4), out * np.sin((pan + 1) * np.pi / 4)], 1)
BOW = dict(violin1=('violin', -0.22), violin2=('violin', 0.22), violin3=('violin', -0.6), violin4=('violin', 0.6), viola=('viola', 0.4), cello=('cello', -0.1))          # which instrument, and where it sits
QUICK, SHAKE, BOWFUL, LEAP = 0.35, 0.075, 5.0, 3          # seconds: a note shorter than QUICK gets a short stroke if it has a bow to itself; SHAKE is one note of a trill; a slurred step of LEAP semitones or more is played on two strings
def one_way(ws, long):
    """the strengths of the notes in one stroke -> the strength of the stroke: that of its first note, or if any of them swells, the way through all of them"""
    if not any(isinstance(w, Swell) for w in ws): return ws[0]
    ends = np.cumsum([0, *long]) / sum(long); x, y = zip(*[(a + (b - a) * i / (len(q) - 1), v) for w, a, b in zip(ws, ends, ends[1:]) for q in [getattr(w, 'points', (w, w))] for i, v in enumerate(q)])
    return Swell(np.interp(np.linspace(0, 1, 65), x, y).tolist()) if len(ws) > 1 else ws[0]
def bow_strokes(part):
    """the notes of a part, gathered into movements of the bow -> [(where: sixteenths from bar 1, [(pitch, sixteenths, the notes of its trill)], strength, hard)]"""
    out = []
    for b in range(1, NB + 1):
        pos = 0; bar = SONG.line(part, b)
        for (p, d), w, (joined, hard, shake), (under, _) in zip(bar or (), *((SONG.strengths(part, b), SONG.bowing(part, b), SONG.hand(part, b)) if bar else ((), (), ()))):
            if p is not None and joined and out and abs(out[-1][0] + sum(x for _, x, _ in out[-1][1]) - (b - 1) * BAR - pos) < 0.01: out[-1][1].append((p, d, shake)); out[-1][2].append(w)          # a part can also begin in the middle of a slur
            elif p is not None and under and part in ('bowed-guitar', 'bowed-guitar-low'): out += [((b - 1) * BAR + pos, [(q, d, None)], [w], hard) for q in (*under, p)]          # its strings ring together
            elif p is not None and under: out += [((b - 1) * BAR + pos + i, [(q, 1, None)], [w], hard and i == 0) for i, q in enumerate(broken((*under, p), d))]
            elif p is not None: out.append(((b - 1) * BAR + pos, [(p, d, shake)], [w], hard))
            pos += d
    again = []          # a bow is only so long: a note held longer than BOWFUL is played with several
    for g, notes, ws, hard in out:
        w = one_way(ws, [d for _, d, _ in notes]); p, d, shake = notes[0]; k = max(1, int(np.ceil((tg(g + d) - tg(g)) / BOWFUL))) if len(notes) == 1 and shake is None else 1
        again += [(g + d * i / k, [(p, d / k, None)], w.part(i / k, (i + 1) / k) if isinstance(w, Swell) else w, hard and i == 0) for i in range(k)] if k > 1 else [(g, notes, w, hard)]
    return again
def bowed_phrases(part):
    """the strokes of bow_strokes(), gathered up to the next rest"""
    out = []; free = -1
    for g, notes, w, hard in bow_strokes(part):
        if abs(g - free) > 0.01: out.append([])
        out[-1].append((g, notes, w)); free = g + sum(d for _, d, _ in notes)
    return out
def few_strokes(ids): return strokes([SOLO[i] for i in ids], 96, 6)
def solo_strokes(todo, hands=3):
    """strokes() for the long pieces of a solo, in a few processes, each with pieces of like length"""
    global SOLO; SOLO = todo          # the processes find it there, being copies of this one; sent to them, it would be in memory several times over
    order = sorted(range(len(todo)), key=lambda i: -len(todo[i]['press'])); shares = [order[k::hands] for k in range(hands) if order[k::hands]]; out = [None] * len(todo)
    with ProcessPoolExecutor(hands, multiprocessing.get_context('fork')) as pool:
        for ids, got in zip(shares, pool.map(few_strokes, shares)):
            for i, y in zip(ids, got): out[i] = y
    return out
def shaken(part, g):
    """how much vibrato a bowed part has at sixteenth g; a solo cello keeps it for the whole phrase"""
    return ramp(SONG.vibrato[part], 1 + g / BAR) if part in SONG.vibrato else 1.0
def render_solo(part, n):
    """a bowed part with `sound solo`: one player who carries the sound through each phrase"""
    todo = []; shelf = kept.Shelf(BUILD)
    for some in bowed_phrases(part):
        tops = [np.mean([p for p, *_ in notes]) for _, notes, _ in some]; bows = []
        for (g, notes, w), q in zip(some, tops):
            at = g; own = []
            for p, d, shake in notes: long = tg(at + d) - tg(at); own += trill(p, shake, long) if shake else [(int(p), long)]; at += d
            bows.append((own, w.rel() if isinstance(w, Swell) else None, float(np.clip(0.55 + 0.9 * (w - 0.9) + 0.02 * np.clip(q - np.mean(tops), -6, 6) + played(part, 1 + g / BAR) / 31, 0.12, 0.92))))
        r = np.random.default_rng([191, sum(map(ord, part)), int(round(16 * some[0][0]))]); start = tg(some[0][0]); todo += [(max(0.0, start - 0.03 + x), s | {k: shelf.put(s[k]) for k in ('hz', 'speed', 'press', 'dull', 'fade')}) for x, s in cut(line(bows, r, 'solo-' + BOW[part][0], hoarse=SONG.hoarse, vibrato=shaken(part, some[0][0])))]          # a little early: the string takes a moment to speak
    dry = np.zeros(n)
    for (t, _), y in zip(todo, solo_strokes([s for _, s in todo])): a = int(t * SR); y = y[:n - a]; dry[a:a + len(y)] += y
    pan = BOW[part][1]; return body(dry, None, 'solo-' + BOW[part][0], SONG.edge.get(part, 0.0)) * [np.cos((pan + 1) * np.pi / 4) * np.sqrt(2), np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)]
def broken(chord, d):
    """a chord on a bowed instrument, whose bow reaches two strings at the most: broken into sixteenths, up from the lowest note and down again, as soloists did -> d notes"""
    if d < len(chord): return ((chord[0],) if d > 1 else ()) + chord[len(chord) - max(1, d - 1):]
    wave = chord + chord[-2:0:-1]; return [wave[i % len(wave)] for i in range(d)]
def trill(p, shake, seconds):
    """begins on the upper note, as was the custom, and comes to rest on the written one, or closes with a turn through the lower one"""
    upper, *lower = shake
    if lower: turn = min(0.125 * seconds, 0.11); return trill(p, (upper,), seconds - 2 * turn) + [(lower[0], turn), (p, turn)]
    turns = max(1, int(0.8 * seconds / SHAKE / 2)); one = min(SHAKE, seconds / 2 / turns); return [(upper, one), (p, one)] * (turns - 1) + [(upper, one), (p, seconds - (2 * turns - 1) * one)]
def render_bowed(part, n):
    if SONG.sound.get(part) == 'solo': return render_solo(part, n)
    out = np.zeros((n, 2)); who, pan = BOW[part]; plan = bow_strokes(part)
    if not plan: return out
    tops = [np.mean([p for p, *_ in notes]) for _, notes, *_ in plan]; near = [np.mean([q for (h, *_), q in zip(plan, tops) if abs(h - g) <= 32]) for g, *_ in plan]          # the phrase leans towards its high notes, and notes off the beat are lighter
    lean = [(1 + 0.022 * np.clip(q - m, -5, 5)) * (1 if g % 4 == 0 else 0.78 if g % 2 else 0.9) for (g, *_), q, m in zip(plan, tops, near)]
    for k in range(SONG.players.get(part, 1)):          # each player has a hand, an ear and a chair of their own
        shelf = kept.Shelf(BUILD); todo = []; up = False; free = -1; r = np.random.default_rng([167, sum(map(ord, part)) + ord(part[-1]) * 997, k]); off = 0.05 * r.normal() if k else 0.0; late = 0.006 * r.uniform(0, 1) if k else 0.0; mood = 0.009 * np.interp(np.arange(BAR * (NB + 1) + 1), np.arange(0, BAR * (NB + 2) + 1, BAR), np.random.default_rng([179, sum(map(ord, part)) + ord(part[-1]) * 997, k]).uniform(-1, 1, NB + 3))          # nobody is quite with the others: now a little ahead, now a little behind
        for (g, notes, w, hard), more in zip(plan, lean):
            up = False if g > free and g % BAR == 0 else not up          # down on the first beat if there is time to come back, and otherwise there and back
            one = np.random.default_rng([173, sum(map(ord, part)) + ord(part[-1]) * 997, k, int(round(16 * g))]); at = g; line = []
            for p, d, shake in notes: long = tg(at + d) - tg(at); line += [(q + off, s) for q, s in (trill(p, shake, long) if shake else [(p, long)])]; at += d
            long = tg(at) - tg(g); style = 'bite' if hard else 'short' if len(notes) == 1 and long < QUICK and notes[0][2] is None else 'sing'
            force = (0.62 if g % 4 == 0 else 0.54) * w * one.uniform(0.94, 1.06) * more * np.exp(one.normal(0, 0.07)) * 10 ** (played(part, 1 + g / BAR) / 40)
            start = tg(g) + late + mood[int(g)] + one.normal(0, 0.006); legs = [[]]; gone = 0.0; place = None          # legs: what one stroke plays on each string in turn
            for q, sec in line:
                if legs[-1] and abs(q - legs[-1][-1][0]) >= LEAP: legs.append([])
                legs[-1].append((q if k else int(q), sec))
            for i, leg in enumerate(legs):
                here = sum(sec for _, sec in leg); s = stroke(leg, float(np.clip(force, 0.08, 0.95)), up, 'sing' if len(legs) > 1 else style, one, vibrato=shaken(part, g), who=who, fingered=style != 'short', before=gone, after=long - gone - here if i < len(legs) - 1 else 0.0, way=w.rel() if isinstance(w, Swell) else None); place = s['where'] = place or s['where']; s |= {k: shelf.put(s[k]) for k in ('hz', 'speed', 'press', 'dull')}          # a quarter of an hour of bowing is 2 GB of these
                todo.append((max(0.0, start + gone), [q for q, _ in leg], s)); gone += here
            free = at
        hush_all(todo)
        for *_, s in todo: s['fade'] = shelf.put(s['fade'])
        dry = np.zeros(n); stirs = np.zeros(n)
        for (t, _, s), y in zip(todo, strokes([s for *_, s in todo], 96)):
            a = int(t * SR); y = y[:n - a]; dry[a:a + len(y)] += y
            if not s['open']: stirs[a:a + len(y)] += y          # a string doesn't answer itself
        seat = pan + 0.12 * k * (1 if pan < 0 else -1); out += body(dry, stirs, who, SONG.edge.get(part, 0.0)) * [np.cos((seat + 1) * np.pi / 4) * np.sqrt(2), np.sin((seat + 1) * np.pi / 4) * np.sqrt(2)]
    return out
def render_continuo(n):
    """a small organ that plays the bass line with chords over it"""
    out = np.zeros((n, 2))
    for b in range(1, NB + 1):
        pos = 0; bar = SONG.line('continuo', b)
        for (p, d), w, (chord, _) in zip(bar or (), *((SONG.strengths('continuo', b), SONG.hand('continuo', b)) if bar else ((), ()))):
            if p is not None:
                a = max(0, int((tt(b, pos) - EARLY) * SR)); long = tt(b, pos + d) - tt(b, pos); notes = sorted((*chord, p))
                for i, q in enumerate(notes): y = organ_note(q, long * 0.93 - 0.02, 0.0, 1500, BAR * b + pos)[:n - a] * w * (1.25 if i == 0 else 0.55) * 10 ** (played('continuo', b + pos / BAR) / 20); out[a:a + len(y)] += y
            pos += d
    return out
def render_pad(n, part='pad', play=pad_note):
    out = np.zeros((n, 2)); b = 1; glow = SONG.sound.get(part) == 'glow'
    while b <= NB:
        ch = SONG.chord(part, b); z = b + 1
        if ch:
            while z <= NB and SONG.chord(part, z) == ch: z += 1          # one long note for as long as the chord stays
            a = max(0, int((tt(b, 0) - 0.25) * SR)); dur = tt(z, 0) - tt(b, 0)
            for p in ch: y = (glow_note(p, dur, (bright(part, b), bright(part, z)), b, a / SR) if glow else play(p, dur, (bright(part, b), bright(part, z)), b))[:n - a]; bars = np.interp((a + np.arange(len(y))) / SR, [tg((k - 1) * BAR) for k in GRID], GRID); out[a:a + len(y)] += y * 10 ** (np.interp(bars, *zip(*written(part))) / 20)[:, None]
        b = z
    return out
# ---------- guitars: the strings of one player are mixed, then go through one amp together ----------
def by_bar(points, n):
    """a line of (bar, value) pairs as one value for each sample"""
    return np.interp(np.interp(np.arange(n) / SR, [tg((k - 1) * BAR) for k in GRID], GRID), *zip(*points))
def through_amp(di, part, pan, tone):
    n = len(di); kind = SONG.sound.get(part, 'lead'); drive = by_bar(SONG.amp.get(part, [(1, 6.0)]), n); y = (amp(di, drive, tone) if kind == 'lead' else grit(di, drive, tone, kind == 'fuzz')) * 10 ** (by_bar(written(part), n) / 20)
    return np.stack([y * np.cos((pan + 1) * np.pi / 4), y * np.sin((pan + 1) * np.pi / 4)], 1)
def add_note(di, t, y, stop=None, ms=6):
    """stop: when the next stroke on the string cuts it off, in seconds"""
    a = int(t * SR)
    if stop is not None and 0 < int(stop * SR) - a < len(y): y = fade_out(y[:int(stop * SR) - a].copy(), ms)
    y = y[:len(di) - a]; di[a:a + len(y)] += y
def ringing(line, pos, left):
    """how long an acoustic guitar's note rings past its length: to the end of the bar, or until its string is needed for a note less than a third away"""
    at = 0
    for i, (p, d) in enumerate(line):
        if at == pos:
            wait = 0
            for q, e in line[i + 1:]:
                if q is not None and abs(q - p) < 3: return 0.06 + wait * S16
                wait += e
            return left + 0.12
        at += d
def thumb(part, b, pos, p):
    """whether another guitar with touch plays a lower note at the same moment: then that is the thumb, which lands a little before the finger"""
    for other in [k for k in SONG.touch if k != 'piano']:
        at = 0
        for q, d in (SONG.line(other, b) or ()) if other != part else ():
            if at == pos and q is not None and q < p: return True
            at += d
    return False
def render_guitar(part, n):
    out = np.zeros((n, 2)); strokes = SONG.tremolo.get(part, 0)
    if part not in SONG.layout: return out
    pluck, box = ACOUSTIC.get(SONG.sound.get(part), (string, None)); off = astray(NB * BAR + 1, S16) if part in SONG.touch else None
    for take, pan in enumerate({'guitar1': (-0.35,), 'guitar2': (0.4,), 'guitar3': (-0.6, 0.6)}[part]):      # guitar3 is played twice, once for each side
        di = np.zeros(n); seed = [79, ord(part[-1]), take]
        for b in range(1, NB + 1):
            pos = 0; line = SONG.line(part, b) or (); hard = fingers(line, BAR) if part in SONG.touch else {}
            for (p, d), w in zip(line, SONG.strengths(part, b) if line else ()):
                if p is not None:
                    r = np.random.default_rng(seed + [b, pos]); start, end = tt(b, pos), tt(b, pos + d)
                    if off is not None: start = max(0.0, start + off[(b - 1) * BAR + pos] + (r.uniform(0.006, 0.026) if thumb(part, b, pos, p) else 0.0))
                    if strokes:          # a hand going as fast as it comfortably can: near the written speed but never locked to it, and not the same on the two takes
                        starts = [start + abs(r.normal(0, 0.005))]; pace = S16 / strokes * (1.0, 1.045)[take]; drift = r.uniform(0, 6.28)
                        while starts[-1] < end - 0.6 * pace: starts.append(starts[-1] + pace * (1 + 0.05 * np.sin(drift + 2.1 * (starts[-1] - start)) + r.normal(0, 0.045)))
                        starts[-1] = max(end, starts[-2] + 0.02) if len(starts) > 1 else end
                        if len(starts) == 1: starts = [start, end]
                    else: starts = [start + abs(r.normal(0, 0.004)), end]
                    count = len(starts) - 1; tune = np.random.default_rng([80, p, take]).uniform(-0.03, 0.03)
                    for i in range(count):          # tremolo picking: down strokes a little stronger than up strokes
                        vel = (0.8 if pos % 4 == 0 else 0.65) * r.uniform(0.88, 1.1)
                        if strokes: vel = (0.95 if i == 0 else 0.62 + 0.18 * np.sin(np.pi * (i + 0.5) / count)) * r.uniform(0.82, 1.12) * (0.86 if i % 2 else 1.0)          # it leans into each new note, then swells
                        if hard: vel = (0.8 if w != 1 else 0.95 * 10 ** (hard[pos] / 20)) * 10 ** (r.normal(0, 0.9) / 20)          # a strength in the song file takes the place of the guess
                        long = starts[i + 1] - starts[i]; add_note(di, starts[i], pluck(p, long + (0.05 if strokes else ringing(line, pos, tt(b, BAR) - end) if box else 0.9), lean(vel, w), r, tune=tune, life=0.3 if strokes else 0.0), starts[i + 1] + 0.022 if strokes else None, 20)
                pos += d
        if box: y = box(di) * 10 ** (by_bar(written(part), n) / 20); q = {'guitar1': -0.12, 'guitar2': 0.0}.get(part, pan); out += y[:, None] * [np.cos((q + 1) * np.pi / 4) * np.sqrt(2), np.sin((q + 1) * np.pi / 4) * np.sqrt(2)]
        else: out += through_amp(di, part, pan, (0.0, 0.10)[take])
    return out
def render_wall(n):
    """two rhythm guitarists, one on each side, strumming the same chords through two different amps"""
    out = np.zeros((n, 2)); hits = []
    for b in range(1, NB + 1):
        chord, rhythm, strength = SONG.stabs(b, 'guitar-wall') or ((), (), 1.0); hits += [(b, pos, d, chord, strength) for pos, d in rhythm]
    if not hits: return out
    for side, pan in enumerate((-0.85, 0.85)):
        di = np.zeros(n); times = [max(0, tt(b, pos) + np.random.default_rng([83, side, b, pos]).normal(0, 0.007)) for b, pos, *_ in hits]
        for i, (b, pos, d, chord, strength) in enumerate(hits):
            r = np.random.default_rng([89, side, b, pos]); vel = strength * (0.95 if pos == 0 else 0.85 if pos % 4 == 0 else 0.7) * r.uniform(0.92, 1.08); end = times[i] + tt(b, pos + d) - tt(b, pos)
            nxt = times[i + 1] if i + 1 < len(times) and times[i + 1] < end + 0.1 else None
            for k, p in enumerate(chord if pos % 4 == 0 else chord[::-1]): add_note(di, times[i] + 0.007 * k * r.uniform(0.8, 1.3), string(p, end - times[i], vel, r, top=5500, life=0.45), None if nxt is None else nxt + 0.007 * k)
        out += through_amp(di, 'guitar-wall', pan, (-0.08, 0.08)[side])
    return out
CREEP, HOLDS, FRET = 0.5, 0.5, 0.16          # the bowed guitar: seconds for the bow to creep in, and for a string to die away when it has gone; and where the pickup sits, as a share of the string
def bowed_strings(part, player, unsteady, some):
    """an electric guitar played with a cello bow. some: numbered lines of bow_strokes() -> [(when, stroke)]. The stroke is a cellist's, only it creeps in, and a slurred leap goes to another string while the old one rings on. There the bow presses less: at full weight the new string sounded a twelfth too high for the first third of a second"""
    todo = []
    for i, (g, notes, w, _) in some:
        r = np.random.default_rng([191, len(part), player, int(round(16 * g)), notes[0][0]]); start = tg(g) + 0.02 * player; legs = [[]]; at = g; gone = 0.0; whole = tg(g + sum(d for _, d, _ in notes)) - tg(g)
        for p, d, _ in notes:
            if legs[-1] and abs(p - legs[-1][-1][0]) >= LEAP: legs.append([])
            legs[-1].append((p, tg(at + d) - tg(at))); at += d
        legs[-1][-1] = (legs[-1][-1][0], legs[-1][-1][1] + 0.35)          # each stroke runs on into the next
        for leg in legs:
            here = sum(s for _, s in leg); s = stroke(leg, float(np.clip(0.55 * w, 0.08, 0.95)), i % 2 == 1, 'sing', r, vibrato=0.35 if part == 'bowed-guitar' else 0.0, who='cello', before=gone, after=max(0.0, whole - gone - here)); m = len(s['press']); u = np.arange(m) / FS
            s['speed'] = s['speed'] * np.clip(u / (0.13 if gone else CREEP), 0.05, 1) ** 0.7; s['press'] = s['press'] * (0.78 if gone else 1.0) * np.clip(1 + unsteady * wander(r, m // 2 + 1, 2.5).repeat(2)[:m], 0.45, 1.8); s['rosin'] *= 1 + 2 * unsteady; s['patience'], s['slips'] = 200.0 if gone else 700.0, 250.0
            s['fade'] = np.exp(-(u - s['play']).clip(0) / (HOLDS if leg is legs[-1] else 0.32)) * np.clip((m - np.arange(m)) / (0.05 * FS), 0, 1); todo.append((start + gone, s)); gone += here
    return todo
def bowed_batch(jobs):
    """[(loudness, part, player, unsteady, numbered line)] -> for each of them [(when, what the pickup hears)]"""
    todo = [(i, loud, t, s) for i, (loud, part, k, unsteady, line) in enumerate(jobs) for t, s in bowed_strings(part, k, unsteady, [line])]; out = [[] for _ in jobs]
    for (i, loud, t, s), x in zip(todo, strokes([s for *_, s in todo], len(todo), 3)):          # many at once take hardly longer than a few
        late = np.arange(len(x)) - FRET * SR / s['hz'][:2 * len(x):2]; out[i].append((t, loud * (x - np.interp(late, np.arange(len(x)), x, left=0))))          # the wave goes past the pickup and comes back, which silences the overtones that stand still there
    return out
def render_bowed_guitar(n):
    """one or two players. The first bows less steadily, through an amp as loud as [amp] says; the second is cleaner by 10 dB, and doubles the low strings more softly"""
    out = np.zeros((n, 2)); drive = SONG.amp.get('bowed-guitar', [(1, 6.0)]); two = SONG.players.get('bowed-guitar', 1) == 2; kind = SONG.sound.get('bowed-guitar', 'lead'); size = 1.0
    jobs = [(loud, part, k, unsteady, line) for k in range(1 + two) for loud, part, unsteady in ((1.0, 'bowed-guitar', 0.15 if k else 0.22), (0.4 if k else 1.0, 'bowed-guitar-low', 0.0)) for line in enumerate(bow_strokes(part))]; dis = np.zeros((2, n))
    if jobs:          # those of about the same length together, in batches that take up to 1.2 GB each
        order = sorted(range(len(jobs)), key=lambda j: tg(jobs[j][4][1][0] + sum(d for _, d, _ in jobs[j][4][1][1])) - tg(jobs[j][4][1][0])); batches = [order[a:a + 40] for a in range(0, len(order), 40)]; heard = {}
        with ProcessPoolExecutor(min(len(batches), crew(1, 0.8e8, 0)), multiprocessing.get_context('fork')) as pool:
            for ids, got in zip(batches, list(pool.map(bowed_batch, [[jobs[j] for j in ids] for ids in batches[::-1]]))[::-1]): heard.update(zip(ids, got))
        for j, (_, _, k, *_) in enumerate(jobs):
            for t, x in heard.pop(j): add_note(dis[k], t, x)
    for k in range(1 + two):
        di = dis[k]; size = 0.12 / max(1e-9, np.sqrt((di[np.abs(di) > 1e-6] ** 2).mean())) if not k and di.any() else size; level = by_bar(drive, n) - 10 * k
        y = (amp(di * size, level, 0.1 * k) if kind == 'lead' else grit(di * size, level, 0.1 * k, kind == 'fuzz')) * (0.5 if k else 0.7) * 10 ** (by_bar(written('bowed-guitar'), n) / 20); pan = (-0.3, 0.3)[k] if two else 0.0; out += y[:, None] * [np.cos((pan + 1) * np.pi / 4) * np.sqrt(2), np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)]
    return out
# ---------- singers ----------
def phrases(part, singer):
    """what one singer sings -> [[(sixteenths from bar 1, how many, pitch, syllable, dB)]], cut where there is time for a breath. The notes of a chord are shared out among a choir, from the highest down"""
    out = []; end = -1
    for b in range(1, NB + 1):
        pos = 0; bar = SONG.line(part, b)
        for (p, d), w, (joined, *_), (under, _), word in zip(bar or (), *((SONG.strengths(part, b), SONG.bowing(part, b), SONG.hand(part, b), SONG.syllables(part, b)) if bar else ((),) * 4)):
            if p is not None:
                g = (b - 1) * BAR + pos; chord = (p, *under[::-1])
                if end < 0 or tg(g) - tg(end) > 0.5: out.append([])
                out[-1].append((g, d, chord[singer % len(chord)], None if joined and g == end else word or 'a', 17 * np.log10(w) + played(part, b + pos / BAR), tuple(17 * np.log10(x) for x in w.rel()) if isinstance(w, Swell) else None)); end = g + d
            pos += d
    return out
def render_singers(part, n):
    """voice: one singer in the middle, or a few on top of each other. choir: eight unless the song says otherwise, side by side, no two alike"""
    out = np.zeros((n, 2)); choir = part == 'choir'; many = SONG.players.get(part, 8 if choir else 1)
    for k in range(many):
        one = np.random.default_rng([197, len(part), k]); size = 1.0 if not k and not choir else one.uniform(0.95, 1.06); behind = 0.0 if not k else one.uniform(0.01, 0.045); off = 0.0 if not k else one.normal(0, 0.05); pan = (0.75 * (2 * k / (many - 1) - 1) if many > 1 else 0.0) * (1.0 if choir else 0.35); side = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * np.sqrt(2)
        for line in phrases(part, k):
            r = np.random.default_rng([199, len(part), k, int(line[0][0])]); begin = tg(line[0][0]) - 0.6; low = np.mean([p for _, _, p, *_ in line]) < 56          # low lines are sung by men, whose throats are longer
            y = sing([(tg(g) - begin, tg(g + d) - tg(g), p + off, word, dB) for g, d, p, word, dB, _ in line], r, size * (1.15 if low else 1.0), 0.5 if choir else 0.8, 1.4 if choir else 1.0, SONG.sound.get(part, 'throat'), [way for *_, way in line], not choir); a = int((begin + behind) * SR)
            if a < 0: y = y[-a:]; a = 0
            y = y[:n - a]; out[a:a + len(y)] += y[:, None] * side * (1 if k == 0 or choir else 0.5)
    return out
def render_waves(n):
    """air with `sound waves`: every stretch in the layout is one wave, which breaks a quarter of the way through. The last one runs out with the end of the song"""
    spans = [(tt(a, 0), tt(a, 0) + (tt(z + 1, 0) - tt(a, 0)) / 4, tt(z + 1, 0) if z < NB else n / SR) for a, z, *_ in SONG.layout['air']]; t = np.arange(n) / SR
    return air_waves(n, spans) * (0.1 * 10 ** (np.interp(np.interp(t, [tt(b, 0) for b in range(1, NB + 1)], range(1, NB + 1)), *zip(*written('air'))) / 20))[:, None]
def render_air(n, part='air', sound=None):
    if part not in SONG.layout: return np.zeros((n, 2))
    if part == 'air' and SONG.sound.get('air') == 'waves': return render_waves(n)
    sound = sound or {'wind': air_bed, 'hum': amp_hum}[SONG.sound.get('air', 'wind')]
    on = [1.0 if SONG.at(SONG.layout[part], b)[0] else 0.0 for b in range(1, NB + 1)]; times = [tt(b, 0) for b in range(1, NB + 1)]; t = np.arange(n) / SR; g = np.interp(t, times, on)
    bars = np.interp(t, times, range(1, NB + 1)); return sound(n) * (0.1 * g * 10 ** (np.interp(bars, *zip(*written(part))) / 20) * np.minimum(1, t / 3) * np.minimum(1, (n / SR - t) / 4))[:, None]

# ---------- all the parts: played side by side, and only when something about them has changed ----------
FAMILY = dict(bells='bells', held='organ bells', kit='drums bigkit cymbals', piano='piano', bass='bass', stabs='keys', keys='keys', kalimba='bells', flute='flute', pad='winds_strings', strings='winds_strings', air='noises', crackle='noises', hiss='noises', feedback='noises', continuo='organ', **{p: 'bowed' for p in BOWED + ('bowed-guitar',)}, **{p: 'voice' for p in SINGERS}, hidden='cloud')      # whose files in instruments/ a job uses; the guitars are in guitars.py
SLOW = ('bowed-guitar', 'violin1', 'violin2', 'violin3', 'violin4', 'viola', 'cello', 'choir', 'piano', 'wall', 'guitar3', 'guitar1', 'strings', 'guitar2', 'held', 'kit')          # these start first
# ---------- a hidden tune ----------
def render_hidden(n):
    """a chord struck over and over, whose missing notes are the tune: see instruments/cloud.py. A note that has come back is held for its whole length while the others are struck: when it was struck too, the tune fluttered. A note fades out strike by strike over a quarter note, if there is time, stays away and comes back with the others"""
    out = np.zeros((n, 2)); gap, every, sound = SONG.hiding['gap'], SONG.hiding['every'], SONG.sound.get('hidden', 'organ'); end = BAR * NB; tune = []; last = {}; held = {}; busy = set(); kept_ = {}
    for b in range(1, NB + 1):
        at = BAR * (b - 1)
        for p, d in SONG.line('hidden', b) or ():
            if p is not None: tune.append((at, p, d))
            at += d
    starts = {at for at, *_ in tune}; pools = [SONG.around(b) or () for b in range(1, NB + 1)]; pitches = sorted({p for own in pools for p in own})
    G = {p: np.array([float(p in pools[g // BAR]) for g in range(0, end, every)]) for p in pitches}; m = max(1, BAR // every)
    for p, g in G.items():          # notes that join or leave the chord take a bar over it, so that nobody hears them come
        there = g > 0; g[:] = [1.0 if x and i >= m - 1 and all(there[i - m + 1:i + 1]) else x * (i - max([j for j in range(i) if not there[j]], default=-1)) / (m + 1) for i, x in enumerate(there)]
        g[:] = [min(x, (next((j for j in range(i, len(g)) if not there[j]), len(g)) - i) / (m + 1)) for i, x in enumerate(g)]
    for at, p, d in tune:
        a = max(at - gap, last.get(p, -99) + every); steps = range(-(-a // every), at // every); fade = min(max(0, 4 // every - 1), max(0, len(steps) - 2))
        for i, j in enumerate(steps):
            if j >= 0: G[p][j] *= (1 - (i + 1) / (fade + 1)) if i < fade else 0.0
        G[p][at // every] = max(g[at // every] for g in G.values())          # with the others, also while the whole chord is still fading in
        held[at // every, p] = d // every * every; busy.update((j, p) for j in range(at // every, (at + d) // every))
        last[p] = at
    for j, g in enumerate(range(0, end, every)):
        dur = round(tg(g + every) - tg(g), 6); a = int(tg(g) * SR + 0.1); quiet = (0.0 if g in starts else -ramp(SONG.hiding['softer'], 1 + g / BAR)) - (SONG.hiding['lean'] if g % 4 else 0.0); y = 0.0
        for p in pitches:
            if G[p][j] <= 0 or (j, p) in busy: continue
            if (p, dur) not in kept_: kept_[p, dur] = cloud_note(p, dur, sound)
            pan = 0.35 * np.sin(p * 2.1); y = y + (kept_[p, dur] * G[p][j] * 10 ** (quiet / 20))[:, None] * [np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]
        if np.ndim(y): y = y[:n - a]; out[a:a + len(y)] += y * 10 ** (played('hidden', 1 + g / BAR) / 20)
    for (j, p), d in held.items():
        g = j * every; a = int(tg(g) * SR + 0.1); y = cloud_note(p, round(tg(g + d) - tg(g), 6), sound, True, ramp(SONG.hiding['bright'], 1 + g / BAR))[:n - a]; y = y * breath(len(y), tg(g + every) - tg(g), ramp(SONG.hiding['hold'], 1 + g / BAR)) * G[p][j] * 10 ** ((ramp(SONG.hiding['louder'], 1 + g / BAR) + played('hidden', 1 + g / BAR)) / 20); pan = 0.35 * np.sin(p * 2.1); out[a:a + len(y)] += y[:, None] * [np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]
    return out
def job_list(ev, dev):
    """name -> (what plays it, which stems it gives, what it is told that it doesn't ask the song)"""
    solo = lambda k, f: (lambda n: {k: f(n)}, (k,), None); tune = lambda k, *a: solo(k, lambda n: render_line(k, n, *a))
    return dict(bells=(lambda n: render_bells(ev, n), tuple(TUNING), ev), kit=(lambda n: render_drums(dev, n), (), dev), held=(lambda n: dict(zip(('organ', 'pedal'), render_held(n))), ('organ', 'pedal'), None),
        keys=(lambda n: x if isinstance(x := render_keys(n), dict) else {'keys': x}, ('keys', 'keychords'), None), piano=solo('piano', render_piano), bass=solo('bass', render_bass), stabs=solo('stabs', render_stabs),
        kalimba=tune('kalimba', lambda p, d, v, r: kalimba_note(p, v, r), 0.12, 0.006), flute=solo('flute', render_flute), feedback=tune('feedback', feedback_note, -0.1, 0.0), pad=solo('pad', render_pad), strings=solo('strings', lambda n: render_pad(n, 'strings', strings_note)),
        air=solo('air', render_air), crackle=solo('crackle', lambda n: render_air(n, 'crackle', crackle)), hiss=solo('hiss', lambda n: render_air(n, 'hiss', hiss)), wall=solo('wall', render_wall), continuo=solo('continuo', render_continuo), hidden=solo('hidden', render_hidden), **{p: solo(p, lambda n, p=p: render_bowed(p, n)) for p in BOWED}, **{p: solo(p, lambda n, p=p: render_singers(p, n)) for p in SINGERS}, **{'bowed-guitar': solo('bowed-guitar', render_bowed_guitar)}, **{g: solo(g, lambda n, g=g: render_guitar(g, n)) for g in ('guitar1', 'guitar2', 'guitar3')})
NEEDS = dict(piano=(7, 1.0), flute=(4, 1.6), wall=(7.2, 0), air=(7.4, 0), crackle=(7, 0), hiss=(7, 0), guitar1=(7, 0), guitar2=(7, 0), guitar3=(7, 0), choir=(5, 1.1), voice=(1.2, 0.3), kit=(3, 0.1), **{p: (4.6, 0.6) for p in BOWED})          # how much memory a job takes at its worst, as measured: stereo arrays of the whole length, and GB that don't depend on the length. The others take less than 3 arrays
def play_all(names, most=7):
    """each part in a process of its own, as many at a time as there are cores and as fit in the memory, in this order. The bowed guitar waits until it is alone, because it uses several processes and much memory itself. If one is killed, say so and stop: a Pool would wait for it for ever"""
    ctx = multiprocessing.get_context('fork'); waiting = sorted(names, key=lambda k: k == 'bowed-guitar'); running = {}; room = 0.75 * free_memory(); most = min(most, cores())
    def need(k): arrays, more = NEEDS.get(k, (3, 0)); return arrays * LENGTH * 16 + more * 1e9
    def fits(k): return not running or k != 'bowed-guitar' and need(k) + sum(need(j) for j, _ in running.values()) < room
    while waiting or running:
        while len(running) < most and (k := next(filter(fits, waiting), None)): waiting.remove(k); p = ctx.Process(target=play_job, args=(k,)); p.start(); running[p.sentinel] = k, p
        for x in multiprocessing.connection.wait(list(running)):
            k, p = running.pop(x); p.join()
            if p.exitcode:
                for _, q in running.values(): q.terminate()
                sys.exit('%s failed to render: %s' % (k, 'its process was killed, probably because the memory ran out' if p.exitcode < 0 else 'see above'))
def play_job(name):
    """one part, in a process of its own. It sees the song through kept.Watched, which notes what it asks"""
    global SONG
    song = SONG; SONG = kept.Watched(song)
    try: kept.save(BUILD / 'kept', name, BASIS[name], SONG._seen, JOBS[name][0](LENGTH), FORM[name])
    finally: SONG = song
if __name__ == '__main__':
    LENGTH = n = int((tt(NB + 1, 0) + SONG.tail) * SR); ev = bell_events(); dev = drum_events(); JOBS = job_list(ev, dev)
    pumped = {'rhodes': ('keys', 'keychords')}; pumps = [(k, *v) for part, v in SONG.pump.items() for k in pumped.get(part, (part,))]
    FORM = {k: 'f8' if any(p in stems for p, *_ in pumps) else 'f4' for k, (_, stems, _) in JOBS.items()}          # a stem that is still to be pumped keeps all its digits
    clock = (n, NB, SR, S16, LEAD_IN, SONG.swing, None if T16 is None else T16.tobytes(), TUNING, np.__version__)
    BASIS = {k: kept.mark((clock, FORM[k], told, kept.code(['render.py', 'dsp.py', 'guitars.py', 'kept.py'] + ['instruments/%s.py' % f for f in FAMILY.get(k, '').split()]))) for k, (_, _, told) in JOBS.items()}
    sound = {k: kept.load(BUILD / 'kept', k, BASIS[k], SONG) for k in JOBS}; again = [k for k in JOBS if sound[k] is None]
    if again:
        play_all(sorted(again, key=lambda k: SLOW.index(k) if k in SLOW else len(SLOW)))
        for k in again: sound[k] = kept.load(BUILD / 'kept', k, BASIS[k], SONG)
        if None in sound.values(): sys.exit('a part failed to render: ' + ', '.join(k for k, v in sound.items() if v is None))
    parts = {s: k for k in JOBS for s in sound[k]}          # which job made it; parts that never play are left out
    sounding = lambda k: ', '.join(sorted(j for j in k if any(s in parts for s in JOBS[j][1]) or j == 'kit' and dev)) or 'nothing'
    print('played again: %s. Unchanged: %s' % (sounding(again), sounding([k for k in JOBS if k not in again])), file=sys.stderr)
    order = ('organ', 'pedal', 'bass', 'stabs', 'keys', *TUNING, 'kick', 'snare', 'clap', 'hats', 'openhat', 'cymbal', 'far', 'hands', 'shaker', 'toms', 'ride', 'foot', 'keychords', 'piano', 'kalimba', 'flute', 'pad', 'air', 'crackle', 'hiss', 'feedback', 'guitar1', 'guitar2', 'guitar3', 'wall', 'strings', *BOWED, 'continuo', 'bowed-guitar', *SINGERS, 'hidden')
    levels = []
    def stems():
        """one at a time: all of them together are several GB"""
        for k in order:
            if k not in parts: continue
            x = kept.stem(BUILD / 'kept', parts[k], k)
            for p, depth, back in pumps:
                if p == k: x = x * pump(n, dev, depth, back)[:, None]
            x = x.astype(np.float32, copy=False); yield k, x
            peak = float(max(x.max(), -x.min())); x = x.astype(np.float64); x *= x; levels.append('  %-7s peak %6.1f dB  rms %6.1f dB' % (k, db(peak), db(np.sqrt(x.mean()))))
    kept.write(BUILD / 'stems.npz', stems())
    L = list(TUNING); np.save(BUILD / 'bell_events.npy', np.array([(t, L.index(l), p, g) for t, l, p, g, _ in ev]))
    np.save(BUILD / 'bar_times.npy', np.array([tt(b, 0) for b in range(1, NB + 2)]))
    print('rendered %.1f s; %d bell notes, %d drum hits; bar 1 at %.2f s, end of last bar at %.2f s' % (n / SR, len(ev), len(dev), tt(1, 0), tt(NB + 1, 0)))
    print(*levels, sep='\n')
