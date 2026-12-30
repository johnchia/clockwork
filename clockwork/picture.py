# The score picture: the bars that [picture] names, note by note, and below them when each part plays.
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import render as Y
from .groove import drum_events
from .song import BUILD, LOWER, SONG
out = BUILD / 'score.png'
def _font(path, sz):                 # the fonts of the machine this was made on; anywhere else, Pillow's built-in font
    try: return ImageFont.truetype(path, sz)
    except OSError: return ImageFont.load_default(sz)
F = lambda sz, w='Regular': _font('/usr/share/fonts/opentype/inter/Inter-%s.otf' % w, sz)
W, M = 1800, 70; BG = '#fbf8f1'; PLUM, TEAL = (138, 82, 128), (58, 138, 134); RED, BLUE, GREY, GREEN, DARK, OCHRE, VIOLET = (200, 85, 61), (42, 111, 151), (176, 168, 150), (94, 140, 106), (70, 62, 52), (196, 142, 40), (98, 74, 176)
STRINGS = (('violin1', 'violin 1', RED), ('violin2', 'violin 2', TEAL), ('violin3', 'violin 3', PLUM), ('violin4', 'violin 4', PLUM), ('viola', 'viola', OCHRE), ('cello', 'cello', GREEN), ('continuo', 'organ continuo', GREY), ('voice', 'voice', VIOLET), ('choir', 'choir', RED), ('bowed-guitar', 'bowed guitar', TEAL), ('bowed-guitar-low', 'bowed guitar, low', TEAL), ('hidden', 'the hidden tune', BLUE))
PANELS = SONG.pictures or [(SONG.fullest[1], 'Bars %d-%d' % (SONG.fullest[1], min(SONG.bars, SONG.fullest[1] + 7)))]; UP = Y.SOUNDS_UP
def notes_in(b):
    """-> (step, length, pitch as it sounds, colour) for every note of bar b but the drums"""
    if b > SONG.bars: return
    for p in (SONG.chord('organ', b) or []) + (SONG.chord('pad', b) or []) + (SONG.chord('strings', b) or []): yield 0, SONG.bar, p, GREY
    chord, rhythm, _ = SONG.stabs(b, 'guitar-wall') or SONG.stabs(b) or ((), (), 1.0)
    for pos, du in rhythm:
        for p in chord: yield pos, du, p, GREY
    for part, col, up in (('pedal', DARK, 0), ('bass', GREEN, 0), ('rhodes', RED, 0), ('glock1', BLUE, UP), ('glock2', BLUE, UP), ('kalimba', OCHRE, 0), ('flute', PLUM, 0), ('guitar2', TEAL, 0), ('guitar1', RED, 0), ('guitar3', PLUM, 0), ('piano-left', TEAL, 0), ('piano', RED, 0), ('continuo', GREY, 0), ('cello', GREEN, 0), ('viola', OCHRE, 0), ('violin4', PLUM, 0), ('violin3', PLUM, 0), ('violin2', TEAL, 0), ('violin1', RED, 0), ('bowed-guitar-low', TEAL, 0), ('bowed-guitar', TEAL, 0), ('choir', GREY, 0), ('voice', VIOLET, 0), ('hidden', BLUE, 0)):
        pos = 0
        for (p, du), (chord, _) in zip(SONG.line(part, b) or (), SONG.hand(part, b) if SONG.line(part, b) else ()):
            for q in (*chord, p) if p is not None else (): yield pos, du, q + up, col
            pos += du
_all = [p for first, _ in PANELS for b in range(first, first + 8) for _, _, p, _ in notes_in(b)] or [60]
LO, HI, SEM = min(_all) - 3, max(_all) + 9, 4; PH = (HI - LO) * SEM; bw = (W - 2 * M) / 8
im = Image.new('RGB', (W, 2400 + len(PANELS) * (PH + 80)), BG); d = ImageDraw.Draw(im)
d.text((M, 46), SONG.title, font=F(54, 'SemiBold'), fill='#222')
for i, line in enumerate((SONG.about + ['%g BPM. The panels show the notes at the pitch they sound; below them, when each part plays.' % SONG.tempo])[:3]): d.text((M, 118 + 32 * i), line, font=F(25), fill='#444')
def written(y0, heading, first):
    """eight bars as they sound, from bar number first"""
    d.text((M, y0 - 36), heading, font=F(22, 'Medium'), fill='#333'); shown = None
    for i in range(8):
        b = first + i; x0 = M + i * bw; d.rectangle((x0, y0, x0 + bw, y0 + PH), outline='#cfc8b8', fill='#fffdf8')
        for q in range(1, SONG.beats): d.line((x0 + q * bw / SONG.beats, y0, x0 + q * bw / SONG.beats, y0 + PH), fill='#ece6d8')
        for pos, _, c in SONG.chord_names(b) or ((0, 0, None),):
            if c and c != shown: d.text((x0 + 6 + pos / SONG.bar * bw, y0 + 6), c, font=F(18), fill='#8a8373')
            shown = c
        for pos, du, p, col in notes_in(b):
            xa = M + (i + pos / SONG.bar) * bw + 1; xb = min(W - M, M + (i + (pos + du) / SONG.bar) * bw - 2); ya = y0 + (HI - p) * SEM - SEM; d.rounded_rectangle((xa, ya - 1, max(xb, xa + 6), ya + SEM), 2, fill=col)
    return y0 + PH
