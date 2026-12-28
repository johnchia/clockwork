# The score picture: the two written tunes on top, and when each part plays below.
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import BUILD, TITLE as title, piece as Z, render as Y
out = BUILD / 'score.png'
def _font(path, sz):                 # the fonts of the machine this was made on; anywhere else, Pillow's built-in font
    try: return ImageFont.truetype(path, sz)
    except OSError: return ImageFont.load_default(sz)
F = lambda sz, w='Regular': _font('/usr/share/fonts/opentype/inter/Inter-%s.otf' % w, sz)
W, M = 1800, 70; BG = '#fbf8f1'; RED, BLUE, GREY, GREEN, DARK, OCHRE = (200, 85, 61), (42, 111, 151), (176, 168, 150), (94, 140, 106), (70, 62, 52), (196, 142, 40)
LO, HI, SEM = 26, 100, 4; PH = (HI - LO) * SEM; bw = (W - 2 * M) / 8
im = Image.new('RGB', (W, 2600), BG); d = ImageDraw.Draw(im)
d.text((M, 46), title, font=F(54, 'SemiBold'), fill='#222')
d.text((M, 118), 'A hook and a slow song for Rhodes and glockenspiel over a deep house groove at %d BPM. The two top panels show the notes' % Y.BPM, font=F(25), fill='#444')
d.text((M, 150), 'at the pitch they sound; the bottom panel shows when each part plays.', font=F(25), fill='#444')
def written(y0, heading, first):
    """eight bars as they sound, from bar number first"""
    d.text((M, y0 - 36), heading, font=F(22, 'Medium'), fill='#333')
    def note(i, pos, du, p, col):
        xa = M + (i + pos / 16) * bw + 1; xb = M + (i + (pos + du) / 16) * bw - 2; ya = y0 + (HI - p) * SEM - SEM; d.rounded_rectangle((xa, ya - 1, max(xb, xa + 6), ya + SEM), 2, fill=col)
    for i in range(8):
        b = first + i; x0 = M + i * bw; d.rectangle((x0, y0, x0 + bw, y0 + PH), outline='#cfc8b8', fill='#fffdf8')
        for q in (1, 2, 3): d.line((x0 + q * bw / 4, y0, x0 + q * bw / 4, y0 + PH), fill='#ece6d8')
        if i % 2 == 0: d.text((x0 + 6, y0 + 6), ('B minor 9', 'G major 9', 'E minor 9', 'F# minor 7')[Z.change(b)], font=F(18), fill='#8a8373')
        for p in Z.chord_bar(b) or (): note(i, 0, 16, p, GREY)
        chord, rhythm = Z.stab_bar(b) or ((), ())
        for pos, du in rhythm:
            for p in chord: note(i, pos, du, p, GREY)
        for bar, col, up in ((Z.pedal_bar(b), DARK, 0), (Z.bass_bar(b), GREEN, 0), (Z.keys_bar(b), RED, 0), (Z.lead_bar(b), BLUE, Y.SOUNDS_UP), (Z.follow_bar(b), BLUE, Y.SOUNDS_UP)):
            pos = 0
            for p, du in bar or ():
                if p is not None: note(i, pos, du, p + up, col)
                pos += du
    return y0 + PH
y = written(250, 'THE HOOK  Bars 41-48: Rhodes (red), glockenspiel answering in the gaps (blue), chord stabs (grey), bass (green)', 41)
y = written(y + 80, 'BOTH TUNES  Bars 97-104, the climax: the hook on the Rhodes (red) with the song above it on the glockenspiel (blue)', 97)
y1 = y + 150; LX = M + 230; cw = (W - M - LX) / Z.NBARS; rh = 40
d.text((M, y1 - 104), 'PLAYED  When each part sounds (paler = the fader is down). One column is one bar.', font=F(22, 'Medium'), fill='#333')
KIT = {'ticks': 0.3, 'start': 0.5, 'clap': 0.75, 'full': 1.0}
def level(key, b): return float(np.clip(1 + Y.ramp(Y.FADER[key], b + 0.5) / 14, 0.25, 1))
ROWS = [('Rhodes', RED, lambda b: Z.keys_bar(b) and level('keys', b)), ('glockenspiel, song', BLUE, lambda b: Z.lead_bar(b) and level('lead', b)), ('glockenspiel, answers', BLUE, lambda b: Z.follow_bar(b) and level('follow', b)),
        ('chord stabs', OCHRE, lambda b: Z.stab_bar(b) and level('stabs', b)), ('organ', GREY, lambda b: Z.chord_bar(b) and level('chords', b)), ('bass', GREEN, lambda b: Z.bass_bar(b) and level('bass', b)), ('drums (paler = fewer)', DARK, lambda b: KIT.get(Z.drum_pattern(b)))]
for r, (lab, col, fn) in enumerate(ROWS):
    yy = y1 + r * (rh + 8); d.text((M, yy + 9), lab, font=F(20), fill='#333')
    for b in range(1, Z.NBARS + 1):
        a = fn(b)
        if a: d.rectangle((LX + (b - 1) * cw, yy, LX + b * cw - 1, yy + rh), fill=tuple(int(255 - (255 - v) * a) for v in col))
yb = y1 + len(ROWS) * (rh + 8)
for i, (nm, a, b) in enumerate(Z.SECTIONS):
    x = LX + (a - 1) * cw; t = Y.tt(a, 0); d.line((x, y1 - 10, x, yb + 4), fill='#bdb5a3'); d.text((x + 2, yb + 8), '%d:%02d' % (t // 60, t % 60), font=F(17), fill='#666'); d.text((x + 2, yb + 30), 'bar %d' % a, font=F(15), fill='#999')
    d.text((x + 3, y1 - 62 + 22 * (i % 2)), nm, font=F(15), fill='#555')
d.text((M, yb + 74), 'After bar 144 the Rhodes rolls a last B minor 9 and the glockenspiel rises out of it. No samples were used.', font=F(21), fill='#666')
im = im.crop((0, 0, W, int(yb + 130))); im.save(out); print(out.name, im.size)
