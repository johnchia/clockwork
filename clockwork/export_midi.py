# The piece as a Standard MIDI File (format 1), written by hand: no MIDI library.
# The piece was never MIDI: this is an export of the same notes that render.py turns into sound, shuffle included.
import struct
import numpy as np
from . import BUILD, TITLE, piece as Z, render as Y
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
def at(b, pos): return int(round((Y.tt(b, pos) - Y.LEAD_IN) / Y.S16 * T))      # the shuffled position, in ticks
class Part:
    def __init__(self, name, ch, program=None): self.name, self.ch, self.n = name, ch, 0; self.ev = [] if program is None else [(0, -1, bytes([0xC0 | ch, program]))]
    def note(self, start, end, pitch, vel):
        v = int(np.clip(round(vel), 1, 127)); self.n += 1; self.ev += [(start, 1, bytes([0x90 | self.ch, pitch, v])), (max(end, start + 1), 0, bytes([0x80 | self.ch, pitch, 0]))]
    def line(self, bar_of, vel, fader=None, up=0):
        for b in range(1, Y.NB + 1):
            pos = 0
            for p, d in bar_of(b) or ():
                if p is not None: self.note(at(b, pos), at(b, pos + d), p + up, vel + (4 if pos % 4 == 0 else 0) + (3 * Y.ramp(Y.FADER[fader], b) if fader else 0))
                pos += d
END = Y.NB + 1; keys = Part('Rhodes', 0, 4); song = Part('Glockenspiel (song)', 1, 9); answers = Part('Glockenspiel (answers)', 2, 9); organ = Part('Organ', 3, 16)
pedal = Part('Organ pedal', 4, 16); stabs = Part('Chord stabs', 5, 16); bass = Part('Bass', 6, 38); drums = Part('Drums (kick 36, snare 38, clap 39, hats 42 and 46, cymbal 49)', 9)
keys.line(Z.keys_bar, 84); song.line(Z.lead_bar, 88, 'lead', Y.SOUNDS_UP); answers.line(Z.follow_bar, 72, 'follow', Y.SOUNDS_UP); pedal.line(Z.pedal_bar, 80, 'pedal'); bass.line(Z.bass_bar, 92, 'bass')
for b in range(1, END):
    for p in Z.chord_bar(b) or (): organ.note(at(b, 0), at(b, 16) - 10, p, 78 + 3 * Y.ramp(Y.FADER['chords'], b + 0.5))
    chord, rhythm = Z.stab_bar(b) or ((), ())
    for pos, d in rhythm:
        for p in chord: stabs.note(at(b, pos), at(b, pos + d) - 20, p, 72 + 3 * Y.ramp(Y.FADER['stabs'], b + 0.5) - (10 if Z.keys_bar(b) else 0))
if Z.ENDING:                                                # the last chord, as in render.py
    for i, p in enumerate(Y.LAST_KEYS): keys.note(at(END, 0) + 17 * i, at(END + 3, 0), p, 78)
    for k, p in enumerate(Y.LAST_BELLS): song.note(at(END, 0) + 288 + 125 * k, at(END + 3, 0), p + Y.SOUNDS_UP, 74)
    bass.note(at(END, 0), at(END + 2, 0), Y.LAST_BASS, 80)
GMD = {'kick': 36, 'snare': 38, 'clap': 39, 'ch': 42, 'oh': 46, 'crash': 49}      # a swell is a cymbal backwards, which MIDI has no note for
for g, v, vel in drum_events():
    if v in GMD: a = int(round((Y.tg(g) - Y.LEAD_IN) / Y.S16 * T)); drums.note(a, a + 30, GMD[v], 20 + 107 * vel)
parts = (keys, song, answers, organ, pedal, stabs, bass, drums)
head = [(0, -2, b'\xff\x58\x04\x04\x02\x18\x08'), (0, -1, b'\xff\x51\x03' + struct.pack('>I', int(round(60e6 / Y.BPM)))[1:])]
with open(BUILD / 'score.mid', 'wb') as f:
    f.write(b'MThd' + struct.pack('>IHHH', 6, 1, len(parts) + 1, PPQ) + track(TITLE, head))
    for p in parts: f.write(track(p.name, p.ev))
print('score.mid:', ', '.join('%s %d' % (p.name.split(' (kick')[0], p.n) for p in parts))
