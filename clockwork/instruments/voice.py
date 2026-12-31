# Singers. A voice is a buzz from the vocal folds with breath mixed in, and both take on the shape of the mouth and throat they pass through. The shapes of the five vowels, the breath between the overtones and the way
# the pitch wanders follow measurements of nine women singing softly (VocalSet, Wilkins et al. 2018, CC BY 4.0). They are the middle values of all nine, so this is nobody's voice in particular, and no recording is used.
import re
import numpy as np
from ..dsp import SR
SYLLABLE = re.compile(r'[mnlvwyh]*[aeiou](>[aeiou])?|h?mm')          # soft consonants, a vowel, and perhaps a second one it turns into: li>u. Or mm, a hum with the lips closed
_AT = np.array((200, 300, 400, 500, 600, 700, 800, 900, 1000, 1200, 1400, 1700, 2000, 2300, 2600, 2900, 3200, 3600, 4000, 4500, 5000, 6000, 7000, 8500, 10000, 16000.0))          # Hz
TONE = dict(          # how strong an overtone at each of these frequencies is, in dB against the whole note
    a=(-5, -3, -6, -7, -7, -7, -7, -7, -7, -8, -12, -18, -29, -39, -45, -46, -41, -37, -37, -40, -52, -59, -57, -57, -61, -75), e=(-9, -2, -4, -4, -6, -9, -12, -16, -20, -25, -27, -23, -27, -32, -34, -34, -35, -39, -42, -49, -53, -56, -55, -59, -60, -75),
    i=(-2, -2, -6, -11, -16, -22, -27, -31, -36, -42, -43, -42, -43, -38, -35, -34, -37, -44, -46, -51, -59, -58, -54, -59, -60, -75), o=(-2, -2, -4, -5, -6, -8, -9, -11, -13, -22, -33, -43, -51, -54, -53, -47, -45, -45, -49, -59, -63, -65, -60, -64, -63, -78),
    u=(-2, -2, -5, -8, -12, -15, -17, -19, -21, -30, -40, -49, -58, -61, -59, -56, -55, -57, -58, -64, -69, -70, -62, -64, -64, -80))
AIR = dict(           # and how strong the breath between two overtones is
    a=(-55, -55, -53, -50, -49, -48, -47, -46, -45, -47, -51, -60, -66, -65, -62, -56, -52, -54, -58, -68, -69, -67, -65, -69, -68, -78), e=(-55, -53, -52, -52, -53, -55, -56, -57, -58, -56, -53, -50, -53, -54, -53, -51, -53, -57, -57, -64, -64, -64, -62, -67, -66, -76),
    i=(-56, -56, -60, -65, -68, -70, -72, -72, -73, -71, -69, -66, -61, -56, -53, -55, -58, -61, -61, -68, -70, -67, -64, -66, -66, -76), o=(-53, -53, -51, -50, -50, -50, -50, -51, -53, -60, -65, -71, -74, -73, -68, -63, -62, -62, -69, -75, -74, -73, -67, -71, -69, -79),
    u=(-52, -52, -54, -57, -58, -57, -55, -56, -57, -61, -66, -71, -75, -75, -72, -71, -72, -71, -73, -78, -79, -76, -68, -71, -68, -80))
MEND = dict(          # what was still too strong when this voice was measured in the same way as the singers, in dB: mostly around 2.9 and 5 kHz, where it sounded nasal
    a=(0, -3, 0, 1, 1, 2, 2, 1, 0, 0, 0, -3, -2, 1, 4, 10, 2, -1, -2, -4, 8, 2, -1, -1, 3, 3), e=(0, -3, 2, 1, 1, 1, 0, 1, 2, 3, 3, -2, 4, 2, 1, 6, 1, 1, 3, 3, 8, 2, -1, 2, 4, 4), i=(0, 0, 2, 4, 3, 4, 3, 3, 3, 5, 3, 1, 2, 0, 2, 0, 3, 3, 4, 1, 11, 1, -2, 3, 4, 4),
    o=(0, -1, 2, 2, 1, 1, 1, 0, -1, -1, 1, 1, 2, 2, 4, 3, -1, 0, -1, 5, 7, 2, -2, 3, 3, 3), u=(0, 0, 2, 3, 4, 4, 3, 2, -1, 0, 2, 1, 2, 3, 4, 2, -2, 3, -1, 3, 7, 4, -1, 2, 5, 5))
