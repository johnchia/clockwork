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

# The new chords: each a third below the old one, which makes the old chord its upper part. Voiced close together so they barely move.
STABS_A = [[midi(n) for n in c.split()] for c in ('a3 c#4 d4 f#4', 'a3 b3 d4 f#4', 'g3 b3 d4 f#4', 'a3 c#4 e4 f#4')]      # B minor 9, G major 9, E minor 9, F sharp minor 7
STAB_A9 = [midi(n) for n in ('g3', 'b3', 'c#4', 'e4')]              # A9, in place of F sharp minor 7 where the tune has a G
STAB_RHYTHM = (((2, 2), (9, 1), (14, 2)), ((2, 2), (7, 1), (10, 2)))
# The bass, under B minor 9, G major 7, E minor 9, F sharp minor 7: it leaves the beats to the kick and answers in between.
BASS = [parse(b) for b in ('r- b1- | r b1 r f#1 | r- b1- | r a1 b1-', 'r- g1- | r g1 r d2 | r- g1- | r f#1 g1-',
                           'r- e1- | r e1 r b1 | r- e1- | r d2 e2-', 'r- f#1- | r f#1 r c#2 | r- f#1- | r- a1 a#1',
                           'r- b1- | r b1 r f#1 | r- b1- | r a1 b1-', 'r- g1- | r g1 r d2 | r- g1- | r f#1 g1-',
                           'r- e1- | r e1 r b1 | r- e1- | r d2 e2-', 'r- a1- | r a1 r e2 | g2- e2- | a1- a#1-')]      # the eighth bar walks up into the next round
BASS_A9 = parse('r- a1- | r a1 r e2 | r- a1- | r- a1 a#1')
BASS_STAY = {3: parse('r- f#1- | r f#1 r c#2 | r- f#1- | r e1 f#1-'), 'A9': parse('r- a1- | r a1 r e2 | r- a1- | r g1 a1-')}      # for a chord that lasts another bar: no walk to the next

# ---------- who plays when. b = bar number from 1; None = the part rests ----------
# DEEP HOUSE, STEP 2: a 16-bar loop with the Rhodes, stabs and glockenspiel. The full layout follows once this is approved.
NBARS = 24
ENDING = False                                                              # whether the last chord is rolled after the final bar
SPREAD = 2                                                                  # how many bars each written bar of the tune and chords takes: 2 = half speed
def spread(tune):
    """the tune with every note SPREAD times as long, cut into bars again"""
    ev = [(p, d * SPREAD) for bar in tune for p, d in bar]; bars = [[]]
    for p, d in ev:
        if dur(bars[-1]) == 16: bars.append([])
        assert dur(bars[-1]) + d <= 16, 'a note crosses a bar line'
        bars[-1].append((p, d))
    return bars
SLOW_A = spread(TUNE_A); LAG = 4 * SPREAD                                   # LAG: how many bars the glockenspiel follows behind
def written(b): return (b - 1) // SPREAD                                    # which written bar bar b belongs to, from 0
def moving_on(b): return b % SPREAD == 0                                    # the last bar before the chord changes
def keys_bar(b): return chrom(SLOW_A[(b - 1) % len(SLOW_A)], -12)           # Rhodes: the red tune
def lead_bar(b): return None                                                # glockenspiel, lower part
def follow_bar(b): return SLOW_A[(b - 1 - LAG) % len(SLOW_A)] if b >= 9 else None           # glockenspiel, upper part: the tune four bars behind the Rhodes
def chord_bar(b): return None
def pedal_bar(b): return None
def on_a9(b): return written(b) % 8 == 7 or (written(b) % 4 == 3 and follow_bar(b) is not None)      # the bars where the tune, or the tune four bars behind, has its G
def stab_bar(b):
    """-> (chord, its rhythm: (sixteenth, length) pairs)"""
    return STAB_A9 if on_a9(b) else STABS_A[written(b) % 4], STAB_RHYTHM[(b - 1) % 2]
def stab_bright(b): return 500.0 * (1500.0 / 500.0) ** min(1, (b - 1) / 12)  # Hz: the filter opens over the first twelve bars
def bass_bar(b):
    w = written(b)
    if not moving_on(b) and w % 4 == 3: return BASS_STAY['A9' if on_a9(b) else 3]
    return BASS_A9 if on_a9(b) and w % 8 != 7 else BASS[w % 8]
def drum_pattern(b):
    """which level of the kit plays (a key into groove.LEVEL; 0 = none)"""
    return 'clap' if b <= 2 else 'full'
SECTIONS = (('Rhodes', 1, 8), ('+ glockenspiel', 9, 24))                    # name, first bar, last bar
FULLEST = '+ glockenspiel'                                                  # the section where levels are read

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
