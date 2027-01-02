# Tiny notation for two voices on a grid of sixteenths, and a counterpoint checker. numpy not needed.
# Token: name+octave, each '-' adds a sixteenth: "d5" = sixteenth, "d5-" = eighth, "d5---" = quarter. "r" = rest. "|" ignored.
import re
PC = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
def midi(tok):
    m = re.fullmatch(r'([a-g])([#bn]?)(-?\d)', tok)
    if not m: raise ValueError(tok)
    return PC[m.group(1)] + {'#': 1, 'b': -1, 'n': 0, '': 0}[m.group(2)] + 12 * (int(m.group(3)) + 1)
def name(p): return 'r' if p is None else NAMES[p % 12] + str(p // 12 - 1)
class Stroke(float):
    """the strength of a drum stroke that also knows how it is played: way is e, r, x, d or z (SONGS.md); spot is where the stick lands, from 0 in the middle to 1 at the rim; rim is how much of the rim it catches; left is the weaker hand"""
    def __new__(cls, v, way='', spot=None, rim=0.0, left=False): s = super().__new__(cls, v); s.way, s.spot, s.rim, s.left = way, spot, rim, left; return s
    def __repr__(self): return 'Stroke(%r, %r, %r, %r, %r)' % (float(self), self.way, self.spot, self.rim, self.left)          # kept.py compares what is printed
    def __reduce__(self): return Stroke, (float(self), self.way, self.spot, self.rim, self.left)
class Swell(float):
    """the strength of a note that grows or fades while it sounds: a number like any other, the average, that also knows its way: points, evenly spaced from the start of the note to its end"""
    def __new__(cls, points): s = super().__new__(cls, sum((a + b) / 2 for a, b in zip(points, points[1:])) / (len(points) - 1)); s.points = tuple(points); return s
    def __repr__(self): return 'Swell(%r)' % (self.points,)          # kept.py compares what is printed
    def __reduce__(self): return Swell, (self.points,)
    def times(self, k): return Swell([p * k for p in self.points])
    def rel(self): return tuple(p / self for p in self.points)          # against the average
    def part(self, a, b):
        """the swell of a piece of the note, from a to b (0 to 1)"""
        n = len(self.points) - 1
        def at(x): i = min(int(x * n), n - 1); return self.points[i] + (self.points[i + 1] - self.points[i]) * (x * n - i)
        return Swell([at(a + (b - a) * k / 8) for k in range(9)])
def parse(s): return parse_strong(s)[0]
def parse_strong(s): return parse_hand(s)[:2]
def parse_hand(s, slur=None):
    """-> list of (pitch or None, dur16), the strength of each: c5---:.6 is a quarter note at 0.6 of the usual, and what a pianist's hand adds to it: (the other notes of
    the chord, the notes crushed in before it). c4+e4+g4 is a chord, which goes by its highest note; d#5>e5 slips off d#5 onto e5. Last, what a bow does with it: (whether it is
    slurred to the note before, whether it is a hard pull, the note a trill goes to and from). (e5- d5-) is one stroke, ^e5- a hard one, f5~e5--- a trill on e5, and f5~d5~e5--- one that closes with
    a turn through d5. e5---:.4>.9 grows from 0.4 to 0.9. slur: how many notes the slur left open by the bar before has so far, or None -> also the same for the next bar"""
    out, strong, more, bows = [], [], [], []; held = False
    for tok in s.replace('|', ' ').split():
        if tok[0] == '(':
            if slur is not None: raise ValueError(tok + ' (a slur begins inside another one)')
            slur, tok = 0, tok[1:]
        ends = tok.endswith(')'); tok = tok[:-1] if ends else tok
        if ends and slur is None: raise ValueError(tok + ') (this slur has no beginning)')
        joined = bool(slur); slur = None if ends else slur if slur is None or not tok.strip('-') else slur + 1
        if not tok: continue
        if not tok.strip('-') and not out: held = True; out.append((None, len(tok))); strong.append(1.0); more.append(((), ())); bows.append((False, False, None)); continue          # at the start of a bar they hold on the last note of the bar before: song.py lengthens it
        if not tok.strip('-') and out: out[-1] = (out[-1][0], out[-1][1] + len(tok)); continue          # dashes on their own carry the last note on, across a | too
        tok, _, w = tok.partition(':')
        if w.endswith('-'): raise ValueError(tok + ':' + w + ' (the strength comes after the dashes: c5---:.6)')
        if w and not re.fullmatch(r'\d*\.?\d+(>\d*\.?\d+)*', w): raise ValueError(tok + ':' + w)
        strong.append(Swell([float(x) for x in w.split('>')]) if '>' in w else float(w) if w else 1.0); d = 1 + len(tok) - len(tok.rstrip('-')); t = tok.rstrip('-')
        m = re.fullmatch(r'(.+)\*(\d+)', t)          # d2*14: fourteen sixteenths, the same as d2 and thirteen dashes
        if m: t, d = m[1], int(m[2])
        hard = t[0] == '^'; *trill, t = t.lstrip('^').split('~')
        *crushed, t = t.split('>'); chord = [None] if t == 'r' and not crushed else sorted(midi(x) for x in t.split('+'))
        out.append((chord[-1], d)); more.append((tuple(chord[:-1]), tuple(midi(x) for x in crushed))); bows.append((joined, hard, tuple(midi(x) for x in trill) or None))
        if len(trill) > 2: raise ValueError(tok + ' (a trill has one note above, and perhaps one below: f5~d5~e5---)')
        if joined and (chord[-1] is None or len(out) - 1 > held and out[-2][0] is None): raise ValueError(tok + ' (a rest cannot be slurred)')
    return out, strong, more, bows, slur
def dur(ev): return sum(d for _, d in ev)
def tr(ev, steps, scale):
    """diatonic transposition by scale steps; scale = list of 7 pitch classes (tonic first). Notes outside the scale raise."""
    out = []
    for p, d in ev:
        if p is None: out.append((p, d)); continue
        pc = p % 12
        if pc not in scale: raise ValueError('not in scale: ' + name(p))
        k = scale.index(pc); base = p - pc           # C of that octave
        # absolute degree counted from the scale tonic below
        n = k + steps; octs, k2 = divmod(n, 7)
        q = base + scale[k2] + 12 * octs
        # keep ordering: the scale wraps past B, so fix octave by nearest to chromatic estimate
        est = p + steps * 12 / 7
        while q - est > 6: q -= 12
        while est - q > 6: q += 12
        out.append((q, d))
    return out
def chrom(ev, semis): return [(None if p is None else p + semis, d) for p, d in ev]
def remap(ev, frm, to):
    """move a line from one 7-note scale to another degree for degree (e.g. major -> minor), nearest octave"""
    out = []
    for p, d in ev:
        if p is None: out.append((p, d)); continue
        k = frm.index(p % 12); q = p - p % 12 + to[k]
        shift = (to[0] - frm[0]); est = p + shift if abs(shift) <= 6 else p + shift - 12 * (1 if shift > 0 else -1)
        while q - est > 6: q -= 12
        while est - q > 6: q += 12
        out.append((q, d))
    return out
def grid(ev):
    """-> (pitch per sixteenth, onset flag per sixteenth)"""
    g, on = [], []
    for p, d in ev:
        g += [p] * d; on += [p is not None] + [False] * (d - 1)
    return g, on
IC = {0: 'P8', 1: 'm2', 2: 'M2', 3: 'm3', 4: 'M3', 5: 'P4', 6: 'TT', 7: 'P5', 8: 'm6', 9: 'M6', 10: 'm7', 11: 'M7'}
CONS = {0, 3, 4, 7, 8, 9}
def check(up, lo, bar0=1, verbose=True, quiet_bars=()):
    gu, ou = grid(up); gl, ol = grid(lo)
    n = min(len(gu), len(gl)); flags = []
    def step(g, on, i):
        """is the note sounding at i approached and left by step (in its own voice)?"""
        a = i
        while a > 0 and not on[a]: a -= 1
        b = i + 1
        while b < len(g) and not on[b] and g[b] == g[i]: b += 1
        prev = g[a - 1] if a > 0 else None; nxt = g[b] if b < len(g) else None
        ok_in = prev is not None and 1 <= abs(g[i] - prev) <= 2
        ok_out = nxt is not None and 1 <= abs(g[i] - nxt) <= 2
        return ok_in, ok_out, (nxt - g[i]) if nxt is not None else None
    rows = []
    for i in range(n):
        u, l = gu[i], gl[i]
        bar, pos = bar0 + i // 16, i % 16
        txt = ''
        if u is not None and l is not None:
            iv = u - l; ic = iv % 12; txt = IC[ic] + ('' if iv >= 0 else '(X)')
            if iv < 0: flags.append((bar, pos, 'voices crossed'))
            if (ou[i] or ol[i]) and (ic not in CONS):
                strength = 'beat' if pos % 4 == 0 else ('eighth' if pos % 2 == 0 else 'weak')
                movers = [('upper', gu, ou)] * ou[i] + [('lower', gl, ol)] * ol[i]
                oks = []
                for nm, g, on in movers:
                    a, b, _ = step(g, on, i); oks.append(a and b or (b and strength == 'weak'))
                if strength == 'weak' and any(oks): pass                      # passing / neighbour on a weak sixteenth
                else:
                    # suspension: one voice held, must fall by step
                    held = None
                    if ou[i] and not ol[i]: held = ('lower', gl, ol)
                    if ol[i] and not ou[i]: held = ('upper', gu, ou)
                    note = f'{IC[ic]} on {strength}'
                    if held:
                        _, _, mv = step(held[1], held[2], i)
                        note += f'; {held[0]} held, then moves {mv}'
                    if all(oks) and oks: note += '; mover steps in and out (accented passing)'
                    flags.append((bar, pos, note))
            # consecutive perfects
            if i > 0 and gu[i - 1] is not None and gl[i - 1] is not None and u != gu[i - 1] and l != gl[i - 1]:
                pic = (gu[i - 1] - gl[i - 1]) % 12
                if pic == ic and ic in (0, 7) and (u - gu[i - 1]) * (l - gl[i - 1]) > 0:
                    flags.append((bar, pos, 'PARALLEL ' + IC[ic]))
            # perfects on successive beats
            if pos % 4 == 0 and i >= 4 and gu[i - 4] is not None and gl[i - 4] is not None and u != gu[i - 4] and l != gl[i - 4]:
                pic = (gu[i - 4] - gl[i - 4]) % 12
                if pic == ic and ic in (0, 7) and (u - gu[i - 4]) * (l - gl[i - 4]) > 0:
                    flags.append((bar, pos, 'perfects on successive beats: ' + IC[ic]))
            # direct fifth/octave on a beat by similar motion with a leap in the upper voice
            if pos % 4 == 0 and i > 0 and ic in (0, 7) and gu[i - 1] is not None and gl[i - 1] is not None:
                du, dl = u - gu[i - 1], l - gl[i - 1]
                if du * dl > 0 and abs(du) > 2 and (gu[i-1]-gl[i-1]) % 12 != ic: flags.append((bar, pos, 'direct ' + IC[ic] + ' (upper leaps)'))
        rows.append((bar, pos, name(u) if (u is None or ou[i]) else '.', name(l) if (l is None or ol[i]) else '.', txt))
    for nm, g, on in (('upper', gu, ou), ('lower', gl, ol)):
        last = None
        for i in range(len(g)):
            if on[i]:
                if last is not None:
                    lp = g[i] - last
                    if abs(lp) % 12 == 6 and abs(lp) < 12 or abs(lp) in (10, 11) or abs(lp) > 12:
                        flags.append((bar0 + i // 16, i % 16, f'{nm} leaps {lp} semitones'))
                last = g[i]
            elif g[i] is None: pass
    if verbose:
        for b in sorted(set(r[0] for r in rows)):
            if b in quiet_bars: continue
            rr = [r for r in rows if r[0] == b]
            print(f'bar {b:2d}  U ' + ' '.join(f'{r[2]:>4}' for r in rr)); print('        L ' + ' '.join(f'{r[3]:>4}' for r in rr)); print('          ' + ' '.join(f'{r[4]:>4}' for r in rr))
    for f in sorted(set(flags)): print('  FLAG bar %d pos %d: %s' % f)
    return flags
