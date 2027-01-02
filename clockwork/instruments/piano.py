# The grand piano, worked out from its mechanism: a felt hammer meets the strings, the strings pull on each other through the bridge, and the bridge shakes a wooden board, which is all we hear.
# piano_note gives the force of one key's strings on the bridge. piano_body turns everything the bridge gets into sound, so all the notes share one board, and with the pedal down, all the strings.
import numpy as np
from ..dsp import SR, at_once, conv, crew, lp, bp, ring

# Close to the measured pianos in the literature on hammers and strings (Chaigne and Askenfelt), with guesses at the two ends. The felt was fitted to the tone of two recorded grand pianos at three strengths: softer than in the literature, but stiffening more, so a hard blow is much brighter than a soft one. Between these keys everything is interpolated on a log scale.
_KEYS = (21, 36, 60, 96, 108)
_DATA = dict(length=(1.95, 1.90, 0.62, 0.09, 0.052),          # of the string, m
             weight=(0.09, 0.0184, 0.00634, 0.00519, 0.005),          # of the string, kg/m
             hammer=(8e-3, 4.9e-3, 2.97e-3, 2.2e-3, 2.0e-3),          # its share for each string, kg
             felt=(2.2e10, 1.05e14, 1.58e11, 4.78e10, 4.78e10), curl=(2.9, 3.87, 3.12, 3.0, 3.0),          # force = felt * squeeze ** curl: the more it is squeezed, the harder it gets
             where=(0.125, 0.12, 0.12, 0.07, 0.06))          # where along the string it strikes
def _of(what, p): return float(np.exp(np.interp(p, _KEYS, np.log(_DATA[what]))))
def pitch(p): return 440.0 * 2 ** ((p - 69) / 12 + 0.3 * ((p - 69) / 12) ** 3 / 1200)          # stretched a little towards both ends, as tuners do
def stiffness(p): return 8e-5 + 3e-4 * 2 ** ((p - 60) / 8.5) + 1.2e-4 * 2 ** ((30 - p) / 6)

UP = 8          # the blow is worked out at this many times the sample rate
_BLOW = {}
def blow(p, vel):
    """the force between hammer and string, step by step, until they part. While they touch, waves come back from the near end of the string and push the hammer: that gives each key and each strength
    its own tone. -> force"""
    key = (p, round(vel, 2))
    if key not in _BLOW:
        f0, B, L, mu, m, K, q, x0 = pitch(p), stiffness(p), *(_of(k, p) for k in ('length', 'weight', 'hammer', 'felt', 'curl', 'where')); dt = 1 / (UP * SR)
        k = np.arange(1, 161); f = k * f0 * np.sqrt(1 + B * k * k); k, w = k[f < 40000], 2 * np.pi * f[f < 40000]; shape = np.sin(np.pi * k * x0) * np.sinc(k * 0.009 / L)
        turn = np.exp((1j * w - 3 - 2e-9 * w * w) * dt); give = 2 * shape / (mu * L * w) * dt; a = np.zeros(len(k), complex); y = 0.0; v = 0.2 * 25 ** key[1]; F = []; before = 0.0
        for i in range(int(0.014 / dt)):
            squeeze = y - (shape @ a.imag); force = K * squeeze ** q * max(0.0, 1 + 0.12 * (squeeze - before) / dt / 1.0) if squeeze > 0 else 0.0; before = squeeze          # felt gives less back than it takes
            v -= force / m * dt; y += v * dt; a = a * turn + give * force; F.append(force)
            if v < 0 and squeeze < -2e-5: break
        _BLOW[key] = np.array(F)
    return _BLOW[key]

def _uneven():
    """how readily the bridge moves at each frequency, around 1: a board has resonances, so some overtones of a note drain away sooner than their neighbours"""
    r = np.random.default_rng(151); return np.exp(0.5 * r.normal(0, 1, 400)), np.exp(0.5 * r.normal(0, 1, 400)) - 1.0
