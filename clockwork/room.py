# The room every instrument stands in: a wooden recital room. The first reflections off its walls, floor and ceiling are worked out
# from where each instrument stands, so near things sound near and far things far; after them comes one tail shared by everything.
import numpy as np
from .dsp import SR, at_once, env, hp, lp
SIZE = (9.0, 11.0, 4.5)                  # metres: width, depth, height
EARS = (4.5, 2.2, 1.5)                   # where the listener is, facing down the room
TAIL = 0.95                              # seconds for the tail to fall 60 dB (the highs go sooner)
BLOCK = 1 << 16
#            where it stands           early   tail   (dB: how much of each the instrument gets, against its direct sound)
PLACES = dict(
    lead=    ((5.6, 4.0, 1.0),        -17.0, -12.5),      # the glockenspiels: close, red to the right and blue to the left. Little early sound: on pure tones it makes some notes louder than others
    follow=  ((3.3, 4.0, 1.0),        -17.0, -12.5),
    chords=  ((4.7, 4.8, 1.0),        -17.0, -12.0),
    kick=    ((4.3, 6.0, 0.4),        -19.0, -24.0),      # the kit: in the middle of the room, kept fairly dry
    snare=   ((4.7, 6.0, 0.8),        -11.0, -13.0),
    hats=    ((5.3, 6.0, 1.0),        -16.0, -20.0),
    organL=  ((1.8, 9.8, 2.6),         -9.0,  -9.0),      # the organ: across the back wall, its two sides apart
    organR=  ((7.2, 9.8, 2.6),         -9.0,  -9.0),
    pedal=   ((4.5, 10.0, 1.5),       -18.0, -18.0),
    far=     ((0.8, 10.5, 1.0),        -4.0,   0.0),      # the far-off knock: the far corner
    guitar1= ((2.6, 5.0, 0.8),        -14.0, -12.0),
    guitar2= ((6.6, 5.0, 0.8),        -14.0, -12.0),
    guitar3L=((2.0, 6.5, 0.8),        -14.0, -12.0),
    guitar3R=((7.0, 6.5, 0.8),        -14.0, -12.0),
    wallL=   ((1.4, 7.5, 0.8),        -14.0, -13.0),
    wallR=   ((7.6, 7.5, 0.8),        -14.0, -13.0),
    stringsL=((2.0, 9.0, 1.2),        -11.0,  -9.0),
    stringsR=((7.0, 9.0, 1.2),        -11.0,  -9.0),
    feedback=((3.2, 6.0, 1.0),        -13.0,  -9.0),
    toms=    ((4.2, 6.2, 0.8),        -10.0, -10.0),
    piano=   ((3.4, 4.6, 1.1),        -14.0, -12.0),      # the grand: nearer than the kit, to the left of it
    foot=    ((3.9, 6.0, 0.8),        -14.0, -15.0),
    ride=    ((5.6, 6.0, 1.2),        -14.0, -14.0),
    kalimba= ((5.3, 3.8, 1.0),        -15.0, -11.0),
    flute=   ((3.7, 5.2, 1.5),        -14.0,  -8.0),
    padL=    ((1.8, 9.0, 2.0),        -12.0,  -8.0),
    padR=    ((7.2, 9.0, 2.0),        -12.0,  -8.0),
    airL=    ((1.0, 10.0, 3.0),       -20.0, -14.0),
    airR=    ((8.0, 10.0, 3.0),       -20.0, -14.0),
    hands=   ((3.8, 5.6, 0.9),        -11.0, -11.0),
    shaker=  ((5.8, 5.6, 1.2),        -14.0, -15.0),
    clap=    ((4.6, 6.0, 1.1),        -11.0, -11.0),
    openhat= ((4.2, 6.0, 1.0),        -16.0, -18.0),
    cymbal=  ((5.0, 6.2, 1.4),        -12.0, -10.0),
    keys=    ((3.9, 4.4, 0.9),        -17.0, -14.0),      # the Rhodes: close, just left of the middle
    stabsL=  ((2.2, 8.5, 1.8),        -11.0, -10.0),      # the stabs: wide, behind the kit
    stabsR=  ((6.8, 8.5, 1.8),        -11.0, -10.0),
    violin1= ((3.6, 5.0, 1.4),        -13.0,  -9.0),      # the strings in a half circle: the two soloists in front, the others beside and behind them, the organ at the back
    violin2= ((5.4, 5.0, 1.4),        -13.0,  -9.0),
    violin3= ((1.9, 6.2, 1.2),        -12.0,  -8.0),
    violin4= ((7.1, 6.2, 1.2),        -12.0,  -8.0),
    viola=   ((6.2, 7.0, 1.2),        -12.0,  -8.0),
    cello=   ((4.1, 6.4, 0.7),        -14.0, -11.0),
    continuo=((4.5, 9.0, 1.8),        -11.0,  -9.0),
    voice=   ((4.5, 4.4, 1.6),        -15.0, -11.0),
    hidden=  ((4.5, 6.5, 2.0),        -22.0, -17.0),          # its gaps have to stay empty
    choir=   ((4.5, 9.0, 1.8),        -11.0,  -8.0),
    bass=    ((4.5, 6.0, 0.6),        -30.0, -40.0)) | {'bowed-guitar': ((3.6, 6.0, 0.8), -14.0, -11.0)}      # next to nothing: low notes stay clean
