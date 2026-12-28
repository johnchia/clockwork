# The invention, bar by bar. U = upper voice, L = lower voice. One string per bar (16 sixteenths each).
from notation import *
BARS = []   # (label, U, L)
def bar(label, u, l):
    eu, el = parse(u), parse(l)
    assert dur(eu) == 16, (label, 'U', dur(eu)); assert dur(el) == 16, (label, 'L', dur(el))
    BARS.append((label, eu, el))

# ---------------- A section: D major, then A major ----------------
bar('1  S up (D)',        'd5- d5 e5 | f#5- a5- | b5 a5 g5 f#5 | g5- e5-',          'd4- r- r--- | g3- r- r---')
bar('2',                  'a5- a5 b5 | c#6- e6- | d6 c#6 b5 a5 | g5 f#5 e5 c#5',    'a3- r- r--- | f#3- r- a3- r-')
bar('3  S low (D)',       'd5 e5 f#5 g5 | a5 g5 f#5 e5 | d5- b5- | e6---',          'd4- d4 e4 | f#4- a4- | b4 a4 g4 f#4 | g4- e4-')
bar('4',                  'c#6 b5 c#6 d6 | e6 d6 c#6 e6 | f#6- g6- | e6- g6-',      'a4- a4 b4 | c#5- e5- | d5 c#5 b4 a4 | g4 f#4 e4 c#4')
bar('5  episode 1',       'f#6 e6 d6 c#6 | d6- a5- | d6 c#6 b5 a5 | b5- f#5-',      'd4- d4 e4 | f#4- d4- | b3- b3 c#4 | d4- b3-')
bar('6',                  'g#5 f#5 e5 d5 | e5- b5- | c#6 b5 a5 g#5 | a5- e5-',      'e3- e3 f#3 | g#3- e3- | a3- a3 b3 | c#4- a3-')
bar('7',                  'a5- a5 b5 | c#6- e6- | e6- e6 d6 | c#6- a5-',            'a3 b3 c#4 d4 | e4 d4 c#4 b3 | c#4 b3 a3 b3 | a3 g#3 f#3 e3')
bar('8',                  'f#5 g#5 a5 b5 | c#6 d6 c#6 b5 | a5- b5- | g#5---',       'd3- d4- | e4- e3- | c#4- d4- | e4- e3-')
bar('9  S low (A)',       'a5 b5 c#6 d6 | e6 d6 c#6 b5 | a5- f#5- | b5---',         'a3- a3 b3 | c#4- e4- | f#4 e4 d4 c#4 | d4- b3-')
bar('10',                 'g#5 f#5 g#5 a5 | b5 a5 g#5 b5 | c#6- d6- | b5---',       'e4- e4 f#4 | g#4- b4- | a4 g#4 f#4 e4 | d4 c#4 b3 g#3')
bar('11 S up (A)',        'a5- a5 b5 | c#6- e6- | f#6 e6 d6 c#6 | d6- b5-',         'a3 b3 c#4 d4 | e4 d4 c#4 b3 | a3- f#3- | b3---')
bar('12',                 'e6- e6 f#6 | g#6- b6- | a6 g#6 f#6 e6 | d6 c#6 b5 g#5',  'g#3 f#3 g#3 a3 | b3 a3 g#3 b3 | c#4- d4- | b3- d4-')
bar('13 episode 2',       'a5- a5 b5 | c#6- e6- | f#6 e6 d6 c#6 | d6 e6 f#6 e6',    'c#4 b3 a3 g#3 | a3 b3 c#4 a3 | d3- d3 e3 | f#3- a3-')
bar('14',                 'g5- g5 a5 | b5- d6- | e6 d6 c#6 b5 | c#6 d6 e6 d6',      'b3 a3 g3 f#3 | g3 a3 b3 d4 | c#4- c#4 d4 | e4- g4-')
bar('15',                 'f#5- f#5 g#5 | a#5- c#6- | d6 c#6 b5 a#5 | b5 c#6 d6 c#6', 'a#3 g#3 f#3 e3 | f#3 g#3 a#3 f#3 | b3- b3 c#4 | d4- f#4-')
bar('16',                 'b5 g5 a5 f#5 | g5 e5 f#5 d5 | c#5 d5 c#5 b4 | a#4- c#5-', 'g4- f#4- | e4- d4- | e4- f#4- | f#4- f#3-')

