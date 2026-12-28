# The drum patterns. A light, busy kit: syncopated kick, a snare never on a steady backbeat, ghost runs, a different pattern every bar.
import numpy as np
from . import piece
# Three wheels, one per voice, each a ring of one-bar cells (sixteenth-note steps; .5 is a thirty-second).
# The kick wheel has 6 cells, the snare wheel 5, the hat wheel 4, and each turns one cell per bar,
# so the three line up the same way only every 60 bars: the beat never settles into a loop.
KICK_WHEEL = ((0, 3, 10), (0, 6, 7, 13), (0, 5, 8, 11), (2, 3, 9, 14), (0, 7, 10, 11, 14), (0, 1, 6, 12, 15))
SNARE_WHEEL = ((6, 13), (3, 11), (5, 14), (4, 9, 15), (7, 10))
HAT_WHEEL = (((0, 2, 4, 6, 7, 8, 10, 12, 14, 15), (2, 10)), ((0, 2, 3, 4, 6, 8, 10, 11, 12, 14), (6, 14)),
             ((0, 1, 2, 4, 6, 8, 9, 10, 12, 13, 14), (4, 13)), ((0, 2, 4, 5, 6, 8, 10, 12, 13, 14, 15), (0, 8)))
#  how much of each wheel plays at each level of the layout (piece.drum_pattern)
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
    """-> sorted (sixteenths from the start of bar 1, voice, strength)"""
    ev = []; r = np.random.default_rng(21)
    def put(b, pos, v, vel): ev.append(((b - 1) * 16 + pos, v, float(np.clip(vel * (1 + r.normal(0, 0.08)), 0.05, 1.0))))
    for b in range(1, piece.NBARS + 1):
        pid = piece.drum_pattern(b)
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
