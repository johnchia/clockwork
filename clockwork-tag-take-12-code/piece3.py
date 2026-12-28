# Take 3: take 2's round, plus a second tune for the middle that starts on B minor, held bass notes, and chords for a pad.
from notation import *
import piece2 as A2
TUNE_A = A2.TUNE                                         # the first tune, unchanged: the hop and its answer, over D, B minor, G, A
PB = ['f#5- d5- | b4 c#5 d5 e5 | f#5--- | d5- r-',       # second tune, first half: two falling notes, a run up, a held note; on B minor
      'd6- b5- | g5 a5 b5 c#6 | d6--- | b5- r-',         # the same, lifted onto G
      'a5- f#5- | d5 e5 f#5 g5 | a5--- | f#5- r-',       # and on D
      'c#6 b5 a5 g5 | f#5- e5- | a5- c#5- | e5---']      # a run down the A chord, waiting
QB = ['d5 c#5 b4 c#5 | d5--- | d5 c#5 d5 c#5 | b4- f#5 a5',   # second half: it wiggles where the first half stands still, and holds where that runs
      'b5 a5 g5 a5 | b5--- | b5 a5 b5 a5 | g5- a5 g5',
      'f#5 e5 d5 e5 | f#5--- | f#5 e5 f#5 e5 | d5- c#5 d5',
      'e5- c#5- | a4 b4 c#5 d5 | c#5- e5- | g5 f#5 e5-']
TUNE_B = [parse(b) for b in PB + QB]
BASS_A = [parse(b) for b in ('d3----- d3----- | d3- r c#3', 'b2----- b2----- | b2- r a2', 'g2----- g2----- | g2---', 'a2----- a2----- | a2- c#3-')]   # held now: long, long, short
BASS_B = [parse(b) for b in ('b2----- b2----- | b2- r a2', 'g2----- g2----- | g2---', 'd3----- d3----- | d3- r b2', 'a2----- a2----- | a2- c#3-')]
CH = {'D': 'a3 d4 f#4', 'Bm': 'b3 d4 f#4', 'G': 'b3 d4 g4', 'A': 'a3 c#4 e4'}
CHORDS_A = [[midi(n) for n in CH[c].split()] for c in ('D', 'Bm', 'G', 'A')]
CHORDS_B = [[midi(n) for n in CH[c].split()] for c in ('Bm', 'G', 'D', 'A')]
NBARS = 112
def middle(b): return 49 <= b <= 72                                       # the bars where the second tune and its chords play
def lead_bar(b):
    if 65 <= b <= 72: return None                                         # the lead box sits out; the low box has the tune
    return (TUNE_B if middle(b) else TUNE_A)[(b - 1) % 8]
def follow_bar(b):
    """the same tune four bars late, an octave down. It waits four bars whenever the tune changes, so the new tune is heard alone first."""
    if 37 <= b <= 48 or 77 <= b <= 100: return chrom(TUNE_A[(b - 5) % 8], -12)
    if 53 <= b <= 72: return chrom(TUNE_B[(b - 5) % 8], -12)
    return None
def bass_bar(b): return (BASS_B if middle(b) else BASS_A)[(b - 1) % 4] if 25 <= b <= 96 else None
def chord_bar(b): return (CHORDS_B if middle(b) else CHORDS_A)[(b - 1) % 4] if 17 <= b <= 104 else None
def drum_pattern(b):
    for last, pat in ((4, 0), (8, 'ticks'), (20, 1), (34, 2), (48, 3), (54, 4), (64, 5), (72, 'ticks+'), (88, 5), (96, 3), (104, 1), (108, 'ticks'), (112, 0)):
        if b <= last: return pat
if __name__ == '__main__':
    cat = lambda bars: sum(bars, []); low = lambda bars: chrom(cat(bars), -12)
    print('--- second tune: first half above, second half below'); check(cat(TUNE_B[:4]), low(TUNE_B[4:]), verbose='-v' in sys.argv if (sys := __import__('sys')) else False)
    print('--- second tune: second half above, first half below'); check(cat(TUNE_B[4:]), low(TUNE_B[:4]), verbose='-v' in sys.argv)
    for tn, T, B in (('first tune', TUNE_A, BASS_A), ('second tune', TUNE_B, BASS_B)):
        for nm, up in (('lead first half', cat(T[:4])), ('lead second half', cat(T[4:])), ('follower first half', low(T[:4])), ('follower second half', low(T[4:]))):
            print('--- held bass under', tn, nm); check(up, cat(B), verbose=False)
    print('--- joins, whole performance, lead against follower'); 
    U, L = [], []
    for b in range(1, NBARS + 1):
        U += lead_bar(b) or [(None, 16)]; L += follow_bar(b) or [(None, 16)]
    check(U, L, verbose=False)
    print('--- whole performance, lead against bass'); L = []
    for b in range(1, NBARS + 1): L += bass_bar(b) or [(None, 16)]
    check(U, L, verbose=False)