_GIVES, _LEANS = _uneven()
# How fast an overtone fades, in nepers a second (1 is 8.7 dB), measured on two grand pianos. drain: into the bridge, while the strings push together; rest: what is left once they no longer do.
# It depends on the key and hardly on the overtone. An earlier version let high overtones fade with the square of their frequency, up to ten times too fast
_FADES = dict(key=(24, 36, 45, 54, 63, 72, 81, 96, 108), drain=(0.35, 0.8, 0.85, 0.85, 1.05, 1.5, 2.3, 3.0, 3.5), rest=(0.18, 0.12, 0.14, 0.22, 0.24, 0.30, 0.36, 0.60, 1.0))
def _fades(what, p): return float(np.interp(p, _FADES['key'], _FADES[what]))
def strings(p, vel):
    """the tones of one key: (how much, how they turn and fade) for every overtone. Its two or three strings start together and push the bridge as one, which is loud and dies quickly;
    as they drift apart the pushes cancel, and a quieter, longer tone is left. Nothing sets those two stages by hand"""
    f0, B, L, mu, x0 = pitch(p), stiffness(p), _of('length', p), _of('weight', p), _of('where', p); own = np.random.default_rng([137, p]); N = 1 if p < 30 else 2 if p < 43 else 3
    k = np.arange(1, 200); f = k * f0 * np.sqrt(1 + B * k * k); k, f = k[f < 13500], f[f < 13500]
    off = np.linspace(-1, 1, N) * own.uniform(0.35, 0.75) + own.normal(0, 0.12, N) if N > 1 else np.zeros(1); hit = 1 + own.normal(0, 0.10, N)          # cents apart; and the felt is never quite level
    at = np.log2(f / 30) * 40; idx = np.arange(400); slow = _fades('rest', p) + 0.22 * (f / 2000) ** 1.3; drain = _fades('drain', p) * (1 + (f / 6500) ** 2) * np.interp(at, idx, _GIVES)
    M = np.zeros((len(k), N, N), complex); M -= ((drain + 0.5j * drain * np.interp(at, idx, _LEANS)) / N)[:, None, None]
    M[:, range(N), range(N)] += 2j * np.pi * f[:, None] * 2 ** (off / 1200) - slow[:, None]; lam, V = np.linalg.eig(M); part = V.sum(1) * np.linalg.solve(V, np.broadcast_to(hit[:, None] / N, (len(k), N, 1)))[:, :, 0]
    push = np.sin(np.pi * k * x0) * np.sinc(k * 0.009 / L) * (-1.0) ** k * f0 / f * k          # the force of an overtone on the bridge, for the same blow
    return (part * push[:, None]).ravel(), lam.ravel(), np.repeat(k, N)
_TONES = {}
def lasts(p, dur, vel=0.6):
    """how many samples a note takes, damper and all"""
    if p not in _TONES: _TONES[p] = strings(p, vel)
    life = min(14.0, 7.5 / -_TONES[p][1].real.max()); return int(min(life, life if p >= 90 else dur + 1.2) * SR)