# first ending (leads back to bar 1) and the repeat's opening, where the tune gets its counter-melody from the start
FIRST_END = [('15a first ending', parse('f#6 e6 d6 c#6 | d6- a5- | b5 a5 g5 f#5 | g5- e5-'), parse('d4- d4 e4 | f#4- d4- | g3- g3 a3 | b3- a3-')),
             ('16a',              parse('a5- a5 b5 | c#6- e6- | d6 c#6 b5 a5 | g5 f#5 e5 c#5'), parse('c#4 b3 c#4 d4 | e4 d4 c#4 e4 | f#4- g4- | e4- g4-'))]
REPEAT_OPEN = [("1' S up with counter-melody", parse('d5- d5 e5 | f#5- a5- | b5 a5 g5 f#5 | g5- e5-'), parse('f#4 e4 f#4 g4 | a4 g4 f#4 e4 | d4- b3- | e4---')),
               ("2'",                          parse('a5- a5 b5 | c#6- e6- | d6 c#6 b5 a5 | g5 f#5 e5 c#5'), parse('c#4 b3 c#4 d4 | e4 d4 c#4 e4 | f#4- g4- | e4---'))]

# ---------------- B section ----------------
bar('17 S up (B minor)',  'b4- b4 c#5 | d5- f#5- | g5 f#5 e5 d5 | e5- c#5-',        'b3 c#4 d4 e4 | f#4 e4 d4 c#4 | b3- e4- | c#4---')
bar('18',                 'f#5- f#5 g#5 | a#5- c#6- | b5 a5 g5 f#5 | e5 d5 c#5 a#4', 'a#3 g#3 a#3 b3 | c#4 b3 a#3 c#4 | d4- e4- | c#4- e4-')
bar('19 S low (B minor)', 'b4 c#5 d5 e5 | f#5 e5 d5 c#5 | b4- e5- | c#5---',        'b3- b3 c#4 | d4- f#4- | g4 f#4 e4 d4 | e4- c#4-')
bar('20',                 'a#5 g#5 a#5 b5 | c#6 b5 a#5 c#6 | d6- e6- | c#6- e6-',   'f#4- f#4 g#4 | a#4- c#5- | b4 a4 g4 f#4 | e4 d4 c#4 a#3')
bar('21 episode 3: the staircase', 'd6- f#5- | b5- d6- | d6--- | c#6 d6 c#6-',      'b3- b3 c#4 | d4- b3- | e4- e4 f#4 | e4- c#4-')
bar('22',                 'c#6--- | b5 c#6 b5- | b5--- | a5 b5 a5-',                'd4- d4 e4 | d4- b3- | c#4- c#4 d4 | c#4- a3-')
bar('23',                 'a5--- | g5 a5 g5- | g5--- | f#5 g5 f#5-',                'b3- b3 c#4 | b3- g3- | a3- a3 b3 | a3- f#3-')
bar('24',                 'f#5--- | e5 f#5 e5- | e5--- | d5 e5 d5 cn5',             'g3- g3 a3 | g3- e3- | f#3- f#3 g3 | f#3- d3-')
bar('25 S low (G)',       'b4 a4 b4 cn5 | d5 cn5 b4 a4 | g4- e5- | a5---',          'g3- g3 a3 | b3- d4- | e4 d4 cn4 b3 | cn4- a3-')
bar('26',                 'f#5 e5 f#5 g5 | a5 g5 f#5 a5 | b5- cn6- | a5- cn6-',     'd4- d4 e4 | f#4- a4- | g4 f#4 e4 d4 | cn4 b3 a3 f#3')
bar('27 episode 4',       'b5- b5 cn6 | d6- b5- | e5- e5 f#5 | g5- b5-',          'g3 a3 b3 a3 | g3- d3- | g3 f#3 e3 d3 | e3- b3-')
bar('28',                 'a5- a5 b5 | c#6- e6- | a5- a5 g5 | f#5- d5-',            'c#4 b3 a3 g3 | a3- e3- | f#3 g3 a3 b3 | a3- d4-')
bar('29',                 'b5 a5 g5 f#5 | g5- b5- | g#5 f#5 e5 d5 | e5- b5-',       'g3- g3 a3 | b3- g3- | e3- e3 f#3 | g#3- e3-')
bar('30 half close, a gap', 'a5- a5 b5 | c#6- e6- | r--- | r---',                   'a3- c#4- | a3- r- | r--- | r---')
bar('31 tune upside down, low', 'f#5 g5 f#5 e5 | d5 e5 f#5 g5 | a5- c#6- | e6---',  'a4- a4 g4 | f#4- d4- | c#4 d4 e4 f#4 | e4- g4-')
bar('32',                 'b5 c#6 b5 a5 | g5 a5 b5 g5 | f#5- e5- | g5---',          'd4- d4 c#4 | b3- g3- | a3 b3 c#4 d4 | e4 f#4 g4 b4')
bar('33 tune upside down, high', 'a5- a5 g5 | f#5- d5- | c#5 d5 e5 f#5 | e5- g5-',  'a4 g4 f#4 e4 | d4 e4 f#4 g4 | a4- c#4- | e4---')
bar('34',                 'd5- d5 c#5 | b4- g4- | a4 b4 c#5 d5 | e5 f#5 g5 b5',     'b3 c#4 b3 a3 | g3 a3 b3 g3 | f#3- e3- | g3- e3-')
bar('35 episode 5',       'a5- a5 b5 | c#6- e6- | g5- g5 a5 | b5- d6-',             'f#3 a3 c#4 d4 | e4 d4 c#4 a3 | b3 a3 b3 c#4 | d4 c#4 b3 g3')
bar('36',                 'f#5- f#5 g5 | a5- c#6- | e5- e5 f#5 | g5- b5-',          'a3 g3 a3 b3 | c#4 b3 a3 f#3 | g3 f#3 g3 a3 | b3 a3 g3 e3')
bar('37',                 'c#6 b5 a5 g5 | f#5 e5 d5 c#5 | f#5 g5 a5 b5 | c#6 d6 e6 f#6', 'a3 g3 f#3 e3 | d3 c#3 b2 a2 | d3- d4- | a3- a3-')
bar('38 held breath',     'e6- e6 d6 | c#6- a5- | g5- r- | r---',                   'a3- c#4- | e4- a3- | a2- r- | r---')
bar('39 S up (D), home',  'd5- d5 e5 | f#5- a5- | b5 a5 g5 f#5 | g5- e5-',          'f#4 e4 f#4 g4 | a4 g4 f#4 e4 | d4- b3- | e4---')
bar('40',                 'a5- a5 b5 | c#6- e6- | d6 c#6 b5 a5 | g5 f#5 e5 c#5',    'c#4 b3 c#4 d4 | e4 d4 c#4 e4 | f#4- g4- | e4---')
bar('41 S low (D)',       'd5 e5 f#5 g5 | a5 g5 f#5 e5 | d5- b5- | e6---',          'd4- d4 e4 | f#4- a4- | b4 a4 g4 f#4 | g4- e4-')
bar('42',                 'c#6 b5 c#6 d6 | e6 d6 c#6 e6 | f#6- g6- | e6- g6-',      'a4- a4 b4 | c#5- e5- | d5 c#5 b4 a4 | g4 f#4 e4 c#4')
bar('43 coda',            'f#6 e6 d6 c#6 | d6- a5- | b5 a5 g5 f#5 | g5- e5-',       'd4- d4 e4 | f#4- d4- | g3- g3 a3 | b3- a3-')
bar('44',                 'a5- a5 b5 | c#6- e6- | d6 c#6 b5 a5 | g5 f#5 e5 c#5',    'c#4 b3 c#4 d4 | e4 d4 c#4 e4 | f#4- d4- | a3---')
bar('45 last note',       'd5--- | r--- | r--- | r---',                             'd3--- | r--- | r--- | r---')

def performance():
    """bars in playing order: A with first ending, A again (counter-melody from the start) with second ending, then B"""
    A = BARS[:16]; B = BARS[16:]
    P = A[:14] + FIRST_END + REPEAT_OPEN + A[2:16] + B
    out = []; subj = None; left = 0
    for lab, u, l in P:
        if 'S up' in lab or 'down, high' in lab: subj, left = 'U', 2
        if 'S low' in lab or 'down, low' in lab: subj, left = 'L', 2
        out.append((lab, u, l, subj if left > 0 else None)); left -= 1
    return out
