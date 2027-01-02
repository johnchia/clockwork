# A big kit in a room: a kick with towels in it, a deep snare and three big toms. Each drum is put together octave by octave, and the tables say how much of each octave there is at each moment.
# The kick's were measured from two strokes on a video; the snare's and the toms' from Big Rusty Drums (Karoryfer Samples, CC0), at a hard and a soft stroke. No recording is used, only the measurements.
# When each octave comes and goes matters as much as how much of it there is, as a listener heard: the wires under a snare are loudest long after the stick (when they came with it, it was a rimshot), and the highs of a tom come with the stick and go
# (when they came later, it was made of "a mysterious material", and when they lingered, it was dull; when the stick was louder than measured, the note was gone and only a thud was left).
import numpy as np
from ..dsp import SR, fade_out, ring

EDGES = np.array((0, 5, 15, 40, 90, 180, 350, 700)) / 1000; MIDDLE = np.array((.0025, .010, .027, .063, .132, .26, .51)); OCTAVES = ((40, 80), (80, 160), (160, 320), (320, 640), (640, 1250), (1250, 2500), (2500, 5000), (5000, 12000))
# dB against the whole stroke: a row for each octave, a column for each stretch of time between EDGES
TABLES = {
    'kick': dict(
        hard=((-48.7, -32.1, -5.5, -8.5, -8, -23.4, -36.3), (-32.1, 3, -7.5, -25.3, -22.5, -24.6, -33.3), (-10.9, -28.4, -30.2, -20.1, -30.1, -32, -37.6), (-71.5, -48.9, -47, -53.4, -52.5, -67.8, -78.2), (-32.6, -37.8, -35.3, -41.1, -45.2, -52.1, -59.4), (-32, -42, -41.4, -40, -44.9, -54.7, -60.1), (-34.4, -49.7, -45.9, -45.1, -47.4, -57.8, -66.2), (-45, -71.4, -52.7, -50.4, -52, -64.4, -69.7)),
        soft=((-6.2, -30.6, -8.8, -3.4, -5.4, -18.7, -30.5), (-46.4, -1.4, -6.9, -27.8, -23, -23.7, -36.5), (-18.5, -43.1, -44.5, -25, -37, -42.3, -51.1), (-86.2, -71.2, -43.6, -48.6, -60.9, -59.5, -80.8), (-46.8, -55.6, -44.5, -51.7, -54.4, -59, -63.8), (-47.5, -57.1, -55.3, -54.6, -56.5, -66.9, -65.2), (-48.1, -65.1, -60.3, -59.5, -62, -76.4, -65.6), (-60.3, -77.4, -71.2, -65.3, -69.1, -69.4, -61.2))),
    'snare': dict(
        hard=((-26, -25, -31, -35, -40, -43, -45), (-10, -8, -13, -17, -24, -32, -37), (-10, -11, -10, -16, -22, -31, -36), (-14, -12, -10, -14, -22, -30, -39), (-19, -22, -17, -20, -25, -32, -45), (-26, -27, -22, -19, -23, -30, -43), (-33, -37, -22, -17, -21, -29, -43), (-45, -47, -26, -23, -26, -36, -52)),
        soft=((-23, -20, -24, -31, -34, -35, -40), (-10, -8, -13, -18, -25, -31, -36), (-12, -13, -11, -16, -22, -29, -33), (-14, -10, -9, -15, -23, -28, -35), (-26, -25, -19, -21, -28, -35, -47), (-33, -30, -21, -20, -25, -31, -44), (-40, -29, -17, -17, -22, -30, -43), (-46, -34, -22, -21, -27, -36, -50))),
    'tom-high': dict(
        hard=((-40.9, -56.8, -41.7, -44.2, -48.5, -53.7, -55.3), (-11, -14.1, -8, -10.8, -14.8, -32.8, -30.2), (-11.1, -9.8, -2.3, -6.2, -25.7, -21.9, -24.7), (-27.4, -17.2, -20.5, -20, -22.9, -26.5, -30.8), (-29.8, -28.5, -24.7, -24.3, -30.4, -37.5, -48.4), (-28.3, -29.8, -31.3, -33.9, -39.7, -49.7, -62.8), (-30.8, -36.8, -41.5, -45.5, -47.4, -53.1, -56.8), (-44.8, -57.2, -59.6, -50.8, -53.1, -58.8, -60.3)),
        soft=((-19.4, -30.8, -17, -13.6, -19.4, -24.6, -26.4), (-12.5, -15.2, -6.9, -7, -9.4, -10.2, -15.5), (-11.7, -18.8, -4.9, -9.6, -19.2, -23.6, -26.3), (-41, -22.1, -27.5, -22.7, -23.5, -26.6, -31.2), (-39.3, -27.5, -31.4, -29.9, -34.8, -41.4, -52.6), (-39.1, -40, -38.7, -42.8, -48.6, -57.4, -70.4), (-45.4, -50.1, -54, -54.9, -52.3, -61, -70.6), (-61.9, -82.5, -58.8, -58.3, -55.7, -66.9, -65.2))),
    'tom-mid': dict(
        hard=((-41.9, -53.3, -34.6, -51.1, -52.4, -59.2, -61.2), (-10.2, -12.6, -6.9, -8, -13, -15.6, -29.5), (-11.7, -10.7, -4.4, -3.1, -32, -22.6, -31), (-28.8, -24.7, -24.1, -24.2, -27.9, -35.5, -47.9), (-24.6, -28.5, -27.4, -31.6, -35.2, -45.5, -58.3), (-26.6, -32.8, -32.5, -36.1, -44.3, -51.6, -72.8), (-34.8, -39.2, -41.1, -47.6, -51.7, -58.8, -77.2), (-47.2, -56.2, -65.6, -57.5, -58.3, -66.3, -74.5)),
        soft=((-14.9, -24.2, -18, -38.2, -40.9, -44.2, -45.4), (-13.6, -12.4, -4.9, -6.8, -8.4, -11.9, -26.9), (-14.5, -18.6, -9.6, -8.1, -24.3, -29.1, -30), (-25.6, -26, -24.9, -27.6, -30.4, -40.6, -50.9), (-27.8, -41.2, -31.6, -35.8, -41.8, -49.3, -54.9), (-34.9, -44.1, -38.4, -43.5, -50.3, -57.9, -82.1), (-43.8, -50.7, -53.9, -55.8, -56.9, -66.3, -76.9), (-56.5, -74.9, -69.5, -60.6, -62.9, -71.3, -67.5))),
    'tom-low': dict(
        hard=((-38.8, -7.4, -7.9, -6.4, -6.8, -19.7, -51.2), (-29.8, -18.3, -6.9, -10.2, -21, -28.8, -32.3), (-7.9, -5.9, -29, -16.3, -20.9, -25, -35.4), (-24.5, -25.2, -25.3, -24.8, -30.3, -36.9, -43.1), (-22.3, -26.7, -29, -29, -36.9, -48.2, -57.4), (-23.9, -29.9, -35.5, -37.9, -44, -52.3, -65.6), (-30.9, -39.2, -44.2, -45.8, -48, -55.2, -67.9), (-48.2, -67.2, -55.8, -52.4, -52.9, -62.8, -73.9)),
        soft=((-32.4, -7.3, -5.8, -5.9, -12, -35.2, -49.4), (-27.3, -20.6, -6.9, -8.5, -21.8, -28.5, -36.1), (-19.8, -6, -35.8, -16.8, -22.1, -29, -34.2), (-23.3, -31.9, -26.3, -28.1, -29.2, -40.6, -46.5), (-29.8, -33.7, -33.3, -34.9, -43.7, -50.9, -62.8), (-36.9, -38.1, -45, -46, -48.8, -57.6, -66.9), (-39.8, -54.2, -54.8, -51.6, -50.6, -58.9, -69.8), (-51.3, -68.7, -62.1, -56.5, -55.8, -66.3, -64.4))),
    'tight': dict(
        hard=((-35, -29, -30, -47, -57, -66, -74), (-14, -9, -6, -7, -16, -26, -39), (-15, -16, -13, -17, -23, -32, -39), (-15, -17, -13, -18, -23, -31, -46), (-20, -19, -20, -22, -25, -33, -47), (-27, -28, -25, -22, -24, -31, -45), (-31, -32, -28, -21, -21, -29, -44), (-39, -44, -33, -26, -27, -36, -53)),
        soft=((-29, -21, -22, -40, -51, -61, -66), (-11, -7, -6, -10, -18, -26, -38), (-16, -12, -15, -17, -22, -31, -41), (-18, -18, -17, -22, -24, -34, -47), (-29, -28, -23, -24, -28, -36, -49), (-33, -31, -25, -21, -25, -32, -46), (-38, -38, -22, -18, -22, -29, -44), (-44, -49, -26, -22, -27, -36, -52))),
    'tight-edge': dict(
        hard=((-23, -23, -30, -39, -49, -54, -63), (-9, -7, -15, -20, -25, -35, -45), (-10, -12, -10, -14, -21, -29, -40), (-15, -18, -13, -17, -22, -30, -44), (-16, -18, -18, -18, -24, -31, -45), (-22, -23, -20, -18, -22, -29, -42), (-27, -28, -23, -17, -20, -27, -41), (-34, -40, -28, -22, -25, -34, -51)),
        soft=((-21, -18, -21, -25, -27, -26, -30), (-10, -6, -6, -11, -23, -33, -40), (-21, -13, -15, -19, -27, -34, -43), (-24, -18, -18, -21, -26, -33, -43), (-22, -23, -20, -24, -28, -35, -44), (-28, -25, -19, -21, -25, -31, -41), (-32, -29, -19, -20, -23, -30, -39), (-36, -38, -26, -25, -30, -35, -34))),
    'tight-rim': dict(
        hard=((-41, -33, -27, -29, -50, -66, -73), (-15, -10, -13, -22, -25, -35, -46), (-8, -8, -11, -12, -19, -30, -39), (-12, -15, -15, -19, -24, -31, -44), (-21, -19, -20, -22, -27, -35, -48), (-15, -16, -18, -21, -24, -31, -45), (-21, -24, -24, -22, -24, -32, -46), (-22, -33, -30, -27, -29, -39, -56)),
        soft=((-34, -30, -26, -35, -54, -61, -70), (-15, -13, -13, -22, -25, -35, -47), (-7, -5, -13, -13, -19, -29, -38), (-13, -17, -16, -19, -23, -33, -44), (-22, -19, -20, -24, -29, -36, -50), (-16, -21, -17, -21, -25, -32, -45), (-25, -27, -24, -21, -25, -32, -47), (-28, -38, -29, -25, -29, -39, -52))),
    'tight-stick': dict(
        hard=((-26, -23, -22, -28, -44, -54, -62), (-22, -15, -19, -22, -30, -40, -52), (-17, -14, -13, -17, -23, -32, -45), (-13, -5, -9, -16, -19, -28, -40), (-18, -12, -12, -17, -23, -31, -45), (-19, -17, -20, -22, -26, -33, -47), (-23, -26, -25, -23, -27, -34, -49), (-26, -34, -31, -28, -32, -42, -58)),
        soft=((-24, -19, -18, -31, -46, -56, -59), (-16, -13, -15, -21, -26, -36, -48), (-12, -12, -10, -14, -21, -30, -41), (-13, -6, -12, -16, -19, -29, -42), (-19, -14, -16, -20, -24, -31, -44), (-26, -22, -22, -21, -26, -33, -46), (-38, -34, -21, -19, -24, -31, -46), (-44, -40, -26, -24, -30, -39, -53))),
}
# main: the lowest tone, Hz; glide: how much higher it starts at a hard stroke, because the skin is stretched, and how fast it settles, s; low: the other clear tones and their weights; long: seconds
DRUMS = {
    'kick': dict(main=52.0, glide=(.85, .013), low=((93, .8), (106, .9), (124, 1.0), (141, .7), (186, .7), (214, .6), (263, .6)), long=.9, name='towels'),
    'tom-high': dict(main=106.0, glide=(.07, .03), low=((112, .25), (126, .25), (194, .7), (203, 1.0), (212, .5), (223, .4), (237, .3), (290, .3)), long=1.5, name='high'),
    'tom-mid': dict(main=91.0, glide=(.08, .04), low=((97, .25), (110, .2), (173, .5), (182, 1.0), (191, .5), (203, .35), (262, .3)), long=1.6, name='mid'),
    'tom-low': dict(main=62.5, glide=(.07, .04), low=((67, .2), (113, .5), (119, .6), (136, .7), (145, 1.0), (166, .9), (178, .5), (219, .5), (268, .3)), long=1.8, name='low'),
    'snare': dict(glide=(.06, .015), low=((144, 1.0), (134, .5), (151, .5), (168, .45), (192, .5), (270, .8), (304, .6), (318, .5), (337, .6), (352, .5), (368, .7), (427, .4), (489, .4), (561, .35)), long=.9),
    # a smaller, tighter snare, tuned up by `up`, struck in the middle, near the edge, on skin and rim at once, and with the stick laid across it
    'tight': dict(glide=(.05, .012), low=((144, 1.0), (165, .35), (222, .3), (263, .4), (284, .3), (305, .3), (373, .5), (390, .35), (461, .3)), long=.9, up=1.3),
    'tight-edge': dict(glide=(.03, .012), low=((118, .5), (146, .6), (193, 1.0), (270, .6), (322, .8), (347, .7), (364, .5), (462, .5), (555, .5)), long=.9, up=1.3),
    'tight-rim': dict(glide=(.05, .012), low=((152, .7), (163, 1.0), (233, .6), (246, .7), (263, .8), (272, .6), (355, .5), (386, .6), (407, .5), (520, .3)), long=.9, up=1.3),
    'tight-stick': dict(glide=(.01, .01), low=((163, .9), (262, .5), (294, .5), (320, .7), (356, .6), (374, 1.0), (397, .8), (435, .5), (493, .5), (610, .3)), long=.7, up=1.2)}