def thud(p, dur, r): return r.normal(0, 1, min(lasts(p, dur), int(0.09 * SR)))          # the noise in the first moment of a note
def piano_note(p, dur, vel, noise):
    """one key. noise: from thud(), drawn beforehand so that the keys can be played side by side. dur: when the damper comes down, in seconds. -> what its strings do to the bridge; piano_body makes that audible"""
    n = lasts(p, dur, vel); c, lam, k = _TONES[p]; F = blow(p, vel); dt = 1 / (UP * SR); t = np.arange(len(F)) * dt; free = p >= 90          # the top strings have no dampers
    held = n if free else min(n, max(1, int(dur * SR)))
    taken = np.exp(-lam[:, None] * t) * F * dt; first = -(-len(F) // UP); so_far = np.add.accumulate(taken, 1)[:, ::UP]; u = np.arange(so_far.shape[1]) / SR          # every tone is driven by the blow itself, from its first instant
    full = c * taken.sum(1); out = ring(full * -1j, lam, held); j = min(first, held); out[:j] = (-1j * c[:, None] * so_far * np.exp(np.outer(lam, u))).sum(0).real[:j]
    if held < n:          # the damper: felt on the string, which hardly touches an overtone that is still at that spot
        grip = 6.9 / (0.16 * 2 ** ((60 - p) / 20)) * (0.3 + 1.4 * np.sin(np.pi * k * 0.12) ** 2) + 3; out = np.r_[out, ring(-1j * full * np.exp(lam * held / SR), lam - grip, n - held)]
    size = np.abs(out[:int(0.03 * SR)]).max(); m = min(n, int(0.09 * SR)); u = np.arange(m) / SR; nz = noise; knock = lp(nz, 700 + 1500 * vel) * np.exp(-u / 0.004); bed = bp(nz, 130, 1.0) * np.exp(-u / 0.022)          # the hammer's wood, and the key reaching its bed
    out[:m] += size * (0.05 + 0.09 * vel) * (knock / np.abs(knock).max() + np.interp(p, (72, 96), (0.8, 2.4)) * bed / np.abs(bed).max()) * np.minimum(1, u / 0.0008)
    j = min(n, int(0.02 * SR)); out[-j:] *= np.linspace(1, 0, j); return out

ZONES = (28, 48, 66, 88)          # the keys whose part of the bridge each piece of the board belongs to; a key between two of them shares
def zone(p): return np.array([np.interp(p, ZONES, np.eye(len(ZONES))[i]) for i in range(len(ZONES))]) ** 0.5
_BOARD = []
def board():
    """the soundboard, tapped at each zone and heard on two sides: about nine hundred resonances of wood, the low ones ringing longest. -> (zone, side, samples)"""
    if not _BOARD:
        r = np.random.default_rng(139); n = int(0.9 * SR); f = np.sort(np.concatenate([np.array([52, 71, 93, 112, 134]) * 1.0, r.uniform(150, 12500, 880)])); fade = 6.9 / np.minimum(0.55, 2.2 / (0.022 * f)); lam = 2j * np.pi * f - fade
        loud = np.sqrt(fade) / np.sqrt(1 + (75 / f) ** 6) / np.sqrt(1 + (f / 2200) ** 2) ** 0.9; out = np.zeros((len(ZONES), 2, n))
        for z in range(len(ZONES)):
            both = r.normal(0, 1, len(f)); lean = np.interp(z, (0, len(ZONES) - 1), (-0.22, 0.22))
            for c in (0, 1): out[z, c] = ring(-1j * loud * (0.8 * both + 0.6 * r.normal(0, 1, len(f))) * (1 + lean * (2 * c - 1)), lam, n)
            out[z] /= np.sqrt((out[z] ** 2).sum(1).mean())
        _BOARD.append(out)
    return _BOARD[0]
def open_strings():
    """every string with a damper, tapped at once at the bridge: what answers when the pedal is down"""
    r = np.random.default_rng(157); c, lam = [], []
    for p in range(21, 90):
        k = np.arange(1, 25); f = k * pitch(p) * np.sqrt(1 + stiffness(p) * k * k); f = f[f < 5000]; fade = 0.9 + 0.5 * pitch(p) / 262 + 6e-7 * f * f
        lam.append(2j * np.pi * f * 2 ** (r.normal(0, 1.5, len(f)) / 1200) - fade); c.append(np.exp(6.28j * r.random(len(f))) * np.sqrt(fade))
    y = ring(np.concatenate(c), np.concatenate(lam), int(3.5 * SR)); return y / np.sqrt((y ** 2).sum())
ANSWER = 0.05          # how much of it there is, against the notes themselves
def piano_body(dry, pedal):
    """dry: (samples, zones), the force on each part of the bridge, to which this adds the other strings. pedal: [(down, up)] in samples. -> stereo"""
    n = len(dry); out = np.zeros((n, 2)); answer = open_strings() if pedal else None; both = dry.sum(1)
    def ringing(span):
        a, z = span; z = min(z, n); e = min(n, z + int(0.5 * SR))
        if a < z and both[a:z].any(): x = np.zeros(e - a); x[:z - a] = both[a:z]; y = ANSWER * conv(x, answer); y[z - a:] *= np.exp(-np.arange(e - z) / SR / 0.09); return a, e, y
    for a, e, y in filter(None, at_once(ringing, pedal)): dry[a:e] += y[:, None] / len(ZONES) ** 0.5
    each = [(z, c) for z in range(len(ZONES)) for c in (0, 1)]; wood = board()
    some = min(4, crew(n, 6))
    for i in range(0, len(each), some):
        for (z, c), y in zip(each[i:i + some], at_once(lambda zc: conv(dry[:, zc[0]], wood[zc[0]][zc[1]]), each[i:i + some])): out[:, c] += y
    return out
