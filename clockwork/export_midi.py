# The piece as a Standard MIDI File (format 1), written by hand: no MIDI library.
# The piece was never MIDI: this is an export of the same notes that render.py turns into sound.
import struct
import numpy as np
from . import BUILD, TITLE, piece as Z, render as Y
from .groove import drum_events
PPQ = 480; T = PPQ // 4; BAR = 16 * T; NB = Y.NB            # T = ticks per sixteenth
def vlq(n):
    out = [n & 0x7F]; n >>= 7
    while n: out.append((n & 0x7F) | 0x80); n >>= 7
    return bytes(reversed(out))
def track(name, events):                                    # events: (tick, order, bytes)
    events = sorted(events, key=lambda e: (e[0], e[1])); data = b'\x00\xff\x03' + vlq(len(name)) + name.encode(); last = 0
    for tick, _, msg in events: data += vlq(tick - last) + msg; last = tick
    data += b'\x00\xff\x2f\x00'; return b'MTrk' + struct.pack('>I', len(data)) + data
def note(ev, ch, tick, dur, pitch, vel):
    vel = int(np.clip(round(vel), 1, 127)); ev.append((tick, 1, bytes([0x90 | ch, pitch, vel]))); ev.append((tick + max(dur, 1), 0, bytes([0x80 | ch, pitch, 0])))
def prog(ev, ch, p): ev.append((0, -1, bytes([0xC0 | ch, p])))
def tick(b, pos): return int(round(((b - 1) * 16 + pos) * T))
# tempo map: one tempo per sixteenth, taken from the same clock the audio used (steady 98 BPM, then slowing down in the last bar)
tempo = [(0, -2, b'\xff\x58\x04\x04\x02\x18\x08')]; last = None
for i in range(NB * 16):
    us = int(round((Y.T16[i + 1] - Y.T16[i]) * 4e6))
    if last is None or abs(us - last) > 50: tempo.append((i * T, -1, b'\xff\x51\x03' + struct.pack('>I', us)[1:])); last = us
tempo.append((NB * BAR, -1, b'\xff\x51\x03' + struct.pack('>I', int(round(60e6 / Y.BPM)))[1:]))      # back to 98 for the last chord's ring
counts = {}
def bells(layer, ch, name, get):
    ev = []; prog(ev, ch, 9); n = 0                          # GM 10, glockenspiel
    for b in range(1, NB + 1):
        bar = get(b)
        if bar is None: continue
        pos = 0
        for p, d in bar:
            if p is not None:
                acc = 0.7 if pos % 4 == 0 else (0.0 if pos % 2 == 0 else -0.8)
                note(ev, ch, tick(b, pos), d * T, p + Y.SOUNDS_UP, 96 + 4 * (acc + Y.ramp(Y.FADER[layer], b + pos / 16))); n += 1
            pos += d
    return name, ev, n
tracks = []
name, ev, n = bells('lead', 0, 'Red glockenspiel (lead)', Z.lead_bar)
for k, p in enumerate((62, 66, 69, 74, 78, 81, 86)): note(ev, 0, NB * BAR + 45 * k, 2 * BAR + BAR // 2 - 45 * k, p + Y.SOUNDS_UP, 92); n += 1      # the last chord, rolled
tracks.append((name, ev)); counts[name] = n
name, ev, n = bells('follow', 1, 'Blue glockenspiel (solos)', Z.follow_bar); tracks.append((name, ev)); counts[name] = n
ev = []; prog(ev, 2, 9); n = 0
for b in range(1, NB + 1):
    ch = Z.chord_bar(b)
    if ch:
        for pos, g in ((0, 0.0), (10, -4.0)):
            for k, p in enumerate(ch): note(ev, 2, tick(b, pos) + 12 * k, (16 - pos) * T - 12 * k, p + Y.SOUNDS_UP, 80 + 4 * (g + Y.ramp(Y.FADER['chords'], b + pos / 16))); n += 1
for k, p in enumerate((50, 57)): note(ev, 2, NB * BAR + 10 * k, 2 * BAR + BAR // 2 - 10 * k, p + Y.SOUNDS_UP, 100); n += 1
tracks.append(('Struck chords (glockenspiel)', ev)); counts['Struck chords (glockenspiel)'] = n
ev = []; prog(ev, 3, 19); n = 0; ev2 = []; prog(ev2, 4, 19); n2 = 0     # GM 20, church organ
for b in range(1, NB + 1):
    ch = Z.chord_bar(b); pd = Z.pedal_bar(b)
    if ch:
        for p in ch + ([pd[0][0] + 12] if pd else []): note(ev, 3, tick(b, 0), BAR - 10, p, (84 if p in ch else 64) + 3 * Y.ramp(Y.FADER['chords'], b + 0.5)); n += 1
    if pd:
        pos = 0
        for p, d in pd:
            if p is not None: note(ev2, 4, tick(b, pos), d * T - 6, p, 90 + 3 * Y.ramp(Y.FADER['pedal'], b + pos / 16)); n2 += 1
            pos += d
tracks.append(('Organ chords', ev)); counts['Organ chords'] = n; tracks.append(('Organ pedal', ev2)); counts['Organ pedal'] = n2
# drums: the same events, with the same small changes of strength, placed on the grid
GMD = {'kick': 36, 'snare': 38, 'ch': 42, 'far': 41}; ev = []; n = 0
for g, v, vel in drum_events(): note(ev, 9, int(round(g * T)), 30, GMD[v], 20 + 107 * vel); n += 1
tracks.append(('Drums (kick 36, snare 38, closed hat 42, far knock 41)', ev)); counts['Drums'] = n
out = BUILD / 'score.mid'
with open(out, 'wb') as f:
    f.write(b'MThd' + struct.pack('>IHHH', 6, 1, len(tracks) + 1, PPQ) + track(TITLE, tempo))
    for name, ev in tracks: f.write(track(name, ev))
print(counts, '; tempo events', len(tempo) - 1)
