# Turns the drum patterns of the song file into hits: [drums ...] says what plays at each level, [layout] which level each bar gets.
import numpy as np
from .notation import Stroke
from .song import SONG
def drum_events():
    """-> sorted (sixteenths from the start of bar 1, voice, strength)"""
    ev = []; r = np.random.default_rng(21)
    def put(b, pos, v, vel, way=''):
        g = (b - 1) * SONG.bar + pos; vel = float(np.clip(vel * (1 + r.normal(0, SONG.loose)), SONG.quietest, 1.0)); step = lambda ms: ms * SONG.tempo / 15000          # milliseconds as sixteenths
        if way in ('d', 'z'):          # a drag: two soft strokes that lead in. A buzz: the stick is pressed down and bounces
            hand = np.random.default_rng([43, int(g * 48)]); rest = [(-64, .28), (-31, .34)] if way == 'd' else [(27 * i * .985 ** i, .62 * .8 ** i) for i in range(1, 7)]
            ev.extend((max(0.0, g + step(ms + hand.normal(0, 2.5))), v, Stroke(vel * k * hand.uniform(.85, 1.15), 'e' if way == 'd' else '')) for ms, k in rest); way = ''
        ev.append((g, v, Stroke(vel, way) if way else vel))
    def play(L, b, fill, i):          # i: which bar of the pattern, from 0
        if L['bars'] and b not in L['bars']: return
        taken = {s for s, _ in L['avoid'][i % len(L['avoid'])]} if L['avoid'] else ()
        for s, weight in L['cells'][i % len(L['cells'])][:L['first']]:
            if (fill and s >= L['limit']) or s in taken: continue
            for v, share in L['voices']: put(b, s, v, (1.0 if L['flat'] else weight) * L['scale'] * share, getattr(weight, 'way', ''))
    for b in range(1, SONG.bars + 1):
        level, i = SONG.drum_level(b); fill = b in SONG.fills
        if level is None: continue
        for L in SONG.drums[level]: play(L, b, fill, i)
        if fill:
            for L in SONG.drums.get('fill', ()): play(L, b, False, b - 1)
    for b, v, vel in SONG.once: put(b, 0, v, vel)
    return hands(sorted(ev)) if SONG.sound.get('snare') == 'tight' else sorted(ev)
def hands(ev):
    """gives every snare stroke a hand and a spot on the skin. In quick runs the hands take turns, and each has its own place, strength and lateness; the places wander, soft strokes lie further out, and hard ones catch some of the rim.
    With every stroke on the same spot, a run sounded like one sample getting louder"""
    r = np.random.default_rng(47); out = []; before = -99.0; left = True; place = [0.16, 0.34]; quick = 0.36 * SONG.tempo / 15
    for g, v, vel in ev:
        if v == 'snare':
            left = not left if g - before < quick else False; before = g; h = int(left); home = (0.16, 0.34)[h]; place[h] += 0.35 * (home - place[h]) + r.normal(0, 0.07); s = float(vel)
            spot = float(np.clip(place[h] + 0.45 * max(0.0, 0.6 - s) + r.normal(0, 0.05), 0.02, 0.8)); rim = float(r.uniform(0, 0.55) * np.clip((s - 0.6) / 0.35, 0, 1)); g = g + (r.normal(4.0, 2.0) * SONG.tempo / 15000 if left else 0.0)
            vel = Stroke(min(1.0, s * (r.normal(0.84, 0.05) if left else r.normal(1.0, 0.04))), getattr(vel, 'way', ''), spot, rim, left)
        out.append((g, v, vel))
    return sorted(out)
