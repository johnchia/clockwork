# Take 5: take 4 with the two boxes' octaves swapped (the red box, which leads, now plays the lower octave; the blue box,
# four bars behind, the upper one) and a bass that reaches down to D2 and moves between root and third.
from notation import *
import piece4 as A4
TUNE_A, TUNE_B, TUNE_V, CHORDS_A, CHORDS_B = A4.TUNE_A, A4.TUNE_B, A4.TUNE_V, A4.CHORDS_A, A4.CHORDS_B
BASS_A = [parse(b) for b in ('d3----- d2----- | d2- r a2',        # D: root, the octave below, a step up into the next bar
                             'b2----- b2- d3--- | d3- r-',        # B minor: root, then up to the third on beat 3, in the gap the hop leaves
                             'g2----- g2- b2--- | b2- r-',        # G: the same shape
                             'a2----- a2----- | a2- c#3-')]       # A: held, then the leading note back to D
BASS_B = [parse(b) for b in ('b2----- b2- d3--- | d3- r-', 'g2----- g2- b2--- | b2- r-', 'd3----- d2----- | d2---', 'a2----- a2----- | a2- c#3-')]
NBARS = 112
which, middle, alone, drum_pattern = A4.which, A4.middle, A4.alone, A4.drum_pattern
def lead_bar(b):                 # red box: the lower octave now
    bar = A4.lead_bar(b); return None if bar is None else chrom(bar, -12)
def follow_bar(b):               # blue box: the upper octave now
    bar = A4.follow_bar(b); return None if bar is None else chrom(bar, +12)
def bass_bar(b): return (BASS_B if middle(b) else BASS_A)[(b - 1) % 4] if 25 <= b <= 96 and not alone(b) else None
def chord_bar(b): return A4.chord_bar(b)
if __name__ == '__main__':
    R, Bl, Ba = [], [], []
    for b in range(1, NBARS + 1):
        R += lead_bar(b) or [(None, 16)]; Bl += follow_bar(b) or [(None, 16)]; Ba += bass_bar(b) or [(None, 16)]
    keep = lambda fl: [f for f in fl if 'accented passing' not in f[2]]
    print('--- whole performance: blue box (upper) against red box (lower)'); f1 = check(Bl, R, verbose=False)
    print('--- whole performance: red box against bass'); f2 = check(R, Ba, verbose=False)
    print('--- whole performance: blue box against bass'); f3 = check(Bl, Ba, verbose=False)
    lo = min(p for p, d in Ba if p); hi = max(p for p, d in Ba if p); print('bass range', name(lo), 'to', name(hi), '; red', name(min(p for p, d in R if p)), 'to', name(max(p for p, d in R if p)), '; blue', name(min(p for p, d in Bl if p)), 'to', name(max(p for p, d in Bl if p)))