def table(kind, hard, r, uneven): return np.array(TABLES[kind]['soft']) * (1 - hard) + np.array(TABLES[kind]['hard']) * hard + r.normal(0, uneven, (8, 1))          # no two strokes are quite alike
def course(row, t):
    """how loud an octave is at each moment, from its row of the table"""
    power = np.array(row) - 10 * np.log10(np.diff(EDGES)); fall = min((power[-1] - power[-2]) / (MIDDLE[-1] - MIDDLE[-2]), -40.0); T, P = np.r_[MIDDLE, 2.0], np.r_[power, power[-1] + fall * (2.0 - MIDDLE[-1])]; late = np.clip((t - .06) / .08, 0, 1)
    return 10 ** ((np.interp(np.log(t + 1e-4), np.log(T), P) * (1 - late) + np.interp(t, T, P) * late) / 20)
def octave(X, a, z, n):
    """noise between a and z Hz"""
    at = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1); y = np.fft.irfft(X * np.clip(np.log2(at / a) / .3 + .5, 0, 1) * np.clip(np.log2(z / at) / .3 + .5, 0, 1), n); return y / y.std()
_crowds = {}
def crowd(name):
    """the many modes of a skin from 320 to 2500 Hz, the same for a drum every time, and so close together that none stands out: a few clear ones sound like metal or glass"""
    if name not in _crowds: r = np.random.default_rng([77, sum(map(ord, name))]); _crowds[name] = {b: (np.sort(np.exp(r.uniform(np.log(OCTAVES[b][0]), np.log(OCTAVES[b][1]), m))), 10 ** (r.normal(0, 2, m) / 20)) for b, m in ((3, 34), (4, 60), (5, 100))}
    return _crowds[name]
