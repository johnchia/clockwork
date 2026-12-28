# Take 7: take 6's notes. The organ chords and their pedal both come in at bar 9, at full level, with no fade. (The level changes are in synth7.py and mix7.py.)
from piece6 import *
import piece6 as A6
def pedal_bar(b):
    if not (9 <= b <= 104) or alone(b): return None
    p = (PEDAL_B if middle(b) else PEDAL_A)[(b - 1) % 4]; nxt = (PEDAL_B if middle(b + 1) else PEDAL_A)[b % 4]
    return [(p, 14), (midi('c#2') if nxt == midi('d2') else midi('c#3'), 2)] if (b - 1) % 4 == 3 else [(p, 16)]
if __name__ == '__main__':
    import io, contextlib
    R, Bl, Pd = [], [], []
    for b in range(1, NBARS + 1):
        R += lead_bar(b) or [(None, 16)]; Bl += follow_bar(b) or [(None, 16)]; Pd += pedal_bar(b) or [(None, 16)]
    for nm, up in (('red box', R), ('blue box', Bl)):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): fl = check(up, Pd, verbose=False)
        kinds = {}
        for bar, pos, txt in fl:
            k = 'passing or neighbour note over the held pedal' if ('accented passing' in txt or 'weak' in txt) else ('seventh over the pedal in an A bar' if ('m7' in txt and (bar - 1) % 4 == 3) else '%d %d %s' % (bar, pos, txt))
            kinds[k] = kinds.get(k, 0) + 1
        print(nm, 'against the pedal:', kinds)