def early(place, bounces=3):
    """-> stereo impulse response of the reflections only, timed from the direct sound's arrival, at unit energy"""
    n = int(0.09 * SR); by_order = np.zeros((bounces + 1, n, 2)); ears = np.array(EARS); direct = np.linalg.norm(np.array(place) - ears)
    R = range(-2, 3); taps = np.arange(-16, 17)
    for i in R:
        for j in R:
            for k in R:
                order = abs(i) + abs(j) + abs(k)
                if not 1 <= order <= bounces: continue
                img = np.array([m * L + (p if m % 2 == 0 else L - p) for m, L, p in zip((i, j, k), SIZE, place)])      # the instrument seen in the walls' mirrors
                for c, s in ((0, -1), (1, 1)):
                    v = img - ears - (0.12 * s, 0, 0); d = np.linalg.norm(v)
                    aim = np.dot(v / d, (s * 0.77, 0.64, 0)); gain = (0.6 + 0.4 * aim) * direct / d * 0.8 ** order      # each ear favours its own side
                    at = (d - direct) / 343.0 * SR + 20; a = int(at)
                    if a + 17 < n: by_order[order, a - 16:a + 17, c] += gain * np.sinc(taps - (at - a)) * np.hanning(35)[1:-1]
    ir = sum(np.stack([lp(by_order[o, :, c], 11000 / o) for c in (0, 1)], 1) for o in range(1, bounces + 1))              # wood takes some of the highs at every bounce
    return ir[20:] / np.sqrt((ir ** 2).sum(0).mean())
def tail(seed=1):
    """dense, smooth decay, different in each ear; it swells in behind the first reflections"""
    r = np.random.default_rng(seed); n = int(TAIL * 1.3 * SR); t = np.arange(n) / SR; ir = np.zeros((n, 2))
    for c in (0, 1):
        x = r.normal(0, 1, n); low = lp(x, 500); high = hp(x, 3500); mid = x - low - high
        ir[:, c] = hp((low * env(n, TAIL * 1.1) + mid * env(n, TAIL) + high * env(n, TAIL * 0.5)) * np.clip((t - 0.012) / 0.04, 0, 1) ** 2, 220)
    return ir / np.sqrt((ir ** 2).sum(0).mean())
def response(name, late, wet_db=0.0):
    place, e, l = PLACES[name]; ir = late * 10 ** ((l + wet_db) / 20); first = early(place) * 10 ** ((e + wet_db) / 20); ir[:len(first)] += first; return ir
def long_tail(seconds, seed=5):
    """a much bigger, softer space, for the parts a song sends to it: it blooms slowly, its highs die first, and its lows are kept out of the way"""
    r = np.random.default_rng(seed); n = int((seconds * 1.1 + 0.03) * SR); t = np.arange(n) / SR - 0.03; ir = np.zeros((n, 2)); decay = lambda s: 10 ** (-3 * t.clip(0) / s)
    for c in (0, 1):
        x = r.normal(0, 1, n); low = lp(x, 450); high = hp(x, 2500); mid = x - low - high
        ir[:, c] = lp(hp((low * decay(seconds * 0.8) + mid * decay(seconds) + 0.7 * high * decay(seconds * 0.4)) * np.clip(t / 0.12, 0, 1) ** 1.5, 200), 6500)
    k = int(0.3 * SR); ir[-k:] *= np.linspace(1, 0, k)[:, None]; return ir / np.sqrt((ir ** 2).sum(0).mean())
def add_room(out, x, ir, BLOCK=BLOCK):
    """adds mono x, heard through a stereo ir, to out. Done in blocks, which is fast and light on memory."""
    H = np.fft.rfft(ir, 2 * BLOCK, axis=0); assert len(ir) <= BLOCK
    if not x.any(): return
    at = range(0, len(x), BLOCK); some = 32 if BLOCK < 1 << 19 else 4          # a few blocks at a time, so that a long song doesn't fill the memory
    for i in range(0, len(at), some):
        for a, y in zip(at[i:i + some], at_once(lambda a: np.fft.irfft(np.fft.rfft(x[a:a + BLOCK], 2 * BLOCK)[:, None] * H, 2 * BLOCK, axis=0)[:len(out) - a], at[i:i + some])): out[a:a + len(y)] += y