def skin(kind, vel, r):
    """a kick or a tom"""
    K = DRUMS[kind]; n = int(K['long'] * SR); t = np.arange(n) / SR; hard = float(np.clip((vel - .25) / .75, 0, 1)); L = table(kind, hard, r, .35); X = np.fft.rfft(r.normal(0, 1, n)); x = np.zeros(n); home = 0 if K['main'] < 80 else 1
    up = K['glide'][0] * (.4 + .6 * hard) * np.exp(-t / K['glide'][1]); turn, steady = (2 * np.pi * np.cumsum(1 + k * up) / SR for k in (1, .3))          # the lowest tone glides more than the others
    for b, ((a, z), row) in enumerate(zip(OCTAVES, L)):
        if b < home: continue
        if b < 3:
            own = [(f, w * 10 ** (r.normal(0, 1) / 20)) for f, w in K['low'] if a <= f < z]
            if b == home: y = np.sin(K['main'] * turn) + sum(.45 * w * np.sin(f * steady + .3) for f, w in own)
            else: y = sum(w * np.sin(f * steady + .3 * i) for i, (f, w) in enumerate(own))
            y = y * np.sqrt(2 / (1.0 * (b == home) + sum(w * w * (.2 if b == home else 1) for _, w in own)))
        elif b < 6: f, w = crowd(K['name'])[b]; y = ring(w * 10 ** (r.normal(0, 1, len(f)) / 20) * np.exp(1j * r.uniform(0, 6.283, len(f))), 2j * np.pi * f, n) * np.sqrt(2 / (w ** 2).sum())
        else: y = octave(X, a, z, n)
        x += y * course(row, t) * np.sin(np.pi / 2 * np.minimum(1, t / (.003 if b < 2 else .0008))) ** (1 if b < 2 else 2)
    return x
