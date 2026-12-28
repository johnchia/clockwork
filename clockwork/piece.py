# The notes: a short hook and a long-note song for Rhodes and glockenspiel, over chords and a bass line, and the layout of the 144 bars.
from .notation import *

# The chords, two bars each: B minor 9, G major 9, E minor 9, F sharp minor 7. Voiced close together so they barely move.
CHORDS = [[midi(n) for n in c.split()] for c in ('a3 c#4 d4 f#4', 'a3 b3 d4 f#4', 'g3 b3 d4 f#4', 'a3 c#4 e4 f#4')]
STABS_OPEN = [[midi(n) for n in c.split()] for c in ('a4 c#5 f#5', 'b4 d5 f#5', 'g4 d5 f#5', 'a4 c#5 e5')]      # the same chords, thinner and higher
STAB_GAPS = (((7, 2),), ((9, 1),))
STAB_RHYTHM = (((2, 2), (9, 1), (14, 2)), ((2, 2), (7, 1), (10, 2)))
# The bass, a bar for each chord: it leaves the beats to the kick and answers in between.
BASS = [parse(b) for b in ('r- b1- | r b1 r f#1 | r- b1- | r a1 b1-', 'r- g1- | r g1 r d2 | r- g1- | r f#1 g1-',
                           'r- e1- | r e1 r b1 | r- e1- | r d2 e2-', 'r- f#1- | r f#1 r c#2 | r- f#1- | r- a1 a#1')]      # the last walks up into the next round
BASS_STAY = parse('r- f#1- | r f#1 r c#2 | r- f#1- | r e1 f#1-')      # on F sharp for another bar: no walk yet

# The tunes: eight bars each, two to a chord, written an octave above the Rhodes and an octave below the glockenspiel.
# HOOK: one short climbing figure that starts off the beat, said three times with a different ending, then turned round. Every other bar is mostly space.
HOOK = [parse(b) for b in ('r- f#4 a4 | b4-- r | r- a4 b4 | d5- b4-', 'r a4-- | f#4--- | r--- | r---',
                           'r- f#4 a4 | b4-- r | r- a4 b4 | d5- e5-', 'r d5-- | b4--- | r--- | r---',
                           'r- f#4 a4 | b4-- r | r- a4 b4 | d5- b4-', 'r a4-- | g4--- | r--- | r- e4 f#4',
                           'a4--- | r- f#4- | a4- b4- | c#5---', 'r b4-- | a4-- f#4 | e4--- | r---')]
HOOK_ANSWER = [parse(b) for b in ('r--- r--- r--- r---', 'r--- r--- | r- f#5- | b5- a5-', 'r--- r--- r--- r---', 'r--- r--- | r- a5- | d6- b5-',
                                  'r--- r--- r--- r---', 'r--- r--- | r- b5- | g5- f#5-', 'r--- r--- r--- r---', 'r--- r--- | r- e5- | f#5- a5-')]      # the glockenspiel, only in the gaps
# SONG: long, singing notes that lean on the rich notes of each chord (the ninth, the major seventh) and sigh down from them.
SONG = [parse(b) for b in ('f#4----- a4- | c#5-------', 'c#5-- b4 | a4--- | f#4-------', 'r- b4- | d5--- | f#5-------', 'f#5-- e5 | d5--- | b4-------',
                           'r- g4- | b4--- | d5-------', 'd5-- c#5 | b4--- | a4--- | b4---', 'c#5----- b4- | a4--- | e4---', 'a4- b4- | c#5-----------')]
SONG_ANSWER = [parse(b) for b in ('r--- r--- r--- r---', 'r--- r--- | r- c#6 b5 | a5- f#5-', 'r--- r--- r--- r---', 'r--- r--- | r- d6 b5 | a5- f#5-',
                                  'r--- r--- r--- r---', 'r--- r--- r--- r---', 'r--- r--- r--- r---', 'r--- | r- e5 a5 | c#6--- | b5- a5-')]
for _bar in HOOK + HOOK_ANSWER + SONG + SONG_ANSWER: assert dur(_bar) == 16, _bar

