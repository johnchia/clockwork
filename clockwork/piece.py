# The notes: three eight-bar tunes for a red and a blue glockenspiel, over organ chords with a pedal note, and the layout of the 112 bars.
from .notation import *

# The first tune, over D, B minor, G, A.
PA = ['d5- d5 e5 | f#5- a5- | r- a5- | f#5- r-',          # the hop, on D
     'b4- b4 c#5 | d5- f#5- | r- f#5- | d5- r-',         # the hop, a third lower, on B minor
     'g5- g5 a5 | b5- d6- | r- d6- | b5- r-',            # the hop, lifted onto G
     'c#6- a5- | e5- a5- | r- a5- | e5---']              # down the A chord, waiting
QA = ['f#5--- | d5- f#5- | a5 g5 f#5- | d5- e5 f#5',      # the answer: long note, then it fills the gaps the hop leaves
     'd5--- | b4- d5- | f#5 e5 d5- | b4- c#5 d5',
     'b5--- | g5- b5- | d6 c#6 b5- | g5- a5 b5',
     'e5- c#5- | e5- f#5- | g5- f#5- | g5- e5-']         # an arch over A, back to the start

# The first tune turned upside down: each bar mirrored about the third of its chord, so the hop falls where it climbed.
PV = ['a5- a5 g5 | f#5- d5- | r- d5- | f#5- r-',
      'f#5- f#5 e5 | d5- b4- | r- b4- | d5- r-',
      'd6- d6 c#6 | b5- g5- | r- g5- | b5- r-',
      'c#6- e5- | a5- e5- | r- e5- | a5---']
QV = ['f#5--- | a5- f#5- | d5 e5 f#5- | a5- g5 f#5',
      'd5--- | f#5- d5- | b4 c#5 d5- | f#5- e5 d5',
      'b5--- | d6- b5- | g5 a5 b5- | d6- c#6 b5',
      'a5- c#6- | a5- g5- | f#5- g5- | f#5- a5-']

# The second tune, for the middle, over B minor, G, D, A.
PB = ['f#5- d5- | b4 c#5 d5 e5 | f#5--- | d5- r-',       # second tune, first half: two falling notes, a run up, a held note; on B minor
      'd6- b5- | g5 a5 b5 c#6 | d6--- | b5- r-',         # the same, lifted onto G
      'a5- f#5- | d5 e5 f#5 g5 | a5--- | f#5- r-',       # and on D
      'c#6 b5 a5 g5 | f#5- e5- | a5- c#5- | e5---']      # a run down the A chord, waiting
QB = ['d5 c#5 b4 c#5 | d5--- | d5 c#5 d5 c#5 | b4- f#5 a5',   # second half: it wiggles where the first half stands still, and holds where that runs
      'b5 a5 g5 a5 | b5--- | b5 a5 b5 a5 | g5- a5 g5',
      'f#5 e5 d5 e5 | f#5--- | f#5 e5 f#5 e5 | d5- c#5 d5',
      'e5- c#5- | a4 b4 c#5 d5 | c#5- e5- | g5 f#5 e5-']
TUNE_A, TUNE_V, TUNE_B = ([parse(b) for b in t] for t in (PA + QA, PV + QV, PB + QB))        # eight bars each, at the blue bells' pitch

CH = {'D': 'a3 d4 f#4', 'Bm': 'b3 d4 f#4', 'G': 'b3 d4 g4', 'A': 'a3 c#4 e4'}
CHORDS_A = [[midi(n) for n in CH[c].split()] for c in ('D', 'Bm', 'G', 'A')]
CHORDS_B = [[midi(n) for n in CH[c].split()] for c in ('Bm', 'G', 'D', 'A')]
PEDAL_A = [midi(n) for n in ('d2', 'b2', 'g2', 'a2')]          # the root of each chord, held under it
PEDAL_B = [midi(n) for n in ('b2', 'g2', 'd2', 'a2')]

# ---------- who plays when. b = bar number from 1; None = the part rests ----------
NBARS = 112
def middle(b): return 49 <= b <= 72                                         # the second tune and its chords
def alone(b): return 81 <= b <= 88                                          # nothing under the bells
def blue_solo(b): return 17 <= b <= 24 or 65 <= b <= 72                     # the red bells rest and the blue ones have the tune
def lead_bar(b):
    """red bells: the lower octave"""
    if blue_solo(b): return None
    tune = TUNE_V if 25 <= b <= 40 else TUNE_B if middle(b) else TUNE_A
    return chrom(tune[(b - 1) % 8], -12)
def follow_bar(b):
    """blue bells: the upper octave, and only in its solos. In the second it is four bars behind, as if still chasing the red bells."""
    if not blue_solo(b): return None
    return TUNE_A[(b - 1) % 8] if b <= 24 else TUNE_B[(b - 5) % 8]
def chord_bar(b): return (CHORDS_B if middle(b) else CHORDS_A)[(b - 1) % 4] if 9 <= b <= 104 and not alone(b) else None
def pedal_bar(b):
    """the root held for the bar; in each A bar it steps to C sharp for the last eighth, leading into the next bar"""
    if not (9 <= b <= 104) or alone(b): return None
    p = (PEDAL_B if middle(b) else PEDAL_A)[(b - 1) % 4]; nxt = (PEDAL_B if middle(b + 1) else PEDAL_A)[b % 4]
    return [(p, 14), (midi('c#2') if nxt == midi('d2') else midi('c#3'), 2)] if (b - 1) % 4 == 3 else [(p, 16)]
def drum_pattern(b):
    """which level of the kit plays (a key into groove.LEVEL; 0 = none)"""
    for last, pat in ((4, 0), (8, 'ticks'), (20, 1), (34, 2), (48, 3), (54, 4), (64, 5), (72, 'ticks+'), (80, 5), (84, 0), (88, 'ticks'), (96, 5), (104, 1), (108, 'ticks'), (112, 0)):
        if b <= last: return pat

if __name__ == '__main__':
    import io, contextlib
    R, Bl, Pd = [], [], []
    for b in range(1, NBARS + 1):
        R += lead_bar(b) or [(None, 16)]; Bl += follow_bar(b) or [(None, 16)]; Pd += pedal_bar(b) or [(None, 16)]
    for nm, up in (('red bells', R), ('blue bells', Bl)):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): fl = check(up, Pd, verbose=False)
        kinds = {}
        for bar, pos, txt in fl:
            k = 'passing or neighbour note over the held pedal' if ('accented passing' in txt or 'weak' in txt) else ('seventh over the pedal in an A bar' if ('m7' in txt and (bar - 1) % 4 == 3) else '%d %d %s' % (bar, pos, txt))
            kinds[k] = kinds.get(k, 0) + 1
        print(nm, 'against the pedal:', kinds)