MOUTH = dict(         # the five resonances of the throat and how wide each is, Hz. For the consonants, which are estimates, also how much quieter than a vowel they are (dB), and the gap that the nose or the side of the tongue leaves
    a=((760, 1210, 2950, 3800, 4900), (95, 110, 170, 260, 350)), e=((490, 2050, 2950, 3850, 4900), (75, 130, 180, 260, 350)), i=((370, 2700, 3250, 4000, 5000), (60, 150, 200, 280, 350)), o=((470, 900, 2850, 3700, 4800), (75, 95, 180, 280, 350)), u=((370, 830, 2750, 3700, 4800), (60, 95, 180, 300, 350)),
    m=((260, 1000, 2200, 3400, 4600), (70, 250, 300, 350, 400), -5.0, 1000), n=((270, 1500, 2500, 3500, 4700), (70, 250, 300, 350, 400), -5.0, 1700), l=((360, 1250, 2800, 3700, 4800), (80, 150, 250, 350, 400), -3.3, 2100),
    y=((310, 2250, 3000, 3900, 4900), (70, 260, 320, 400, 450), -2.2, 0), v=((320, 1100, 2400, 3500, 4700), (110, 200, 300, 350, 400), -6.0, 0), w=((320, 680, 2500, 3600, 4800), (80, 110, 250, 350, 400), -2.8, 0),
    M=((280, 1050, 2250, 3300, 4600), (90, 260, 320, 380, 450), 0.0, 850))          # M is the hum: an estimate too, for there was no recording of one to measure. An m that lasts, with nothing coming out but through the nose