def snare(kind, vel, r, tones=None, tilt=None):
    """a skin with wires under it. tones: how much stronger or weaker each clear tone is, from where the stick lands; tilt: dB for each octave"""
    K = DRUMS[kind]; n = int(K['long'] * SR); t = np.arange(n) / SR; hard = float(np.clip((vel - .25) / .75, 0, 1)); L = table(kind, hard, r, .4); X = np.fft.rfft(r.normal(0, 1, n)); x = np.zeros(n)
    turn = 2 * np.pi * np.cumsum(1 + K['glide'][0] * (.35 + .65 * hard) * np.exp(-t / K['glide'][1])) / SR; spot = {f: 10 ** (r.normal(0, 1.2) / 20) * (tones[i % len(tones)] if tones is not None else 1.0) for i, (f, _) in enumerate(K['low'])}; L = L if tilt is None else L + np.asarray(tilt)[:, None]
    for (a, z), row in zip(OCTAVES, L):
        own = [(f, w * spot[f]) for f, w in K['low'] if a <= f < z]
        y = sum(w * np.sin(f * turn) for f, w in own) * np.sqrt(2 / sum(w * w for _, w in own)) if own else octave(X, a, z, n)
        x += y * course(row, t) * np.sin(np.pi / 2 * np.minimum(1, t / .0012)) ** (1 if a < 300 else 2)
    return x
