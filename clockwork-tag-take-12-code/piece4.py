# Take 4: take 3, plus a variation of the first tune (the tune turned upside down) for the first stretch,
# a time round where the blue box has the tune alone, and near the end a time round for the two boxes with nothing under them.
from notation import *
import piece3 as A3
TUNE_A, TUNE_B, BASS_A, BASS_B, CHORDS_A, CHORDS_B = A3.TUNE_A, A3.TUNE_B, A3.BASS_A, A3.BASS_B, A3.CHORDS_A, A3.CHORDS_B
# Each bar of the first tune mirrored about the third of its chord: root and fifth change places, so the hop falls where it climbed.
PV = ['a5- a5 g5 | f#5- d5- | r- d5- | f#5- r-',
      'f#5- f#5 e5 | d5- b4- | r- b4- | d5- r-',
      'd6- d6 c#6 | b5- g5- | r- g5- | b5- r-',
      'c#6- e5- | a5- e5- | r- e5- | a5---']
QV = ['f#5--- | a5- f#5- | d5 e5 f#5- | a5- g5 f#5',
      'd5--- | f#5- d5- | b4 c#5 d5- | f#5- e5 d5',
      'b5--- | d6- b5- | g5 a5 b5- | d6- c#6 b5',
      'a5- c#6- | a5- g5- | f#5- g5- | f#5- a5-']
TUNE_V = [parse(b) for b in PV + QV]
NBARS = 112
def which(b):
    """which tune is current in bar b"""
    if 25 <= b <= 40: return TUNE_V
    if 49 <= b <= 72: return TUNE_B
    return TUNE_A
def middle(b): return 49 <= b <= 72
def lead_bar(b):
    if 17 <= b <= 24 or 65 <= b <= 72: return None                       # the red box rests; the blue box has the tune
    return which(b)[(b - 1) % 8]
def follow_bar(b):
    if 17 <= b <= 24: return chrom(TUNE_A[(b - 1) % 8], -12)               # the blue box takes the tune by itself
    for a, z in ((29, 40), (45, 48), (53, 72), (77, 100)):                 # then it follows four bars late; it waits four bars whenever the tune changes
        if a <= b <= z: return chrom(which(b)[(b - 5) % 8], -12)
    return None
def alone(b): return 81 <= b <= 88                                          # the two boxes with nothing under them
def bass_bar(b): return (BASS_B if middle(b) else BASS_A)[(b - 1) % 4] if 25 <= b <= 96 and not alone(b) else None
def chord_bar(b): return (CHORDS_B if middle(b) else CHORDS_A)[(b - 1) % 4] if 17 <= b <= 104 and not alone(b) else None
def drum_pattern(b):
    for last, pat in ((4, 0), (8, 'ticks'), (20, 1), (34, 2), (48, 3), (54, 4), (64, 5), (72, 'ticks+'), (80, 5), (84, 0), (88, 'ticks'), (96, 5), (104, 1), (108, 'ticks'), (112, 0)):
        if b <= last: return pat
if __name__ == '__main__':
    import sys
    cat = lambda bars: sum(bars, []); low = lambda bars: chrom(cat(bars), -12); v = '-v' in sys.argv
    print('--- variation: first half above, second half below'); check(cat(TUNE_V[:4]), low(TUNE_V[4:]), verbose=v)
    print('--- variation: second half above, first half below'); check(cat(TUNE_V[4:]), low(TUNE_V[:4]), verbose=v)
    for nm, up in (('lead first half', cat(TUNE_V[:4])), ('lead second half', cat(TUNE_V[4:])), ('follower first half', low(TUNE_V[:4])), ('follower second half', low(TUNE_V[4:]))):
        print('--- held bass under variation,', nm); check(up, cat(BASS_A), verbose=False)
    U, L, B = [], [], []
    for b in range(1, NBARS + 1):
        U += lead_bar(b) or [(None, 16)]; L += follow_bar(b) or [(None, 16)]; B += bass_bar(b) or [(None, 16)]
    print('--- whole performance, red box against blue box'); check(U, L, verbose=False)
    print('--- whole performance, red box against bass (flags other than passing notes and sevenths over a held bass)')
    fl = check(U, B, verbose=False)