MOUTH['N'] = MOUTH['M']         # the same hum, felt in the nose instead of the throat: only its buzz differs (HUM)
SWAY, LATE = 30.0, 0.7          # vibrato: how deep it gets, in cents, and how many seconds a note waits for it
HUM = dict(throat='M', nose='N')          # where a hum can sit
BUZZ = dict(M=0.0, N=6.0)       # and how much more buzz it has there than an oo, dB an octave above 500 Hz. The user found both plausible, and -4 too dull
# ---------- the singer alone. The choir does without all this: it was right as it was ----------
# On high notes the lowest resonance sits on the note itself, and left alone it drowned the overtones: an "oh" on g#5 was nearly a whistle. How much stronger they are in the singers, in dB, at these pitches
HIGH = (66, 68, 72, 76, 80), dict(a=(0, 0, 0, 0, 8), e=(0, 2, 9, 14, 14), i=(0, 3, 10, 13, 8), o=(0, 3, 13, 23, 21), u=(0, 2, 10, 22, 22))
# The ring of a grown-up, trained voice: what was missing at these pitches, in dB, at 2 to 2.8 and at 2.8 to 4.3 kHz. Without it a listener heard something between a child and a computer
RING = (66, 72, 78), dict(a=((3, -1, 2), (8, 10, 2)), e=((16, 8, 1), (11, 9, 2)), i=((19, 10, 0), (14, 7, 0)), o=((11, 5, 3), (16, 8, 0)), u=((13, 9, 3), (16, 9, 3)))
SOLO = (59, 62, 65, 68, 71, 74, 77, 80), {v: np.array(x) for v, x in dict(          # and then, overtone by overtone (1 to 16, a row for each of these pitches), what brings a long note to the middle of the nine singers, dB
    a=((-1.9, -.1, -.2, 4, -9.4, -12.6, -15.8, -13.8, -6.7, 1.3, 8.6, 3.5, 3.6, 3.3, -7.5, -14.3), (-6.8, 2.7, 1, -2.9, -9.1, -10.6, -11.5, -3.7, 5.2, 2.1, 4.4, .6, -8.4, -6.1, -12.1, -14.4), (-5.8, 3.1, 1.8, -5.3, -11.9, -9.8, -.8, 2.5, 5.5, 3.9, -8.8, -7.9, -12.8, -13.1, -7.4, -4.1), (-7.6, -2.2, -5.5, -12.8, -13.1, -.9, -1.2, 1.3, -10.3, -14.8, -15.8, -12.7, -5.2, -5.5, -9.4, -4.5), (-2.3, 2, -9.9, -14.1, 3.7, .5, 1.2, -14.3, -17.9, -10.5, -10.2, -6.4, -3.1, -2.6, -7.4, -4.7), (2.2, -.9, -6.2, -1.5, 2.1, 1, -5.5, -15.6, -.5, -3.2, -4.4, .4, -7.8, -1.4, -1.2, .2), (-1.3, -5.1, -10.1, 7.1, -.7, -18.3, -18.6, -7.9, -4.8, -6.3, -13, -10.9, -5.8, -.5, -2.6, .7), (-.1, 0, 4.2, 2.1, -7.4, -8.2, -2.4, -10.3, -2.8, -.8, -10.4, -3.4, -.3, 7.2, 1.8, 4.9)),
    e=((.6, -3.9, -4, -9.8, -.9, 5.6, 4.8, -7.9, -10.7, -7.1, -6.1, -12.8, -9.1, -5.4, -8.8, -11.8), (-7, -.5, -5, -6.7, 1.7, 2.8, -15.9, -10.3, -7.6, -9.1, -7.6, -6.8, -7.7, -2.5, -1, -4.5), (-6.1, -1.7, -7.9, 0, 4.6, -16.7, -11.1, -5.6, -4.5, -5.1, -10.6, -.4, -3.8, -9.4, -9.1, -5.4), (-5.6, -5.1, -3.7, 4, -13.7, -7.4, -10.3, -5.3, -10, -4.6, -7.3, -8.4, -7.1, -9.1, -7.4, -5.6), (-2.5, -5.8, 6.3, -.9, -2.2, -8.3, -5.4, -12, -1.1, -12.8, -10.4, -5.3, -.7, -3.4, -5, -3), (-3.8, -8.8, .4, -1.3, -3.5, -4.2, -10, -6.8, -5.4, -13, -8.6, -8.7, -4.5, -3.1, -5.2, -1.7), (-.6, -3.9, -9.4, -.2, -2.8, -6.6, -9.5, -7.5, -5.9, -7, -3.8, -2, -4.1, .6, 1.9, .7), (-.2, -1.6, .6, 6.2, 4.4, -2.7, -.6, -2.8, -3, -1.6, -3.8, -1.1, -.2, 4.3, 6.1, 6.7)),
    i=((.2, -3.7, -12.1, -4.8, .4, 3, 5.4, 5, -2.7, -9.1, -22.9, -16.3, -14.9, -5.7, .4, -6.1), (-.5, -3.6, -5.4, 2.4, 4, 5.8, -4, -6, -13.3, -7.6, -17, -4.3, .1, 4.8, 1.2, 2.2), (-.2, 2.1, 2.4, 8.2, 11.3, -2.3, -2.5, -9.4, -7.8, -3.9, -1.7, 1.7, 4.4, -1.6, -6.1, -2.8), (-.2, .8, 8, 10.4, 4.5, -5.5, -7.8, -9.6, -.1, -2.9, 1.3, -3, -3.3, -5, -3.1, -2.4), (-.4, -3, 8.8, 10.1, -4.3, -8.2, -9.5, -8.4, .2, -4.9, -9.1, -10.9, -7.1, -7.9, -9.8, -5.9), (-.5, 1.6, 5.2, 4, -.8, -3.9, -8.7, -3.8, 0, -14.6, -12.9, -9.5, -8, -9.1, -7.6, -5.5), (-.6, -.7, 1.1, -11.2, -9.1, -13.5, -8.3, -14, -11.8, -15.3, -13.1, -13.7, -14.7, -9.8, -8.2, -5.3), (-.4, 4.6, -2.7, -7.4, -7.4, -7.4, -10.5, -14, -16, -10.4, -18, -10.9, -13, -12, -7.6, -7)),
    o=((-3, -.8, -1.3, -8.5, -10.4, -7, -2.3, -4.2, -2.6, -.5, -5.1, -7.8, -6, -9.3, -18.6, -15.4), (-4.8, 2.8, -6.6, -3.2, -.5, 3, -2.7, -2.2, -3, -6.8, -4.7, -5.6, -8.1, -5, -2.4, -4.4), (-4, 1.8, 3.4, 0, 4.8, -6.5, -4.9, -13.9, -2.2, -6.4, -10, -5.6, -3.9, -5.2, -2.6, -5.5), (-1.1, -1.7, -1.3, 4.9, -.9, .1, -6.9, .8, -5.4, -3.2, -4.8, -2.4, .9, -.9, -7, -5.1), (.4, -4.2, -6.5, -2.9, 3.5, -.1, -4.6, -9.9, -5.3, -8.1, -6.3, -6.3, -6.1, -10.7, -5.6, -3.6), (-.4, -2.1, -.7, -1.9, -2.5, -3, -2.8, -10, -3.9, -8.5, -8.8, -9.5, -12, -2.1, -2.4, -4.5), (-1.5, -.1, -3.9, -2.1, 1.2, -5.9, -12.3, -6, -3.5, -6.5, -8.6, -7.5, -7.2, -1.9, -.6, -1.1), (-.6, 8.8, .4, 4.4, 2.6, -3.4, -12.8, 1.1, 2.8, 1.1, -12.2, -5, -.9, -4.8, -.9, 2)),
    u=((-.1, -2.9, -3.2, -10.3, -8.6, -5.8, -4.2, -7.2, -2.9, -4.2, -18.5, -15.3, -12.4, -7.3, -11.2, -14.5), (-.5, -.7, -7.3, -4.6, 1.1, .3, -9.4, -10.6, -8.8, -12.5, -12.4, -12, -13.9, -4.7, -1.6, -12.2), (-.1, 3.8, -.3, 6.6, 6.8, -3.6, 1.1, -6.3, -5.2, -5, -4, .8, .9, -8.7, -5.1, -2.3), (0, -.2, 5.2, 7.1, -2.2, .3, -1.5, -6.4, -5, -1.3, -3, -2.3, 2.2, -1.3, -3.4, 0), (-.1, -1.4, 1.7, 1.4, 3, -3.2, -4.8, -7.2, -3.3, -4.3, -3, -2.6, -.7, 5.8, -4.4, -.3), (0, -.3, 1.4, .4, .3, -5.8, -6, -11.7, -5.4, -.7, -5.8, -4.7, -5.4, -5.9, -4.8, -5.3), (-1.1, 4.2, -7, -9.5, -1.7, -10.1, -16.7, -2.6, -5.3, -10.2, -13.1, -14.2, -9.8, -7.8, -11.8, -4.9), (-.6, 8, -1.5, 7.1, -6.3, -11.2, 8.7, -8, -18.6, -5.7, -4, -12.4, -13.6, -6.2, -8.1, -3.7))).items()}