y = 170
for first, heading in PANELS: y = written(y + 80, heading, first)
def rows(texts, gap, first=lambda i: 0):
    """(x, width) of each label -> the row each one goes in, so that none is written over another. first: the row to try first"""
    full, out = {}, []
    for i, (x, wide) in enumerate(texts):
        free = [k for k in (first(i), *range(len(texts) + 2)) if full.get(k, -1e9) <= x]; out.append(free[0]); full[free[0]] = x + wide + gap
    return out
LX = M + 230; cw = (W - M - LX) / SONG.bars; at_x = [LX + (a - 1) * cw for _, a, _ in SONG.sections]
high = rows([(x, d.textlength(nm, font=F(15))) for x, (nm, *_) in zip(at_x, SONG.sections)], 4, lambda i: i % 2); low = rows([(x, max(d.textlength('0:00', font=F(17)), d.textlength('bar %d' % a, font=F(15)))) for x, (_, a, _) in zip(at_x, SONG.sections)], 4); more = 22 * max(0, max(high) - 1)
y1 = y + 150 + more; LX = M + 230; cw = (W - M - LX) / SONG.bars; rh = 40
d.text((M, y1 - 104 - more), 'PLAYED  When each part sounds (paler = the fader is down). One column is one bar.', font=F(22, 'Medium'), fill='#333')
def level(part, b): return float(np.clip(1 + Y.fader(LOWER.get(part, part), b + 0.5) / 14, 0.25, 1))
hits = np.bincount([int(g // SONG.bar) + 1 for g, _, _ in drum_events() if g // SONG.bar < SONG.bars], minlength=SONG.bars + 1)
ROWS = [(lab, col, lambda b, part=part, get=get: get(part, b) and level(part, b)) for part, lab, col, get in (
    ('piano', 'piano, right hand', RED, SONG.line), ('piano-left', 'piano, left hand', TEAL, SONG.line), ('rhodes', 'Rhodes', RED, SONG.line), ('glock1', 'glockenspiel 1', BLUE, SONG.line), ('glock2', 'glockenspiel 2', BLUE, SONG.line), ('glock-chords', 'struck chords', BLUE, SONG.chord),
    ('guitar1', 'guitar 1', RED, SONG.line), ('guitar2', 'guitar 2', TEAL, SONG.line), ('guitar3', 'tremolo guitars', PLUM, SONG.line), ('guitar-wall', 'wall of guitars', OCHRE, lambda part, b: SONG.stabs(b, part)), ('feedback', 'feedback', PLUM, SONG.line), ('strings', 'strings', GREY, SONG.chord),
    *((part, lab, col, SONG.line) for part, lab, col in STRINGS), ('flute', 'flute', PLUM, SONG.line), ('kalimba', 'kalimba', OCHRE, SONG.line), ('rhodes-chords', 'Rhodes chords', RED, lambda part, b: SONG.stabs(b, part)), ('pad', 'pad', GREY, SONG.chord),
    *((bed, bed, TEAL, lambda part, b: SONG.at(SONG.layout[part], b)[0]) for bed in ('air', 'crackle', 'hiss')), ('stabs', 'chord stabs', OCHRE, lambda part, b: SONG.stabs(b)), ('organ', 'organ', GREY, SONG.chord), ('pedal', 'organ pedal', DARK, SONG.line), ('bass', 'bass', GREEN, SONG.line)) if part in SONG.layout]
if hits.any(): ROWS.append(('drums (paler = fewer)', DARK, lambda b: hits[b] and 0.25 + 0.75 * hits[b] / hits.max()))
for r, (lab, col, fn) in enumerate(ROWS):
    yy = y1 + r * (rh + 8); d.text((M, yy + 9), lab, font=F(20), fill='#333')
    for b in range(1, SONG.bars + 1):
        a = fn(b)
        if a: d.rectangle((LX + (b - 1) * cw, yy, LX + b * cw - 1, yy + rh), fill=tuple(int(255 - (255 - v) * a) for v in col))
yb = y1 + len(ROWS) * (rh + 8)
for i, (nm, a, b) in enumerate(SONG.sections):
    x = LX + (a - 1) * cw; t = Y.tt(a, 0); d.line((x, y1 - 10, x, yb + 4), fill='#bdb5a3'); low_y = yb + 46 * low[i]; d.text((x + 2, low_y + 8), '%d:%02d' % (t // 60, t % 60), font=F(17), fill='#666'); d.text((x + 2, low_y + 30), 'bar %d' % a, font=F(15), fill='#999')
    d.text((x + 3, y1 - 62 - more + 22 * high[i]), nm, font=F(15), fill='#555')
im = im.crop((0, 0, W, int(yb + 80 + 46 * max(low)))); im.save(out); print(out.name, im.size)
