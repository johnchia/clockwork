# The piece as a Standard MIDI File (format 1), written by hand: no MIDI library.
# The piece was never MIDI: this is an export of the same notes that render.py turns into sound, shuffle included.
import struct
import numpy as np
from . import render as Y
from .song import BUILD, LOWER, SONG
from .groove import drum_events
PPQ = 480; T = PPQ // 4                                     # T = ticks per sixteenth
def vlq(n):
    out = [n & 0x7F]; n >>= 7
    while n: out.append((n & 0x7F) | 0x80); n >>= 7
    return bytes(reversed(out))
def track(name, events):                                    # events: (tick, order, bytes)
    events = sorted(events, key=lambda e: (e[0], e[1])); data = b'\x00\xff\x03' + vlq(len(name)) + name.encode(); last = 0
    for tick, _, msg in events: data += vlq(tick - last) + msg; last = tick
    data += b'\x00\xff\x2f\x00'; return b'MTrk' + struct.pack('>I', len(data)) + data
def at(b, pos): return int(round(Y.shuffle((b - 1) * SONG.bar + pos) * T))      # the shuffled position, in ticks
class Part:
    def __init__(self, name, ch, program=None): self.name, self.ch, self.n = name, ch, 0; self.ev = [] if program is None else [(0, -1, bytes([0xC0 | ch, program]))]
    def note(self, start, end, pitch, vel):
        v = int(np.clip(round(vel), 1, 127)); self.n += 1; self.ev += [(start, 1, bytes([0x90 | self.ch, pitch, v])), (max(end, start + 1), 0, bytes([0x80 | self.ch, pitch, 0]))]
    def line(self, part, vel, up=0):
        for b in range(1, Y.NB + 1):
            pos = 0
            for (p, d), w, (chord, crushed) in zip(SONG.line(part, b) or (), *((SONG.strengths(part, b), SONG.hand(part, b)) if SONG.line(part, b) else ((), ()))):
                for q in (*chord, p) if p is not None else (): self.note(at(b, pos), at(b, pos + d), q + up, (vel + (4 if pos % 4 == 0 else 0)) * w ** 0.7 + 3 * Y.fader(LOWER.get(part, part), b))
                for i, q in enumerate(crushed): t = at(b, pos) - 40 * (len(crushed) - i); self.note(max(0, t), max(0, t) + 55, q + up, vel * 0.7 * w ** 0.7)
                pos += d
END = Y.NB + 1; AFTER = SONG.slow_down[1] if SONG.slow_down else 1.0; steps_after = None if Y.T16 is None else Y.T16[Y.NB * SONG.bar + 1] - Y.T16[Y.NB * SONG.bar]      # how much slower it goes after the last bar
keys = Part('Rhodes', 0, 4); song = Part('Glockenspiel 1', 1, 9); answers = Part('Glockenspiel 2', 2, 9); struck = Part('Struck chords (glockenspiel)', 7, 9); organ = Part('Organ', 3, 16)
pedal = Part('Organ pedal', 4, 16); stabs = Part('Chord stabs', 5, 16); bass = Part('Bass', 6, 38); drums = Part('Drums (kick 36, snare 38, clap 39, hats 42 and 46, cymbal 49, far knock 41)', 9)
kalimba = Part('Kalimba', 8, 108); flute = Part('Flute', 10, 73); pad = Part('Pad', 11, 89); chords = Part('Rhodes chords', 12, 4); kalimba.line('kalimba', 80); flute.line('flute', 80)
guitars = [Part(nm, ch, {'nylon': 24, 'nylon-soft': 24, 'steel': 25}.get(SONG.sound.get('guitar%d' % (i + 1)), program)) for i, (nm, ch, program) in enumerate((('Guitar 1', 13, 27), ('Guitar 2', 14, 27), ('Guitar 3 (tremolo)', 15, 29)))]; wall = Part('Wall of guitars', 5, 29); strings = Part('Strings', 3, 48); howl = Part('Feedback', next((ch for ch, part in ((4, 'pedal'), (2, 'glock2'), (7, 'glock-chords'), (14, 'guitar2'), (15, 'guitar3'), (8, 'kalimba')) if part not in SONG.layout), 4), 82)      # the wall and the strings share channels with the stabs and the organ; the feedback takes one that is free
howl.line('feedback', 78)
grand = Part('Piano', next((ch for ch, part in ((0, 'rhodes'), (12, 'rhodes-chords'), (6, 'bass')) if part not in SONG.layout), 0), 0); grand.line('piano-left', 78); grand.line('piano', 78)
OWNERS = {0: ('rhodes',), 1: ('glock1',), 2: ('glock2',), 3: ('organ', 'strings'), 4: ('pedal',), 5: ('stabs', 'guitar-wall'), 6: ('bass',), 7: ('glock-chords',), 8: ('kalimba',), 10: ('flute',), 11: ('pad',), 12: ('rhodes-chords',), 13: ('guitar1',), 14: ('guitar2',), 15: ('guitar3',)}
free = [ch for ch, own in OWNERS.items() if not any(p in SONG.layout for p in own + (('piano', 'feedback') if ch in (0, 2, 4, 6, 7, 8, 12, 14, 15) else ()))]; bowed = []          # the strings and their organ take channels that nothing else in the song uses
for i, (part, nm, program) in enumerate((('violin1', 'Violin 1', 40), ('violin2', 'Violin 2', 40), ('violin3', 'Violin 3', 40), ('violin4', 'Violin 4', 40), ('viola', 'Viola', 41), ('cello', 'Cello', 42), ('continuo', 'Organ continuo', 19), ('bowed-guitar', 'Bowed guitar', 29), ('bowed-guitar-low', 'Bowed guitar, low strings', 29), ('voice', 'Voice', 53), ('choir', 'Choir', 52), ('hidden', 'Hidden tune', 88))): bowed.append(Part(nm, free[i % len(free)] if free else 0, program)); bowed[-1].line(part, 82)
for i, g in enumerate(guitars): g.line('guitar%d' % (i + 1), 84)
keys.line('rhodes', 84); song.line('glock1', 88, Y.SOUNDS_UP); answers.line('glock2', 72, Y.SOUNDS_UP); pedal.line('pedal', 80); bass.line('bass', 92)
for b in range(1, END):
    for p in SONG.chord('organ', b) or (): organ.note(at(b, 0), at(b, SONG.bar) - 10, p, 78 + 3 * Y.fader('organ', b + 0.5))
    for pos in (0, 10):
        for k, p in enumerate(SONG.chord('glock-chords', b) or ()): struck.note(at(b, pos) + 12 * k, at(b, SONG.bar if pos else 10), p + Y.SOUNDS_UP, (80 if pos == 0 else 64) + 4 * Y.fader('glock-chords', b + pos / SONG.bar))
    for p in SONG.chord('pad', b) or (): pad.note(at(b, 0), at(b, SONG.bar) - 2, p, 64 + 3 * Y.fader('pad', b + 0.5))
    chord, rhythm, strength = SONG.stabs(b, 'rhodes-chords') or ((), (), 1.0)
    for pos, d in rhythm:
        for p in chord: chords.note(at(b, pos), at(b, pos + d) - 10, p, 66 * strength + 3 * Y.fader('rhodes-chords', b + 0.5))
    for p in SONG.chord('strings', b) or (): strings.note(at(b, 0), at(b, SONG.bar) - 2, p, 68 + 3 * Y.fader('strings', b + 0.5))
    chord, rhythm, strength = SONG.stabs(b, 'guitar-wall') or ((), (), 1.0)
    for pos, d in rhythm:
        for p in chord: wall.note(at(b, pos), at(b, pos + d) - 4, p, 92 * strength)
    chord, rhythm, strength = SONG.stabs(b) or ((), (), 1.0)
    for pos, d in rhythm:
        for p in chord: stabs.note(at(b, pos), at(b, pos + d) - 20, p, 72 + 3 * Y.fader('stabs', b + 0.5) - 33 * (1 - strength))
