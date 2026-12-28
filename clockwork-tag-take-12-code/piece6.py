# Take 6: take 5 without the bass line. The chords reach down into the bass register instead, like an organ with its pedals:
# under each chord the root is held for the whole bar. The chords start fading in at bar 9; the pedal notes arrive at bar 25.
from notation import *
import piece5 as A5
TUNE_A, TUNE_B, TUNE_V, CHORDS_A, CHORDS_B = A5.TUNE_A, A5.TUNE_B, A5.TUNE_V, A5.CHORDS_A, A5.CHORDS_B
PEDAL_A = [midi(n) for n in ('d2', 'b2', 'g2', 'a2')]          # the root of D, B minor, G, A
PEDAL_B = [midi(n) for n in ('b2', 'g2', 'd2', 'a2')]          # and of B minor, G, D, A for the second tune
NBARS = 112
which, middle, alone, drum_pattern, lead_bar, follow_bar = A5.which, A5.middle, A5.alone, A5.drum_pattern, A5.lead_bar, A5.follow_bar
def bass_bar(b): return None
def chord_bar(b): return (CHORDS_B if middle(b) else CHORDS_A)[(b - 1) % 4] if 9 <= b <= 104 and not alone(b) else None
def pedal_bar(b):
    """-> list of (pitch, sixteenths): the root held for the bar; in each A bar the pedal steps up to C sharp for the last eighth, leading into the next bar"""
    if not (25 <= b <= 104) or alone(b): return None
    p = (PEDAL_B if middle(b) else PEDAL_A)[(b - 1) % 4]
    nxt = (PEDAL_B if middle(b + 1) else PEDAL_A)[b % 4]                    # C sharp just below a D, or just above a B
    return [(p, 14), (midi('c#2') if nxt == midi('d2') else midi('c#3'), 2)] if (b - 1) % 4 == 3 else [(p, 16)]
if __name__ == '__main__':
    R, Bl, Pd = [], [], []
    for b in range(1, NBARS + 1):
        R += lead_bar(b) or [(None, 16)]; Bl += follow_bar(b) or [(None, 16)]; Pd += pedal_bar(b) or [(None, 16)]
    for nm, up in (('red box', R), ('blue box', Bl)):
        fl = check(up, Pd, verbose=False) if False else None
    import io, contextlib
    for nm, up in (('red box', R), ('blue box', Bl)):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): fl = check(up, Pd, verbose=False)
        kinds = {}
        for bar, pos, txt in fl:
            k = 'passing or neighbour note over the held pedal' if ('accented passing' in txt or 'weak' in txt) else ('seventh over the pedal in an A bar' if ('m7' in txt and (bar - 1) % 4 == 3) else txt)
            kinds[k] = kinds.get(k, 0) + 1
        print(nm, 'against the pedal:', kinds)
