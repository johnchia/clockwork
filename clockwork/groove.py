# Turns the drum patterns of the song file into hits: [drums ...] says what plays at each level, [layout] which level each bar gets.
import numpy as np
from .song import SONG
def drum_events():
    """-> sorted (sixteenths from the start of bar 1, voice, strength)"""
    ev = []; r = np.random.default_rng(21)
    def put(b, pos, v, vel): ev.append(((b - 1) * SONG.bar + pos, v, float(np.clip(vel * (1 + r.normal(0, SONG.loose)), SONG.quietest, 1.0))))
    def play(L, b, fill, i):          # i: which bar of the pattern, from 0
        if L['bars'] and b not in L['bars']: return
        taken = {s for s, _ in L['avoid'][i % len(L['avoid'])]} if L['avoid'] else ()
        for s, weight in L['cells'][i % len(L['cells'])][:L['first']]:
            if (fill and s >= L['limit']) or s in taken: continue
            for v, share in L['voices']: put(b, s, v, (1.0 if L['flat'] else weight) * L['scale'] * share)
    for b in range(1, SONG.bars + 1):
        level, i = SONG.drum_level(b); fill = b in SONG.fills
        if level is None: continue
        for L in SONG.drums[level]: play(L, b, fill, i)
        if fill:
            for L in SONG.drums.get('fill', ()): play(L, b, False, b - 1)
    for b, v, vel in SONG.once: put(b, 0, v, vel)
    return sorted(ev)