# The breath as measured held the noise of the room the singers stood in. What to take off it, dB, at these Hz: taking off more left nothing between the overtones, which was wrong too
ROOM = (600, 1000, 2000, 3500), (-17, -6, -7, 2)
# A v is mostly the voice growing duller while the lip nears the teeth. Its hiss (an estimate, dB at these Hz) has to stay this faint: 15 dB more was a scratch
LIP = (300, 1000, 2500, 5000, 9000, 14000), (-48, -40, -34, -33, -40, -54)
_g = np.random.default_rng(4); GRAIN = 4.5, [(per, _g.uniform(0, 6.28)) for per in (2.7, 3.7, 5.3)]          # small ups and downs of the throat between its resonances, fixed in pitch: how deep, dB, and how far apart, in semitones
SWING = 7.0                     # how far vibrato may swing an overtone, dB
HMM = 6.5                       # the breath before a hmm, through the nose. At 0.8, enough before a vowel, it was 40 dB under the hum and lost; at 8, a touch too loud
STEPS = 441                     # the mouth and the pitch are worked out this many times a second
_HZ = np.geomspace(180, 16000, 300)
def _through(f, at, wide):
    H = 1.0 + 0j
    for a, b in zip(at, wide): H = H * (a * a / (a * a - f * f + 1j * b * f))
    return H
