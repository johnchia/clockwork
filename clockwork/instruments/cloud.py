# The chord that hides a tune. The ear notices a note that was missing from a chord and comes back with it, even if it is no louder than the rest.
# Every strike of the same notes is the same sound to the last bit. When the overtones ran on from strike to strike, close notes drifted in and out of step, and an unchanged chord threw up notes of its own.
# For the same reason each note is one steady tone: several a few cents apart, as in a choir, are heard as a slow tremolo.
import numpy as np
from ..dsp import SR
OVERTONES = dict(organ=(1, 0.14, 0.07, 0.02), voices=(1, 0.16, 0.10, 0.06, 0.04, 0.03, 0.02))          # few and weak: they would cover the notes an octave up
BRIGHT = (1, 0.6, 0.45, 0.3, 0.2, 0.12, 0.08)          # what a note of the tune can move towards, so that it stands apart from the chord
def cloud_note(p, dur, sound, sings=False, bright=0.0):
    """one note of one strike -> mono. It leaves a gap of 30 ms before the next. sings: a note of the tune, held over several strikes"""
    n = int(dur * SR); t = np.arange(n) / SR; f = 440 * 2 ** ((p - 69) / 12); rise, fall = (0.018, 0.04) if sound == 'organ' else (0.06, 0.15); y = np.zeros(n)
    if sings: rise, fall = rise + (0.012 - rise) * min(1, bright / 0.6), min(0.25, dur / 3)          # the brighter, the sharper its start: at .6 it is an instrument of its own, at 0 one of the chord
    turn = 2 * np.pi * f * (t + (0.0035 / (2 * np.pi * 5.2) * np.clip((t - 0.25) / 0.5, 0, 1) * np.sin(2 * np.pi * 5.2 * t) if sings and sound == 'voices' else 0))          # a singer who holds a note begins to shake it a little
    own = OVERTONES[sound] + (0,) * (len(BRIGHT) - len(OVERTONES[sound]))
    for k, a in enumerate((x + (z - x) * bright for x, z in zip(own, BRIGHT)) if bright else OVERTONES[sound], 1): y += a * np.sin(k * turn + p * k)
    round_ = lambda x: np.sin(np.pi / 2 * np.clip(x, 0, 1)) ** 2          # with straight edges the pulse sounded like a gate opening and closing
    return y * 10 ** (-(3 if sound == 'organ' else 4) * (p - 64) / 240) * round_(t / rise) * round_((dur - 0.03 - t) / fall) * (0.75 + 0.25 * np.exp(-t / 0.12))
def breath(n, beat, hold):
    """what the pulse does to a note that is held over it: 1 leaves it alone, 0 lets it go as silent between the strikes as the rest of the chord. n samples, beat seconds from strike to strike"""
    t = np.arange(n) / SR % beat; return hold + (1 - hold) * np.sin(np.pi / 2 * np.clip(t / 0.06, 0, 1)) ** 2 * np.sin(np.pi / 2 * np.clip((beat - 0.03 - t) / 0.15, 0, 1)) ** 2