# ---------- who plays when. b = bar number from 1; None = the part rests ----------
NBARS = 144
ENDING = True                                                               # a last chord is rolled after the final bar
SECTIONS = (('kick, hats, clap', 1, 8), ('bass', 9, 16), ('stabs, filter opening', 17, 24), ('hook', 25, 40), ('hook, bells answer', 41, 56),
            ('breakdown: bells sing', 57, 64), ('breakdown: Rhodes sings', 65, 72), ('hook is back', 73, 88), ('stripped down', 89, 96),
            ('both tunes together', 97, 112), ('hook, bells answer', 113, 120), ('thinning out', 121, 136), ('Rhodes to the end', 137, 144))     # name, first bar, last bar
FULLEST = 'both tunes together'                                             # the section where levels are read
CRASH_AT = (25, 41, 57, 73, 97, 113)                                        # a soft cymbal on the first beat
SWELL_INTO = (73, 97)                                                       # a cymbal played backwards, arriving on the first beat
def within(b, *spans): return any(a <= b <= z for a, z in spans)
def change(b): return (b - 1) // 2 % 4                                      # which of the four chords bar b is on: two bars each
def keys_line(b):
    if within(b, (25, 56), (73, 88), (97, 128), (137, 144)): return HOOK[(b - 1) % 8]
    if within(b, (65, 72)): return SONG[(b - 1) % 8]
    if within(b, (129, 136)): return HOOK[(b - 1) % 8] if b % 4 in (1, 2) else None      # only every other call
    return None
def keys_bar(b):
    """Rhodes: an octave below where the tunes are written, which leaves the space above it to the glockenspiel"""
    bar = keys_line(b); return None if bar is None else chrom(bar, -12)
def lead_bar(b): return SONG[(b - 1) % 8] if within(b, (57, 64), (97, 112)) else None     # glockenspiel with the song: alone in the breakdown, over the hook at the climax
def follow_bar(b):
    """glockenspiel answers in the gaps"""
    if within(b, (41, 56), (81, 88), (113, 128)): return HOOK_ANSWER[(b - 1) % 8]
    return SONG_ANSWER[(b - 1) % 8] if within(b, (65, 72)) else None
def chord_bar(b): return CHORDS[change(b)] if within(b, (57, 72)) else None              # the organ holds the chords through the breakdown
def pedal_bar(b): return [(midi(('b2', 'g2', 'e2', 'f#2')[change(b)]), 16)] if within(b, (57, 72)) else None
def stab_bar(b):
    """-> (chord, its rhythm: (sixteenth, length) pairs). Under a tune: three notes, above the Rhodes, one stab a bar in the gaps it leaves"""
    if not within(b, (17, 56), (73, 132)): return None
    return (STABS_OPEN[change(b)], STAB_GAPS[(b - 1) % 2]) if keys_bar(b) else (CHORDS[change(b)], STAB_RHYTHM[(b - 1) % 2])
def bass_bar(b): return (BASS_STAY if b % 8 == 7 else BASS[change(b)]) if within(b, (9, 56), (73, 136)) else None      # walks up to B only at the end of the round
def drum_pattern(b):
    """which level of the kit plays (a key into groove.LEVEL; 0 = none)"""
    for last, pat in ((4, 'start'), (16, 'clap'), (56, 'full'), (64, 0), (72, 'ticks'), (128, 'full'), (136, 'clap'), (140, 'ticks'), (144, 0)):
        if b <= last: return pat

if __name__ == '__main__':
    # every note of the tunes that lasts and sits a semitone above a chord note, which grates
    bad = 0
    for b in range(1, NBARS + 1):
        chord = CHORDS[change(b)]                                         # the full chord, however few of its notes are played
        for who, bar in (('Rhodes', keys_bar(b)), ('bells', lead_bar(b)), ('bell answers', follow_bar(b))):
            for p, d in bar or ():
                if p is not None and d > 1 and p % 12 not in {c % 12 for c in chord} and (p - 1) % 12 in {c % 12 for c in chord}: bad += 1; print('bar %d: %s has %s' % (b, who, name(p)))
    print('long notes that grate against the chord: %d' % bad)