for part, names, up, vel in ((keys, 'rhodes', 0, 78), (song, 'glock1', Y.SOUNDS_UP, 78), (answers, 'glock2', Y.SOUNDS_UP, 78), (struck, 'glock-chords', Y.SOUNDS_UP, 84), (bass, 'bass', 0, 80), (kalimba, 'kalimba', 0, 78)):      # the last chord
    for t, p, o in Y.ending(names): part.note(at(END, 0) + int(round((t - Y.tt(END, 0)) / (Y.S16 * AFTER if Y.T16 is None else steps_after) * T)), at(END + 3, 0), p + up, vel)
GMD = {'kick': 36, 'snare': 38, 'clap': 39, 'ch': 42, 'oh': 46, 'crash': 49, 'far': 41, 'drum-low': 64, 'drum-high': 63, 'drum-slap': 62, 'shaker': 70, 'tom-high': 48, 'tom-mid': 45, 'tom-low': 41, 'ride': 51, 'foot': 44, 'rim': 37}      # a swell is a cymbal backwards, which MIDI has no note for
for g, v, vel in drum_events():
    if v in GMD: a = int(round(Y.shuffle(g) * T)); drums.note(a, a + 30, GMD[v], 20 + 107 * vel)
parts = [p for p in (keys, song, answers, struck, organ, pedal, stabs, bass, drums, kalimba, flute, pad, chords, *guitars, wall, strings, howl, grand, *bowed) if p.n]
head = [(0, -2, b'\xff\x58\x04' + bytes([SONG.beats, 2, 24, 8]))]; last = None; steps = np.full(Y.NB * SONG.bar + 1, Y.S16) if Y.T16 is None else np.diff(Y.T16)[:Y.NB * SONG.bar + 1]
for i, s in enumerate(steps):                               # a new tempo wherever the song's clock changes speed
    us = min(0xffffff, int(round(s * 4e6)))
    if last is None or abs(us - last) > 50: head.append((i * T, -1, b'\xff\x51\x03' + struct.pack('>I', us)[1:])); last = us
with open(BUILD / 'score.mid', 'wb') as f:
    f.write(b'MThd' + struct.pack('>IHHH', 6, 1, len(parts) + 1, PPQ) + track(SONG.title, head))
    for p in parts: f.write(track(p.name, p.ev))
print('score.mid:', ', '.join('%s %d' % (p.name.split(' (kick')[0], p.n) for p in parts))
