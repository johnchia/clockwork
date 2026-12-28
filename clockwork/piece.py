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

# The bass, under B minor 9, G major 7, E minor 9, F sharp minor 7: it leaves the beats to the kick and answers in between.
BASS = [parse(b) for b in ('r- b1- | r b1 r f#1 | r- b1- | r a1 b1-', 'r- g1- | r g1 r d2 | r- g1- | r f#1 g1-',
                           'r- e1- | r e1 r b1 | r- e1- | r d2 e2-', 'r- f#1- | r f#1 r c#2 | r- f#1- | r- a1 a#1',
                           'r- b1- | r b1 r f#1 | r- b1- | r a1 b1-', 'r- g1- | r g1 r d2 | r- g1- | r f#1 g1-',
                           'r- e1- | r e1 r b1 | r- e1- | r d2 e2-', 'r- f#1- | r f#1 r c#2 | e2- c#2- | a1- a#1-')]      # the eighth bar walks up into the next round

# ---------- who plays when. b = bar number from 1; None = the part rests ----------
# DEEP HOUSE, STEP 1: a 16-bar loop of the groove. The full layout follows once the loops are approved.
NBARS = 16
ENDING = False                                                              # whether the last chord is rolled after the final bar
def lead_bar(b): return None
def follow_bar(b): return None
def chord_bar(b): return None
def pedal_bar(b): return None
def bass_bar(b): return BASS[(b - 1) % 8] if b >= 9 else None
def drum_pattern(b):
    """which level of the kit plays (a key into groove.LEVEL; 0 = none)"""
    return 'start' if b <= 4 else 'clap' if b <= 8 else 'full'
SECTIONS = (('kick and hats', 1, 4), ('clap', 5, 8), ('bass', 9, 16))      # name, first bar, last bar; the last-named fullest one is where levels are read
FULLEST = 'bass'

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
