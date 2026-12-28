# The drum patterns: a steady kick, a clap on two and four, an open hat between the beats, and light ticks and ghost notes that keep changing.
import numpy as np
from . import piece
# Two wheels of one-bar cells (sixteenth-note steps), of different lengths, so the small notes take a while to repeat over the steady beat.
TICK_WHEEL = ((0, 3, 4, 7, 8, 11, 12, 15), (0, 1, 4, 7, 8, 9, 12, 15), (0, 3, 4, 5, 8, 11, 12, 13))
GHOST_WHEEL = ((7, 10), (3, 15), (7, 9), (6, 11), (15,))
#  what plays at each level of the layout (piece.drum_pattern), and how strongly
LEVEL = {'ticks': dict(tick=0.4),
         'start': dict(kick=0.95, tick=0.38),
         'clap': dict(kick=0.95, tick=0.42, clap=0.8, open=0.42),
         'full': dict(kick=0.95, tick=0.45, clap=0.85, open=0.5, ghost=0.2)}
FILL_EVERY = 8                         # the last bar of every eight ends with the snare tapping out the tune's hop, and the kick steps aside for it
def drum_events():
    """-> sorted (sixteenths from the start of bar 1, voice, strength)"""
    ev = []; r = np.random.default_rng(21)
    def put(b, pos, v, vel): ev.append(((b - 1) * 16 + pos, v, float(np.clip(vel * (1 + r.normal(0, 0.06)), 0.03, 1.0))))
    for b in range(1, piece.NBARS + 1):
        pid = piece.drum_pattern(b)
        if pid == 0: continue
        L = LEVEL[pid]; fill = b % FILL_EVERY == 0
        for s in (0, 4, 8, 12):
            if 'kick' in L and not (fill and s == 12): put(b, s, 'kick', L['kick'])
        for s in TICK_WHEEL[b % 3]: put(b, s, 'ch', L['tick'] * (1.0 if s % 4 == 3 else 0.6 if s % 4 == 0 else 0.75))
        for s in (2, 6, 10, 14):
            if 'open' in L: put(b, s, 'oh', L['open'] * (1.0 if s in (2, 10) else 0.9))
            else: put(b, s, 'ch', L['tick'] * 1.3)
        for s in (4, 12):
            if 'clap' in L: put(b, s, 'clap', L['clap']); put(b, s, 'snare', L['clap'] * 0.4)
        for s in GHOST_WHEEL[b % 5]:
            if 'ghost' in L and not (fill and s > 7): put(b, s, 'snare', L['ghost'])
        if fill:
            for s, a in ((8, 0.3), (10, 0.22), (11, 0.28), (14, 0.45)): put(b, s, 'snare', a)
    for b in piece.CRASH_AT: put(b, 0, 'crash', 0.7)
    for b in piece.SWELL_INTO: put(b, 0, 'swell', 0.8)
    return sorted(ev)