def _slope():
    """what is left of the measured strengths when the resonances are taken out, smoothed: how the buzz itself falls off"""
    x = np.log2(_HZ); near = np.exp(-2 * ((x[:, None] - x) / 0.42) ** 2); near /= near.sum(1, keepdims=True)
    out = {v: near @ (np.interp(_HZ, _AT, TONE[v]) - 20 * np.log10(np.abs(_through(_HZ, *MOUTH[v][:2])))) - np.interp(_HZ, _AT, MEND[v]) for v in TONE}
    out |= {c: (out['u'] + out['o']) / 2 for c in MOUTH if c not in TONE}; out['y'] = out['y'] - 10 * np.clip(np.log2(_HZ / 1500), 0, 1); out |= {c: out[c] + BUZZ[c] * np.clip(np.log2(_HZ / 500), 0, 4) for c in BUZZ}; return out          # a bright y sweeps through the overtones as the mouth closes, like a phaser
SLOPE = _slope()
for _v in 'aeiou': MOUTH['v' + _v] = (tuple(np.exp(0.45 * np.log(np.array(MOUTH['v'][0])) + 0.55 * np.log(np.array(MOUTH[_v][0])))), tuple(0.5 * np.array(MOUTH['v'][1]) + 0.5 * np.array(MOUTH[_v][1])), -4.0, 0); SLOPE['v' + _v] = SLOPE['v']          # a light v: the mouth behind the lip is already in the vowel
def _ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def _hump(f, lo, hi): o = np.log2(np.maximum(f, 50)); return _ease((o - np.log2(lo) + 0.12) / 0.24) * (1 - _ease((o - np.log2(hi) + 0.12) / 0.24))
def _grain(f): x = 12 * np.log2(np.maximum(f, 50) / 440); return [GRAIN[0] * sum(w(2 * np.pi * x / per + a) for per, a in GRAIN[1]) for w in (np.sin, np.cos)]
def _smooth(x, n): k = np.hanning(n | 1); return np.convolve(np.pad(x, len(k) // 2, 'edge'), k / k.sum(), 'valid')
def sing(notes, r, size=1.0, sway=1.0, air=1.0, hum='throat', ways=None, solo=False):
    """one phrase, sung in one breath. notes: [(start in seconds, seconds, pitch, syllable, dB)], the first at 0.6 or later; a note with None for a syllable carries the last vowel on, and one that begins where the
    last one ends is joined to it. size: length of the throat against the usual one; sway: how much vibrato; air: how much breath; hum: where an mm sits (HUM); ways: for each note None, or how it grows or fades, in dB from its start to its end; solo: the singer in front, not one of a choir. -> mono, until 1.2 s after the last note"""
    T = max(a + d for a, d, *_ in notes) + 1.2; m = int(T * STEPS) + 1; t = np.arange(m) / STEPS; n = int(T * SR); tt = np.arange(n) / SR; fine = lambda x: np.interp(tt, t, x)
    st = np.full(m, float(notes[0][2])); since = np.zeros(m); loud = np.full(m, -90.0); breath = np.zeros(m); dip = np.zeros(m); over = np.zeros(m); deep = np.zeros(m); melts = np.zeros(m); moves = []; own = np.random.default_rng(int(abs(notes[0][2] * 100 + sum(d for _, d, *_ in notes) * 1000)))          # moves: (when the mouth begins to move, seconds it takes, the shape it goes to)
    for i, (a, d, p, syl, g) in enumerate(notes):
        joined = i > 0 and abs(sum(notes[i - 1][:2]) - a) < 0.02; tied = i + 1 < len(notes) and abs(a + d - notes[i + 1][0]) < 0.02; glide = (0.11 if joined else 0.09) * r.uniform(0.8, 1.3); scoop = r.uniform(0.3, 1.1)
        if solo:          # singers slide faster than we first had it, no two slides alike, and land a little past the note
            glide *= own.uniform(0.5, 1.1); scoop = own.normal(0.12, 0.4)
            if joined: far = p - notes[i - 1][2]; over += np.where(t > a, np.sign(far) * min(1, abs(far) / 2) * own.uniform(0.15, 0.65) * _ease((t - a + 0.02) / 0.05) * np.exp(-(t - a).clip(0) / 0.09), 0)
            full = own.uniform() < 0.67; deep = np.where(t > a, (48 * own.uniform(0.7, 1.25) if full else 7.0) if d > 0.8 else 10.0, deep)          # they give a long note a full vibrato or next to none
        if joined: go = _ease((t - a + glide * 0.6) / glide); st = np.where(t > a - glide, st * (1 - go) + p * go, st)
        else: st = np.where(t > a - 0.2, p - scoop * (1 - _ease((t - a + 0.02) / 0.13)), st)          # from a little below
        since = np.where(t > a, t - a, since); arc = 2.6 * np.sin(np.pi * np.clip((t - a) / d, 0, 1) ** 0.8) - 1.3 if d > 0.8 else 0.0
        if ways and ways[i]: arc = np.interp((t - a) / d, np.linspace(0, 1, len(ways[i])), ways[i])
        up = _ease((t - a + 0.03) / (0.05 if joined else 0.16)); loud = np.where((t >= a - 0.03) & (t < a + d + 0.6), np.where(up < 1, 10 * np.log10(10 ** (loud / 10) * (1 - up) + 10 ** ((g + arc) / 10) * up), g + arc), loud)
        if not joined: breath += np.exp(-((t - a + 0.02) / 0.07) ** 2)
        if not tied: off = 0.32 * r.uniform(0.8, 1.2); loud = np.where(t > a + d - off, loud - 60 * _ease((t - (a + d - off)) / (off * 1.9)) ** 1.5, loud); breath += 0.8 * np.exp(-((t - a - d + 0.05) / 0.12) ** 2)
        if syl is None and i: continue
        syl = (syl or 'a').replace('mm', HUM[hum])
        if syl[-1] in BUZZ and joined: dip += 5.0 * np.exp(-((t - a + 0.03) / 0.05) ** 2)          # with no consonants to part them, the notes of a hum are parted by the breath
        body, _, second = syl.partition('>'); first, vowel = body[:-1], body[-1]; at = a - 0.10 * len(first) if joined else a - 0.06
        if not joined: moves.append((a - 0.45, 0.2, first[0] if first and first[0] != 'h' else vowel))          # after a rest the mouth is in place before the sound comes
        for c in first:
            if c == 'h': breath += (HMM if solo and vowel in BUZZ else 0.8) * np.exp(-((t - at - 0.02) / 0.075) ** 2)
            else: moves.append((at - 0.02, 0.10, c + vowel) if solo and c == 'v' and vowel in TONE else (at - 0.02, 0.08, c)); at += 0.13
        if joined or first: moves.append((at - 0.02 if first else a - 0.05, 0.11, vowel))
        if second:
            whole = d
            for b, e, _, s, _ in notes[i + 1:]:
                if s is not None or abs(a + whole - b) > 0.02: break
                whole += e
            moves.append((a + whole * 0.4, min(whole * 0.35, 0.24), second) if solo else (a + whole * 0.35, whole * 0.35, second))          # quickly: on a slow way from ee to oo the mouth lights up one overtone after another, heard as "oyuuu" with a warble
            begin, long = moves[-1][:2]; melts = np.maximum(melts, _ease((t - begin + 0.06) / 0.06) * (1 - _ease((t - begin - long) / 0.06)))
    moves.sort(key=lambda x: x[0]); shape = {moves[0][2]: np.ones(m)}
    for at, long, s in moves[1:]: go = _ease((t - at) / long); shape = {k: x * (1 - go) for k, x in shape.items()}; shape[s] = shape.get(s, 0) + go
    for at, long, _ in moves[1:]: melts = np.maximum(melts, _ease((t - at + 0.05) / 0.05) * (1 - _ease((t - at - long) / 0.05)))          # when the mouth is on its way
    if 'u' in shape: open_ = 0.45 * np.clip((st - 68) / 8, 0, 1); shape['o'] = shape.get('o', 0) + shape['u'] * open_; shape['u'] = shape['u'] * (1 - open_)          # nobody can keep an "oo" closed on a high note: it opens towards "oh"
    shape = {s: x for s, x in shape.items() if x.max() > 1e-3}; bell = np.hanning(25); bell /= bell.sum()
    def drift(rate): k = int(T * rate) + 3; return np.convolve(np.interp(t, np.arange(k) / rate, r.normal(0, 1, k)), bell, 'same')
    slow = drift(0.9); swing = 2 * np.pi * np.cumsum(5.0 + 0.35 * drift(1.2)) / STEPS + r.uniform(0, 6.28)
    if solo:
        deep = sway / 0.8 * np.convolve(deep, np.hanning(45) / np.hanning(45).sum(), 'same') * _ease((since - 0.35) / 0.8) * (1 + 0.25 * drift(0.9)); w = int(0.10 * STEPS) | 1
        settled = _smooth(1 - np.clip(np.max(np.lib.stride_tricks.sliding_window_view(np.pad(np.abs(np.gradient(st)) * STEPS, w // 2, 'edge'), w), 1) / 6, 0, 1), int(0.06 * STEPS)); st = st + over          # settled: 0 while the pitch slides
    else: deep = sway * SWAY * _ease((since - LATE) / 1.5) * (1 + 0.3 * slow)
    f0 = 440 * 2 ** ((st - 69 + ((4 if solo else 8) * drift(1.5) + (4 if solo else 7) * drift(5) + 4.5 * drift(18) + deep * np.sin(swing)) / 100) / 12); loud = loud + 0.8 * drift(4) + 0.5 * drift(12) + 0.7 * deep / 42 * np.sin(swing + 0.8) - dip + sum(x * (MOUTH[s][2] if len(MOUTH[s]) > 2 else 0) for s, x in shape.items())
    at = np.exp(sum(x[:, None] * np.log(np.array(MOUTH[s][0])) for s, x in shape.items())) / size; wide = sum(x[:, None] * np.array(MOUTH[s][1]) for s, x in shape.items())
    at[:, 0] = np.maximum(at[:, 0], f0 * 1.03); at[:, 1] = np.maximum(at[:, 1], at[:, 0] + 150)          # a singer opens the mouth so that its lowest resonance is never below the note
    ph = 2 * np.pi * np.cumsum(fine(f0)) / SR; bright = np.clip(loud, -14, 3); tones = []; power = np.zeros(m)
    for h in range(1, int(15000 / f0.min()) + 1):
        f = f0 * h; H = _through(f, at.T, wide.T)
        for s, x in shape.items():
            if len(MOUTH[s]) > 3 and MOUTH[s][3]: H = H * (1 - 0.9 * x * np.exp(-(np.log2(f / MOUTH[s][3]) / 0.25) ** 2))
        res = 20 * np.log10(np.abs(H) + 1e-9); turned = 0
        if solo and melts.any():          # an overtone goes a nearly straight way from one sound to the next: left to the passing resonance it flared up by 20 dB for a moment, heard as a warble or a blip
            way = sum(x * 20 * np.log10(np.abs(_through(f, [np.maximum(np.array(MOUTH[s][0][k]) / size, f0 * 1.03 if k == 0 else 0) if k != 1 else np.maximum(MOUTH[s][0][1] / size, np.maximum(MOUTH[s][0][0] / size, f0 * 1.03) + 150) for k in range(5)], MOUTH[s][1])) + 1e-9) for s, x in shape.items()); res = res + melts * (np.clip(res, way - 2, way + 2) - res)
        dB = res + sum(x * np.interp(np.log(f * size), np.log(_HZ), SLOPE[s]) for s, x in shape.items()) + 0.35 * bright * np.log2(np.maximum(f, 300) / 300) + 0.9 * drift(3) * min(1, h / 4)          # louder is brighter
        if solo:
            for s, x in shape.items():
                if s not in TONE: continue
                low, high = (np.interp(st, RING[0], q) for q in RING[1][s])
                if h > 1: dB = dB + x * np.interp(st, HIGH[0], HIGH[1][s]) * (1.0 if h < 4 else 0.6)
                dB = dB + x * (low * _hump(f, 2000, 2800) + high * _hump(f, 2800, 4300) + 5 * _hump(f, 4300, 8000))
                if h <= 16: dB = dB + x * np.interp(st, SOLO[0], SOLO[1][s][:, h - 1])
            up, turned = (x * settled * (0.1 if h == 1 else 1) for x in _grain(f)); dB = dB + up; turned = -0.115 * turned          # vibrato carries every overtone over bumps of its own, so that one swells while the next one fades: what a listener called subharmonics in the real singers. In a slide they would leap
        a = 10 ** (np.where(f > 15000, -200, dB) / 20); power += a ** 2; tones.append((a, np.unwrap(np.angle(H)) + turned))
    if solo:
        A = 20 * np.log10(np.array([a for a, _ in tones]) + 1e-9); still = np.convolve(np.pad(settled * (1 - melts), 12, 'edge'), bell, 'valid')
        for x in A: away = x - _smooth(x, int(0.40 * STEPS)); x += still * (SWING * np.tanh(away / SWING) - away)
        A -= 10 * np.log10(np.sum(10 ** (A / 10), 0))
        for (a0, d0, *_), (a, d, *_) in zip(notes, notes[1:]):          # from note to note none of them rises above the straight way between the two
            if abs(a0 + d0 - a) > 0.02: continue
            b, e = int((a - 0.24) * STEPS), int((a + min(0.18, d * 0.6)) * STEPS); u = np.linspace(0, 1, e - b); line = A[:, b:b + 1] * (1 - u) + A[:, e:e + 1] * u + 1.5; more = A[:, b:e] - line; A[:, b:e] = np.where(more > 0, line + 1.5 * np.tanh(more / 1.5), A[:, b:e])
        tones = [(10 ** (x / 20), turn) for x, (_, turn) in zip(A, tones)]; power = np.maximum(sum(a ** 2 for a, _ in tones), 0.5)
    gain = 10 ** (loud / 20) / np.sqrt(power); out = sum(fine(a * gain) * np.cos(h * ph + fine(turn)) for h, (a, turn) in enumerate(tones, 1))
    # the breath goes through the same mouth. It comes in puffs, one each time the vocal folds open, and gathers in the resonances of the upper throat, which move a little all the time
    X = np.fft.rfft(r.normal(0, 1, n)); f = np.fft.rfftfreq(n, 1 / SR); octave = np.log2(np.maximum(f, 100) * size); hiss = np.zeros(n); mix = 0.5 + 0.5 * np.clip(fine(drift(1.5)) * 1.5, -1, 1)
    for s, x in shape.items():
        level = 10 ** ((np.interp(np.log(f * size + 1), np.log(_AT), np.array(AIR.get(s, AIR['u'])) + (0 if s in AIR else 6 if s == 'v' else -4)) + 28.3) / 20) * (f > 150)
        if solo: level = level * 10 ** (np.interp(np.log2(np.maximum(f, 50)), np.log2(ROOM[0]), ROOM[1]) / 20)
        if solo and s[0] == 'v': level = 10 ** (np.interp(np.log2(np.maximum(f, 50)), np.log2(LIP[0]), LIP[1]) / 20)
        for share in (np.sqrt(mix), np.sqrt(1 - mix)):
            peaks = np.log2(np.array(MOUTH[s][0][2:] + (6300, 7900, 9600, 11800)) * np.exp(r.normal(0, 0.035, 7))); gather = np.clip((f - 2300) / 500, 0, 1) * (13 * np.max([np.exp(-((octave - p) / 0.085) ** 2) for p in peaks], 0) - 7.5)
            hiss += np.fft.irfft(X * level * 10 ** (gather / 20), n) * share * fine(x)
    return out + air * hiss * (fine(10 ** (np.maximum(loud, -40) / 20)) * (1 + (0.7 + (0.3 * fine(sum((x for s, x in shape.items() if s[0] == 'v'), np.zeros(m))) if solo else 0)) * np.cos(ph) * np.minimum(1, 900 / fine(f0))) + 0.85 * fine(breath * 10 ** (np.mean([g for *_, g in notes]) / 20)))