_peaks = {}
def drum(kind):
    """the drum as a function of strength and random numbers, like those in drums.py"""
    play = snare if kind == 'snare' else skin
    def hit(vel, r):
        if kind not in _peaks: _peaks[kind] = np.median([np.abs(play(kind, .8, np.random.default_rng(i))).max() for i in range(5)])
        return vel * fade_out(np.tanh(.8 * play(kind, vel, r) / _peaks[kind]) / np.tanh(.8), 80)
    return hit
WAYS = {'': 'tight', 'e': 'tight-edge', 'r': 'tight-rim', 'x': 'tight-stick'}
LIFT = {'': 1.0, 'e': 0.8, 'r': 2.0, 'x': 0.85}
# the shapes in which a round skin moves, lowest first: how many lines cross it, and where the circle of each lies
SHAPES = ((0, 2.405), (1, 3.832), (2, 5.136), (0, 5.520), (3, 6.380), (1, 7.016), (4, 7.588), (2, 8.417), (0, 8.654), (5, 8.771))
def bessel(m, x): u = (np.arange(64) + 0.5) / 64 * np.pi; return float(np.cos(m * u - x * np.sin(u)).mean())
def moved(spot):
    """how much a stroke at this spot moves each shape, against one a fifth of the way out: in the middle only the round shapes, further out the others wake up"""
    a = np.array([[np.hypot(bessel(m, z * x), 0.12) for m, z in SHAPES] for x in (spot, 0.2)]); return np.clip(a[0] / a[1], 0.25, 3.0)
def tight_snare(vel, r):
    """a dry, tight snare that is played in several ways, which the song writes as a letter after the step (Stroke, in notation.py). Where the stick lands decides which tones of the skin sound, and how it is held how much of the tip and of the wires is heard,
    so no two strokes are alike"""
    way = getattr(vel, 'way', ''); way = way if way in WAYS else ''; spot = getattr(vel, 'spot', None); spot = r.uniform(0.05, 0.4) if spot is None else spot; rim = getattr(vel, 'rim', 0.0) if way == '' else 0.0; left = getattr(vel, 'left', False); vel = float(vel)
    tones = moved(spot); wires, tip = r.normal(0, 1.8) - 1.5 * left, r.normal(0, 2.0) + 5 * (vel - 0.6) - 1.5 * left; tilt = np.array([0, 20 * np.log10(tones[0]), r.normal(0, 1), r.normal(0, 1.5), tip * 0.6, tip, wires, wires]); tune = DRUMS[WAYS[way]]['up'] * (1 + 0.012 * (vel - 0.6)) * r.uniform(0.992, 1.008); dry = r.uniform(0.8, 1.25)
    def one(kind):
        if kind not in _peaks: _peaks[kind] = np.median([np.abs(snare(kind, .8, np.random.default_rng(i))).max() for i in range(5)])
        y = snare(kind, vel, r, tones, tilt) / _peaks[kind]; n = len(y); m = int(n / tune); y = np.fft.irfft(np.fft.rfft(y)[:m // 2 + 1], m) * m / n; return y * np.exp(-np.arange(m) / SR * 5 * dry)          # played faster, which tunes it up and makes it drier
    x = one(WAYS[way])
    for kind, much in (('tight-edge', float(np.clip((spot - 0.3) / 0.5, 0, 0.8)) if way == '' else 0.0), ('tight-rim', rim)):
        if much > 0.02: y = one(kind); m = min(len(x), len(y)); x = x[:m] * np.sqrt(1 - much) + y[:m] * np.sqrt(much) * (1.5 if kind == 'tight-rim' else 1.0)
    return LIFT[way] * vel ** 1.15 * fade_out(np.tanh(.8 * x) / np.tanh(.8), 60)
