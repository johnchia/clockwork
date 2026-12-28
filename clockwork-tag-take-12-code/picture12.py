# Take 12 picture (no bass line; an organ pedal under the chords)
# Take 5 picture (red is the lower box now)
# Take 4 picture: the three written tunes on top, and when each part plays below.
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont
import piece12 as Z, synth12 as Y
out, title = sys.argv[1], sys.argv[2]
def _font(path, sz):                 # the fonts of the machine this was made on; anywhere else, Pillow's built-in font
    try: return ImageFont.truetype(path, sz)
    except OSError: return ImageFont.load_default(sz)
F = lambda sz, w='Regular': _font('/usr/share/fonts/opentype/inter/Inter-%s.otf' % w, sz)
DJ = lambda sz: _font('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', sz)
W, M = 1800, 70; BG = '#fbf8f1'; RED, BLUE, GREY, DARK = (200, 85, 61), (42, 111, 151), (176, 168, 150), (70, 62, 52)
LO, HI, SEM = 36, 88, 5; PH = (HI - LO) * SEM; bw = (W - 2 * M) / 8
im = Image.new('RGB', (W, 2400), BG); d = ImageDraw.Draw(im)
d.text((M, 46), title, font=F(54, 'SemiBold'), fill='#222')
d.text((M, 118), 'A round for two music boxes over organ-like chords and an analogue-style drum kit. The three top panels hold every note', font=F(25), fill='#444')
d.text((M, 150), 'that was written; the piece is those bars going round while parts are brought in and taken out (bottom panel).', font=F(25), fill='#444')
def written(y0, heading, TUNE, CHORDS, BASS, names):
    d.text((M, y0 - 36), heading, font=F(22, 'Medium'), fill='#333')
    def note(b, pos, du, p, col):
        xa = M + (b + pos / 16) * bw + 1; xb = M + (b + (pos + du) / 16) * bw - 2; ya = y0 + (HI - p) * SEM - SEM; d.rounded_rectangle((xa, ya, max(xb, xa + 6), ya + SEM), 3, fill=col)
    for b in range(8):
        x0 = M + b * bw; d.rectangle((x0, y0, x0 + bw, y0 + PH), outline='#cfc8b8', fill='#fffdf8')
        for q in (1, 2, 3): d.line((x0 + q * bw / 4, y0, x0 + q * bw / 4, y0 + PH), fill='#ece6d8')
        d.text((x0 + 6, y0 + PH - 24), names[b % 4], font=F(19), fill='#8a8373')
        for p in CHORDS[b % 4]: note(b, 0, 16, p, GREY)
        for bar, col in ((BASS[b % 4], DARK), (TUNE[(b + 4) % 8], BLUE), (Z.chrom(TUNE[b], -12), RED)):
            pos = 0
            for p, du in bar:
                if p is not None: note(b, pos, du, p, col)
                pos += du
    return y0 + PH
y = written(250, 'WRITTEN  First tune (red, the lower box), the same tune four bars later and an octave higher (blue), held chords (grey) down to their pedal note (dark)', Z.TUNE_A, Z.CHORDS_A, [Z.pedal_bar(b) for b in (25, 26, 27, 28)], ('D', 'B minor', 'G', 'A'))
y = written(y + 70, 'WRITTEN  The first tune turned upside down: each bar mirrored, so the hop falls where it climbed', Z.TUNE_V, Z.CHORDS_A, [Z.pedal_bar(b) for b in (25, 26, 27, 28)], ('D', 'B minor', 'G', 'A'))
y = written(y + 70, 'WRITTEN  Second tune, for the middle: it starts on B minor', Z.TUNE_B, Z.CHORDS_B, [Z.pedal_bar(b) for b in (53, 54, 55, 56)], ('B minor', 'G', 'D', 'A'))
y1 = y + 110; LX = M + 190; cw = (W - M - LX) / Z.NBARS; rh = 46
d.text((M, y1 - 62), 'PLAYED  When each part sounds (paler = the fader is down). One column is one bar; a new time through a tune every 8.', font=F(22, 'Medium'), fill='#333')
ROWS = [('red box', 'lead', RED, Z.lead_bar), ('blue box, 4 bars late', 'follow', BLUE, Z.follow_bar), ('chords', 'chords', GREY, Z.chord_bar), ('pedal notes', 'pedal', DARK, Z.pedal_bar)]
for r, (lab, key, col, fn) in enumerate(ROWS):
    yy = y1 + r * (rh + 10); d.text((M, yy + 10), lab, font=F(20), fill='#333')
    for b in range(1, Z.NBARS + 1):
        if fn(b) is None: continue
        g = Y.ramp(Y.FADER[key], b + 0.5); a = float(np.clip(1 + g / 14, 0.25, 1)); c = tuple(int(255 - (255 - v) * a) for v in col)
        d.rectangle((LX + (b - 1) * cw, yy, LX + b * cw - 1, yy + rh), fill=c)
