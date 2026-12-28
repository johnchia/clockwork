# Take 2: few ideas, loops that never change, parts revealed one at a time.
# One eight-bar tune. Its first half (P) and second half (Q) fit together either way up, so the tune can chase itself
# four bars behind, an octave lower: a round for two combs. Under it a four-bar bass and four block chords, one a bar.
from notation import *
P = ['d5- d5 e5 | f#5- a5- | r- a5- | f#5- r-',          # the hop, on D
     'b4- b4 c#5 | d5- f#5- | r- f#5- | d5- r-',         # the hop, a third lower, on B minor
     'g5- g5 a5 | b5- d6- | r- d6- | b5- r-',            # the hop, lifted onto G
     'c#6- a5- | e5- a5- | r- a5- | e5---']              # down the A chord, waiting
Q = ['f#5--- | d5- f#5- | a5 g5 f#5- | d5- e5 f#5',      # the answer: long note, then it fills the gaps the hop leaves
     'd5--- | b4- d5- | f#5 e5 d5- | b4- c#5 d5',
     'b5--- | g5- b5- | d6 c#6 b5- | g5- a5 b5',
     'e5- c#5- | e5- f#5- | g5- f#5- | g5- e5-']         # an arch over A, back to the start
TUNE = [parse(b) for b in P + Q]                          # eight bars, at the lead comb's pitch
BASS = [parse(b) for b in ('d3--- | r- d3- | r--- | d3- r c#3', 'b2--- | r- b2- | r--- | b2- r a2',
                           'g2--- | r- g2- | r--- | g2- r-', 'a2--- | r- a2- | r--- | a2- c#3-')]     # roots, with a step down into the next bar
CHORDS = [[midi(n) for n in c.split()] for c in ('a3 d4 f#4', 'b3 d4 f#4', 'b3 d4 g4', 'a3 c#4 e4')]     # D, B minor, G, A: one a bar
NBARS = 112
def lead_bar(b): return TUNE[(b - 1) % 8] if (b <= 48 or b >= 57) else None                 # b = bar number from 1
def follow_bar(b): return chrom(TUNE[(b - 5) % 8], -12) if 37 <= b <= 100 else None           # the same tune, four bars late, an octave down
def bass_bar(b): return BASS[(b - 1) % 4] if (25 <= b <= 72 or 81 <= b <= 96) else None
def chord_bar(b): return CHORDS[(b - 1) % 4] if 17 <= b <= 104 else None
def drum_pattern(b):
    """which of the two-bar patterns plays in bar b (0 = none). The changes do not line up with the entries above."""
    for last, pat in ((4, 0), (8, 'ticks'), (20, 1), (34, 2), (48, 3), (58, 4), (72, 5), (80, 'ticks+'), (88, 5), (96, 3), (104, 1), (108, 'ticks'), (112, 0)):
        if b <= last: return pat
if __name__ == '__main__':
    cat = lambda bars: sum(bars, [])
    low = lambda bars: chrom(cat(bars), -12)
    print('--- first half above, second half below (bars 1-4 of the tune over bars 5-8 an octave down)'); check(cat(TUNE[:4]), low(TUNE[4:]), verbose=True)
    print('--- second half above, first half below'); check(cat(TUNE[4:]), low(TUNE[:4]), verbose=True)
    for nm, up in (('lead first half', cat(TUNE[:4])), ('lead second half', cat(TUNE[4:])), ('follower first half', low(TUNE[:4])), ('follower second half', low(TUNE[4:]))):
        print('--- bass under', nm); check(up, cat(BASS), verbose=False)
    print('--- the tune looping into itself (bar 8 into bar 1)'); check(cat(TUNE[7:] + TUNE[:1]), low(TUNE[3:5]), verbose=False)