for a, row, txt in ((1, 0, 'first tune'), (25, 0, 'turned upside down'), (41, 0, 'first tune'), (49, 0, 'second tune'), (73, 0, 'first tune again'), (17, 1, 'the tune')):
    x = LX + (a - 1) * cw; d.text((x + 6, y1 + row * (rh + 10) + 12), txt, font=F(18, 'Medium'), fill='#fff')
d.text((LX + 80 * cw + 4, y1 + 2 * (rh + 10) + 4), 'the two boxes', font=F(16), fill='#555'); d.text((LX + 80 * cw + 4, y1 + 2 * (rh + 10) + 24), 'alone', font=F(16), fill='#555')
yy = y1 + 4 * (rh + 10); d.text((M, yy + 10), 'kit pattern', font=F(20), fill='#333')
PC = {'ticks': '#e3dccb', 'ticks+': '#d5cbb2', 1: '#cfe0c3', 2: '#9ec1a3', 3: '#70a9a1', 4: '#e9c46a', 5: '#40798c'}; prev = None
for b in range(1, Z.NBARS + 1):
    pid = Z.drum_pattern(b)
    if pid != 0: d.rectangle((LX + (b - 1) * cw, yy, LX + b * cw - 1, yy + rh), fill=PC[pid])
    if pid != prev and pid in (1, 2, 3, 4, 5): d.text((LX + (b - 1) * cw + 4, yy + 12), str(pid), font=F(17), fill='#222')
    prev = pid
    if b in Y.HOP_AT: d.polygon([(LX + b * cw - 12, yy + rh + 16), (LX + b * cw - 6, yy + rh + 4), (LX + b * cw, yy + rh + 16)], fill='#d08a1d')
    if b in Y.KEY_AT: d.text((LX + b * cw - 12, yy + rh + 1), '⟳', font=DJ(17), fill='#7a4f9a')
    if b in Y.FAR_AT: d.ellipse((LX + b * cw - 11, yy + rh + 5, LX + b * cw - 1, yy + rh + 15), outline='#555', width=2)
yy2 = yy + rh + 30
for b in range(1, Z.NBARS + 2, 8):
    x = LX + (b - 1) * cw; t = Y.tt(b, 0); d.line((x, y1 - 8, x, yy + rh), fill='#bdb5a3'); d.text((x + 2, yy2), '%d:%02d' % (t // 60, t % 60), font=F(17), fill='#666'); d.text((x + 2, yy2 + 22), 'bar %d' % b, font=F(15), fill='#999')
d.text((M, yy2 + 60), "▲ the kit knocks out the first tune's opening rhythm on the toms     ⟳ a twist of the winding key     ○ one far-off knock", font=DJ(19), fill='#444')
d.text((M, yy2 + 96), 'In the last bar the spring runs down. The two boxes and the chords are tuned a few cents apart; no samples were used.', font=F(21), fill='#666')
im = im.crop((0, 0, W, int(yy2 + 150))); im.save(out); print(out, im.size)
