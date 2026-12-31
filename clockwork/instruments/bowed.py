# The violin, the viola and the cello, worked out from its mechanism: rosin makes the bow grip the string and drag it aside until it slips back, once in every cycle. The bite, the scratch and the swell of a note
# all come from how the bow moves, never from a volume curve. bow() gives what the string does to the bridge; body() turns that into sound.
import numpy as np
from ..dsp import SR, a_weight, conv, ring, wander

GRAIN = 400.0; ROSIN = 0.075          # how unevenly the bow grips from one moment to the next: the noise between the overtones
UP = 2; FS = UP * SR          # the string is worked out at twice the sample rate
GRIP, GLIDE, SOON = 0.8, 0.3, 0.12          # rosin: its friction when it holds, when it slides fast, and the sliding speed (m/s) at which it has lost half the difference
TWIST = 0.35          # the bow also rolls the string around its own axis, as far as its ends let it, and that motion dies at once. It soaks up stray waves, so a note settles
OPEN = (55, 62, 69, 76)          # g3 d4 a4 e5
RINGS = {'violin': 1.0, 'viola': 1.2, 'cello': 1.8, 'solo-cello': 1.8}          # how much longer a string goes on when the bow has left it
GRAINY = {'violin': 1.0, 'viola': 1.2, 'cello': 1.5, 'solo-cello': 1.5}          # a thicker string and a wider bow: more of the noise
SLOW = {'violin': 1.0, 'viola': 1.4, 'cello': 2.6, 'solo-cello': 2.6}          # how much longer a stroke takes to get going: a thick string needs more time
OWN = dict(violin={}, viola={}, cello=dict(bite=dict(first=0.9, then=0.27, slows=0.3))) ; OWN['solo-cello'] = OWN['cello']          # where a player of this instrument does it differently: a hard pull on a thick string is slower and presses less, or it only scrapes
LOWER = {'violin': 0, 'viola': 7, 'cello': 19, 'solo-cello': 19}          # a viola has the same strings a fifth lower, a cello a twelfth. Everything about strings and hands below counts from the violin's; only the bodies are separate
def crumbs(r, n):
    """noise that is weaker the higher it goes: slower unevenness is felt by the string as noise, quicker as hiss"""
    N = 1 << int(np.ceil(np.log2(n))); X = np.fft.rfft(r.normal(0, 1, N)) / (1 + (np.fft.rfftfreq(N, 1 / FS) / GRAIN) ** 2); y = np.fft.irfft(X, N)[:n]; return y / y.std()
def bow(hz, speed, press, where, dull, seeds, rosin):
    """many strokes at once, each on a string of its own that starts at rest. A list with one line for each, at FS; a shorter one goes on as it ended, without the bow: hz, the pitch; speed of the bow, m/s, negative for an up stroke; press, as a share of the most the string can take
    before it only creaks (0: the bow is off). where: how far from the bridge, as a share of the string; dull: how much the finger and the string itself dampen the high overtones; rosin: how uneven the grip is. -> force on the bridge, and whether the string was slipping"""
    m, n = len(hz), max(map(len, hz)); size = 4096; near = np.zeros((m, size)); far = np.zeros((m, size)); row = np.arange(m) * size; out = np.zeros((n, m), np.float32); slid = np.zeros((n, m), bool)
    a = 0.50 * np.ones(m); la = a / (1 - a); settle = 1 - 0.8 * np.exp(-np.arange(n) / FS / 0.09); rough = np.stack([(1 + much * settle * crumbs(np.random.default_rng(s), n)).clip(0.2) for s, much in zip(seeds, rosin)])
    x1, x2 = np.zeros(m), np.zeros(m); slipping = np.zeros(m, bool); nf, ff = near.ravel(), far.ravel(); rolled = np.zeros(m); ease = 1 - np.exp(-1 / (0.1 * np.array([(FS / np.pad(x, (0, n - len(x)), mode='edge')).mean() for x in hz])))
    def steps(lines, a, z, holds):
        """steps a to z of these lines -> (steps, strokes). Only a short stretch is laid out at a time: whole, a batch of long strokes took over 6 GB"""
        y = np.zeros((z - a, m))
        for k, x in enumerate(lines): own = x[a:z]; y[:len(own), k] = own; y[len(own):, k] = x[-1] if holds else 0.0
        return y
    def read(line, i, late):
        k = late.astype(np.int64); u = late - k; at = i - k; p, q, r, s = (line.take(row + ((at + j) & 4095)) for j in (1, 0, -1, -2))          # four points around the moment, on a curve
        return q + 0.5 * u * (r - p + u * (2 * p - 5 * q + 4 * r - s + u * (3 * (q - r) + s - p)))
    for i in range(n):
        o = i & 4095
        if not o: z = min(n, i + 4096); fast, b, period = steps(speed, i, z, False), steps(dull, i, z, True), FS / steps(hz, i, z, True); there = period * where - la; back = period * (1 - where) - b / (1 - b); load = steps(press, i, z, False) * np.abs(fast).clip(0.02) / (where * (GRIP - GLIDE)) * rough[:, i:z].T
        h, g = read(nf, i, there[o]), read(ff, i, back[o]); w = load[o] * (1 + TWIST); gap = fast[o] - h - g + TWIST * rolled; size_ = np.abs(gap)          # gap: how far the string's own motion is from the bow's
        B = SOON - size_ + w * GLIDE; disc = B * B - 4 * SOON * (w * GRIP - size_); root = 0.5 * (np.sqrt(np.maximum(disc, 0)) - B); slipping = (size_ > w * GRIP) | (slipping & (disc > 0) & (root > 0))
        f = np.where(slipping, np.sign(gap) * (size_ - root), gap) / (1 + TWIST); rolled += ease * (f - rolled)          # holding, the string moves with the bow; slipping, it only feels the rub
        x1 = (1 - a) * (g + f) + a * x1; x2 = (1 - b[o]) * (h + f) + b[o] * x2; nf[row + o] = -0.995 * x1; ff[row + o] = -0.992 * x2; out[i] = g + f; slid[i] = slipping
    return out.T, slid.T

# ---------- the player ----------
SHAPE = dict(sing=dict(rise=0.045, first=0.8, then=0.38, off=0.05, stop=1.0),          # how a stroke begins and ends. rise: seconds until the bow is at full speed; first: how firmly it takes hold of the string,
             short=dict(rise=0.012, first=0.75, then=0.45, off=0.035, stop=0.8),        # then: how firmly it goes on; off: seconds for it to leave; stop: how much of the written length it plays;
             # slows: a hard pull spends itself, and the bow loses most of its speed in about this many seconds. lifts: its weight stays on until this share of `off` is left,
             # because a bow that is too light for its speed makes the string slip twice in a cycle, which buzzes
             bite=dict(rise=0.02, first=1.4, then=0.42, off=0.09, stop=0.85, slows=0.15, lifts=0.25))
WOUND = 0.2          # the two low strings are wrapped in metal, which wears out their high overtones; without it they buzz
FADES = 0.2          # a bow that is slowing down lets the corner of the wave go round, so the sound darkens as it dies
ROLL = dict(rise=0.035, off=0.02)          # rolling over from one string to another in mid stroke
SHAKY = 0.12          # how much the bow arm trembles
def on_string(pitches):
    """the string a hand near the nut would use: the highest one that has all the notes"""
    return max([s for s in OPEN if s <= min(pitches)] or [OPEN[0]])
def grows(way, u, vel): return np.clip(vel * np.interp(u, np.linspace(0, 1, len(way)), way), 0.05, 0.95) - vel
def stroke(notes, vel, up, style, r, vibrato=1.0, who='violin', fingered=False, before=0.0, after=0.0, way=None):
    """one movement of the bow. notes: [(pitch, seconds)], more than one if they are slurred; vel: 0 to 1; up: the bow goes the other way. way: for a stroke that grows or fades, its strength from start to end against the average. fingered: no open strings, except the lowest: the hand takes the note on the string below. before, after: seconds that the same stroke has already spent, or will go on to spend, on another string. -> what bow() needs, and how the string dies away"""
    down = LOWER[who]; notes = [(p + down, d) for p, d in notes]; S = SHAPE[style] | OWN[who].get(style, {}); D = sum(d for _, d in notes); play = D * S['stop'] if len(notes) == 1 else D; ring_ = 0.5 * RINGS[who]; n = int((play + ring_) * FS); t = np.arange(n) / FS; open_ = len(notes) == 1 and notes[0][0] in OPEN and notes[0][0] < 76 and not (fingered and notes[0][0] > OPEN[0])
    drift = lambda rate: wander(r, n // UP + 1, rate).repeat(UP)[:n]; some = lambda x: x * r.uniform(0.85, 1.18)          # no two strokes alike, and no hand quite steady
    rise, off = min(some(S['rise']) * SLOW[who], play * 0.35), min(some(S['off']), play * 0.3)
    if before: rise = min(rise, ROLL['rise'] * SLOW[who])          # rolling over to the next string, the bow is already moving
    if after: off = min(off, ROLL['off'])
    go = np.clip(t / rise, 0.04, 1) * np.clip((play - t) / off, 0, 1) ** 0.6; whole = before + play + after; top = 0.10 * 6 ** vel; still = go          # m/s
    first = max(some(S['first']), 1.1) if min(p for p, _ in notes) < OPEN[1] else some(S['first'])          # the thick string needs a firmer start, or it takes too long to catch
    if 'slows' in S: still = go = go * (0.3 + 0.7 * np.exp(-(t - rise).clip(0) / some(S['slows'])))
    swell = 1 + (0.16 * np.sin(np.pi * np.clip((t + before) / whole, 0, 1)) - 0.08 if whole > 0.4 else 0.0) + 0.10 * drift(3.0) + SHAKY * drift(12.0)
    if style != 'bite':          # the bow is never still: a long note swells and dies back, a short one leans on its beginning, and each is played at its own place on the string
        u = np.clip((t + before) / whole, 0, 1); lean = 0.62 + 0.62 * np.sin(np.pi * np.clip(u * 1.02 + 0.02, 0, 1) ** 0.8) if whole > 0.4 else 1.12 - 0.5 * u * r.uniform(0.6, 1.4); go = go * lean; weight = 1 - 0.28 * (lean - 1) + 0.10 * np.interp(t, np.linspace(0, play, 6), r.normal(0, 1, 6))
    else: weight = 1.0
    if way is not None and style != 'bite': more = grows(way, u, vel); go = go / lean * 6 ** more; weight = weight + 0.28 * (lean - 1) + 0.35 * more          # faster and heavier: brighter as well as louder
    where = usual = 0.125 - 0.035 * vel; where = float(np.clip(where * np.exp(r.normal(0, 0.22)), 0.065, 0.17)) if style != 'bite' else where          # nearer the bridge the same bow is louder, and a player holds back: see fade
    then = S['then'] + (0.12 * np.interp(min(p for p, _ in notes), (62, 69), (1, 0)) if 'slows' in S else 0)          # the low strings need more weight to keep going as the bow slows
    press = (then + 0.12 * (vel - 0.5) + (first - then) * np.exp(-t / 0.03 / SLOW[who])) * np.clip((play - t) / (off * S.get('lifts', 1)), 0, 1) * (1 + 0.06 * drift(4.0) + SHAKY * drift(14.0)) * weight
    st = np.zeros(n); at = 0.0; since = np.zeros(n)          # semitones; seconds since the finger came down
    for i, (p, d) in enumerate(notes):
        k = int(at * FS); st[k:] = p + (0 if open_ else r.normal(0, 0.03)); since[k:] = t[k:] - at; at += d          # never exactly in tune
        if i: swell *= 1 - 0.22 * np.exp(-((t - t[k]) / 0.014) ** 2)          # a finger landing disturbs the string for a moment
    if len(notes) > 1: k = int(0.018 * FS); st = np.convolve(np.r_[np.full(k, st[0]), st], np.ones(k) / k, 'full')[k:k + n]          # and takes a moment to come down
    rate = 5.6 + 0.5 * drift(1.5); deep = 0 if open_ else vibrato * 14 * (1 + 0.35 * drift(1.2)) * np.clip((since - 0.16) / 0.35, 0, 1) * (0.8 + 0.4 * vel); shake = deep * (np.sin(2 * np.pi * np.cumsum(rate) / FS + r.uniform(0, 6.28)) - 0.35)
    return dict(hz=440 * 2 ** ((st - down - 69) / 12 + (shake + 2 * drift(2.0) + 1.5 * drift(10.0)) / 1200), speed=(-1 if up else 1) * top * go * swell, press=press, where=where, dull=np.clip((0.40 if open_ else 0.52) + WOUND * np.interp(st, (55, 62, 69), (1, 0.75, 0)) + FADES * (1 - still.clip(0, 1)) * (t > rise), 0, 0.86), seed=int(r.integers(1 << 30)), rosin=ROSIN * GRAINY[who], who=who, play=play, begins=0.03 * SLOW[who],
                open=open_, fade=(where / usual) ** 0.9 * np.interp(st, range(55, 101), [even(q, who) for q in range(55, 101)]) * np.exp(-(t - play).clip(0) / ((0.3 if open_ else 0.10) * RINGS[who])) * np.clip((n - np.arange(n)) / (0.03 * FS), 0, 1))
TURN = 0.022          # seconds: half of the time in which the bow turns round
def line(bows, r, who, vibrato=1.0, hoarse=0.0):
    """a whole phrase as one movement, for a player who carries the sound from note to note: the string is never let go, it only feels the bow turn round. bows: [([(pitch, seconds)], way, vel)], with way as in stroke(), each played in the other direction from the one before, with no rest between them. hoarse: 0 is a clean player, 1 has much more rosin on the bow, a harder finger and a lighter arm, and the string often slips off its beat. -> like stroke()"""
    down = LOWER[who]; notes = [(p + down, d, v, j) for j, (some, _, v) in enumerate(bows) for p, d in some]; play = sum(d for _, d, *_ in notes); n = int((play + 0.5 * RINGS[who]) * FS); t = np.arange(n) / FS; drift = lambda rate: wander(r, n // UP + 1, rate).repeat(UP)[:n]
    begins = np.r_[0, np.cumsum([d for _, d, *_ in notes])]; st = np.zeros(n); since = np.zeros(n); arm = np.zeros(n); turn = np.ones(n); touch = np.ones(n)
    for i, (p, d, v, j) in enumerate(notes):
        k = int(begins[i] * FS); st[k:] = p + r.normal(0, 0.03); since[k:] = t[k:] - begins[i] + (0.22 if i else 0.0); u = np.clip((t[k:] - begins[i]) / d, 0, 1)          # the hand is already rocking when it comes to the next note
        arm[k:] = v + SWELL * (np.interp(u, (0, r.uniform(0.35, 0.6), 1), (0.45 if i else 0.2, 1, 0.65 if i < len(notes) - 1 else 0.05)) - 0.6) * np.interp(d, (0.5, 1.6), (0.15, 1))          # a long note opens, and closes only at the end of the phrase
        if bows[j][1] is not None: a = begins[min(q for q, x in enumerate(notes) if x[3] == j)]; whole = sum(x for _, x in bows[j][0]); arm[k:] = v + 1.6 * grows(bows[j][1], np.clip((t[k:] - a) / whole, 0, 1), v)
        if i and j != notes[i - 1][3]: gone = t - begins[i]; turn = turn * np.tanh(gone / TURN) * -1; touch *= 1 - 0.25 * np.exp(-(gone / 0.03) ** 2)
        elif i: touch *= 1 - 0.12 * np.exp(-((t - begins[i]) / 0.014) ** 2)
    if turn[0] < 0: turn = -turn
    def smooth(y, sec):
        k = int(sec * FS) | 1; h = np.hanning(k); N = 1 << int(np.ceil(np.log2(n + 2 * k))); return np.fft.irfft(np.fft.rfft(np.pad(y, k // 2, 'edge'), N) * np.fft.rfft(h / h.sum(), N), N)[k - 1:k - 1 + n]
    st = smooth(st, 0.05); arm = smooth(arm, 0.30) + 0.05 * drift(1.2)
    rise, off = 0.09, min(0.22, 0.3 * notes[-1][1]); go = np.clip(t / rise, 0.04, 1) * np.clip((play - t) / off, 0, 1) ** 0.6
    usual = 0.125 - 0.035 * float(np.mean(arm)); where = float(np.clip(usual * np.exp(r.normal(0, 0.1)), 0.08, 0.15)); first = 0.8
    press = (0.38 + 0.12 * (arm - 0.5) + (first - 0.38) * np.exp(-t / 0.08) + sum(0.12 * np.exp(-(t - b).clip(0) / 0.05) * (t > b) for b, a, c in zip(begins[1:-1], notes, notes[1:]) if a[3] != c[3])) * np.clip((play - t) / off, 0, 1) * (1 + 0.06 * drift(4.0) + 0.05 * drift(14.0)) * touch
    rate = 5.3 + 0.35 * drift(1.5); deep = vibrato * 13 * (1 + 0.35 * drift(1.2)) * np.clip((since - 0.16) / 0.35, 0, 1) * (0.7 + 0.6 * arm.clip(0, 1)); shake = deep * (np.sin(2 * np.pi * np.cumsum(rate) / FS + r.uniform(0, 6.28)) - 0.35)
    clean = max(0.0, 1 - hoarse)
    return dict(hz=440 * 2 ** ((st - down - 69) / 12 + (shake + 2 * drift(2.0) + 1.5 * drift(10.0)) / 1200), speed=0.10 * 6 ** arm * go * turn * (1 + 0.05 * drift(3.0) + 0.05 * drift(12.0)), press=(1 + 0.15 * clean) * press, where=where, dull=np.clip(0.52 + 0.12 * clean + WOUND * np.interp(st, (55, 62, 69), (1, 0.75, 0)) + FADES * (1 - go.clip(0, 1)) * (t > rise), 0, 0.86), seed=int(r.integers(1 << 30)), rosin=(0.3 + 0.7 * hoarse) * ROSIN * GRAINY[who], who=who, play=play, begins=0.03 * SLOW[who], turns=[x for x, y, z in zip(begins[1:-1], notes, notes[1:]) if y[3] != z[3]],
                open=False, slips=60 * play, fade=(where / usual) ** 0.9 * np.interp(st, range(55, 101), [even(q, who) for q in range(55, 101)]) * np.exp(-(t - play).clip(0) / (0.10 * RINGS[who])) * np.clip((n - np.arange(n)) / (0.03 * FS), 0, 1))
SWELL = 0.7          # how much, as a share of the strength
def cut(s, longest=2.0, lead=0.2):
    """a phrase from line() in pieces that can be played side by side, which is much quicker. They meet where the bow turns, and each starts `lead` seconds early, so that its string is moving by then -> [(seconds from the start, stroke)]"""
    n = len(s['press']); at = [0.0]; turns = [*s['turns'], s['play'] + 9]
    for here, then in zip(turns, turns[1:]):
        if then - at[-1] > longest and s['play'] - here > 0.5: at.append(here)
    out = []
    for i, b in enumerate(at):
        a = int(max(0, b - lead) * FS) if i else 0; z = min(n, int((at[i + 1] + 0.03) * FS)) if i < len(at) - 1 else n; t = np.arange(a, z) / FS; one = {k: s[k][a:z].copy() for k in ('hz', 'speed', 'press', 'dull', 'fade')}
        if i: one['press'] *= 1 + np.exp(-(t - t[0]) / 0.03); one['speed'] *= np.clip((t - t[0]) / 0.05, 0.04, 1); one['fade'] *= np.sin(np.pi / 2 * np.clip((t - b) / 0.024 + 0.5, 0, 1))
        if i < len(at) - 1: one['fade'] *= np.cos(np.pi / 2 * np.clip((t - at[i + 1]) / 0.024 + 0.5, 0, 1))
        out.append((a / FS, s | one | dict(seed=s['seed'] + 31 * i, play=min(s['play'], z / FS) - a / FS, slips=200, **(dict(patience=1000 * lead + 80) if i else {}))))
    return out
def hush(done, when):
    """when: seconds after the start of a finished stroke() at which the next note begins on the same string, which ends this one. Without it, low notes a step apart ring into each other and partly cancel"""
    late = np.arange(len(done['fade'])) / FS - when; done['fade'] = done['fade'] * np.exp(-late.clip(0) / 0.02)
def hush_all(strokes_):
    """[(start in seconds, pitches, stroke)] of one player, in order: every note is ended by the next one on its string"""
    where = [on_string([p + LOWER[s['who']] for p in ps]) for _, ps, s in strokes_]
    for i, (at, _, s) in enumerate(strokes_):
        for j in range(i + 1, len(strokes_)):
            if strokes_[j][0] - at > len(s['fade']) / FS: break
            if where[j] == where[i]: hush(s, strokes_[j][0] - at); break
def _near(y, k):
    """the sum of the k samples around each one, as np.convolve(y, np.ones(k), 'same') gives it, but quick for long notes"""
    if len(y) < k: return np.convolve(y, np.ones(k), 'same')
    c = np.r_[0.0, np.cumsum(y)]; last = np.arange(len(y)) + (k - 1) // 2 + 1; return c[np.minimum(last, len(y))] - c[np.maximum(last - k, 0)]
def catches(x, s):
    """how long the string takes to catch, in ms: until every cycle is much like the one before, as far as the first note of the stroke goes"""
    n = min(len(x), int(min(0.8 * s['play'], 0.6) * SR)); P = SR / s['hz'][:n * UP:UP]; at = np.arange(n) - P; back = np.interp(at, np.arange(n), x[:n]); k = max(3, int(3 * P[0])); near = lambda y: _near(y, k)
    alike = near(x[:n] * back) / np.sqrt(near(x[:n] ** 2) * near(back * back) + 1e-12); bad = np.where(alike[:max(1, n - k)] < 0.93)[0]; return 1000 * (bad[-1] if len(bad) else 0) / SR
def whistles(x, s):
    """how long, in ms, the string sounds an octave or a twelfth too high, which happens now and then when the bow is quick for its weight: its cycle then repeats within itself"""
    n = min(len(x), int(s['play'] * SR)); P = SR / s['hz'][:n * UP:UP]; k = max(3, int(3 * P[0])); near = lambda y: _near(y, k); long = 0.0
    for part in (2, 3): back = np.interp(np.arange(n) - P / part, np.arange(n), x[:n]); long = max(long, 1000 / SR * (near(x[:n] * back) / np.sqrt(near(x[:n] ** 2) * near(back * back) + 1e-12) > 0.9)[k:max(k, n - k)].sum())
    return long
TAKES = ((1.25, 1), (0.8, 2), (1.0, 3), (1.5, 4), (0.65, 5), (1.15, 6), (0.9, 7), (1.35, 8), (0.75, 9))          # how firmly to start instead, and which other grains of rosin
def strokes(todo, some=32, tries=9):
    """plays many strokes from stroke(). One that is slow to catch is scratchy, one can slip into the octave, and in a solo one can get stuck off its beat (`astray`), so it is played again with a slightly different start, as a player would when practising, and the best is kept. -> what each does to the bridge, at SR"""
    wait = lambda x, s: catches(x, s) + (1000 if whistles(x, s) > s.get('slips', min(90, 600 * s['play'])) else 0) + (3000 * s['stray'] if 'turns' in s and s['stray'] > 0.12 else 0); out = play(todo, some); late = [wait(x, s) for x, s in zip(out, todo)]; fair = [s.get('patience', 30 + 3000 / s['hz'][0]) for s in todo]          # ms: low strings may take longer
    for firm, other in TAKES[:tries]:
        ids = [i for i in range(len(todo)) if late[i] > fair[i]]
        if not ids: break
        again = []
        for i in ids: s = todo[i]; n = len(s['press']); again.append(s | dict(seed=s['seed'] + other, press=s['press'] * (1 + (firm - 1) * np.exp(-np.arange(n) / FS / (2 * s['begins'])))))
        for i, s, x in zip(ids, again, play(again, some)):
            ms = wait(x, s)
            if ms < late[i]: out[i], late[i] = x, ms
    return out
def astray(on, s):
    """the share of the slips in the held part of a stroke that come off the beat: a string can get stuck slipping twice in every cycle"""
    a, m = int(0.3 * FS), int((s['play'] - 0.25) * FS); st = np.where(on[1:m] & ~on[:max(m - 1, 0)])[0]; st = st[st > a]
    return float((np.abs(np.diff(st) / FS * s['hz'][st[:-1]] - 1) > 0.12).mean()) if len(st) > 20 else 0.0
def above(x, hz, deep=24.0):
    """takes away the rumble under the note: a string cannot shake much slower than its own pitch. Low notes hide it, but from f4 up a listener heard it as toy wheels on a table. Follows the pitch, between filters a semitone apart; deep: dB"""
    st = 12 * np.log2(hz[:len(x)] / 440); N = 1 << int(np.ceil(np.log2(len(x) + 8192))); X = np.fft.rfft(x, N); f = np.maximum(np.fft.rfftfreq(N, 1 / SR), 1); out = np.zeros(len(x))
    for k in range(int(np.floor(st.min())), int(np.ceil(st.max())) + 1):
        near = np.clip(1 - np.abs(st - k), 0, 1)
        if near.any(): u = np.clip(np.log2(f / (440 * 2 ** (k / 12))) / 0.45 + 1.2, 0, 1); out += near * np.fft.irfft(X * 10 ** (-deep / 20 * (1 - u * u * (3 - 2 * u))), N)[:len(x)]
    return out
def play(todo, some):
    out = [None] * len(todo); order = sorted(range(len(todo)), key=lambda i: len(todo[i]['hz']))
    for a in range(0, len(order), some):
        ids = order[a:a + some]; every = lambda k: [todo[i][k] for i in ids]
        y, sl = bow(every('hz'), every('speed'), every('press'), np.array(every('where')), every('dull'), every('seed'), every('rosin'))
        for i, on in zip(ids, sl):
            if 'turns' in todo[i]: todo[i]['stray'] = astray(on, todo[i])
        for i, x in zip(ids, y): x = x[:len(todo[i]['hz'])] * todo[i]['fade']; N = 1 << int(np.ceil(np.log2(len(x)))); X = np.fft.rfft(x, N); out[i] = (np.fft.irfft(X[:N // UP // 2 + 1], N // UP) / UP)[:len(x) // UP]
        for i in ids:
            if 'turns' in todo[i]: out[i] = above(out[i], todo[i]['hz'][::UP])
    return out

# ---------- the body ----------
BODY = dict(violin=dict(big=(275, 405, 465, 545, 650), rings=(14, 25, 32, 32, 18), loud=(1.5, 0.7, 1.7, 1.8, 1.3), sign=(1, -1, 1, -1, -1), small=(620, 13000), hills=((2500, 0.6, 1.2), (1000, 0.5, 0.3)), seed=195, **(FEW := dict(many=130, sharp=(28, 60), uneven=0.35, long=0.35)),
                        top=((3200, 4000, 5000, 6400, 8000, 10000), (0, 2, 9, 12, 4, 1))),
            viola=dict(big=(226, 340, 385, 450, 540), rings=(14, 25, 31, 31, 18), loud=(1.4, 0.7, 1.6, 1.7, 1.3), sign=(1, -1, 1, -1, -1), small=(515, 11500), hills=((2000, 0.6, 1.1), (830, 0.5, 0.35)), seed=195, **FEW,
                       top=((2700, 3400, 4300, 5500, 7000, 9500), (0, 2, 7, 9, 3, 0))),
            cello=dict(big=(98, 144, 176, 203, 240), rings=(14, 22, 28, 28, 18), loud=(1.0, 0.8, 1.2, 1.2, 1.2), sign=(1, -1, 1, -1, -1), small=(235, 9000), hills=((1050, 0.6, 1.1), (430, 0.45, 0.5), (2100, 0.35, 0.5)), seed=173,
                       top=((1900, 2400, 3200, 4500, 6400, 9000), (0, 3, 7, 6, 2, 0))))
BODY['solo-cello'] = BODY['cello'] | FEW | dict(holes=1.5, level=0.95, tone=((157, 198, 250, 314, 396, 500, 629, 793, 1000, 1259, 1587, 2000, 2519, 3174, 4000, 5039, 6349, 16000), (0, 2, 5, 3, 1, 3, -3, -10, -10, -7, -6, -4, -3, -6, -7, 0, 2, 3)))          # for a cello with the tune to itself. tone: dB at each of these Hz, from a recording of a cello and a piano; holes: how many dB below its surroundings the body may fall. Without it b3 had an overtone on the edge of a hole, 18 dB in a semitone, which turned every wobble of the pitch into a crackle like a needle on a record; level: how much of the difference in loudness between pitches the player evens out
# big: the air in the box and four slow movements of the wood, Hz; rings: how sharply each is tuned; small: the range of the many little ones; hills: (Hz, octaves wide, how much) where they are strongest, the first being
# the rocking of the bridge; top: dB at each of these Hz for the highest overtones. many: how many little ones (420), sharp: how sharply they are tuned,
# uneven: how much they differ in strength, long: seconds until they are cut off. Few, sharp and uneven ones make neighbouring notes differ in colour, which a listener found much less synthetic. The violin's follows measurements of two old Italian violins; the viola's and the cello's are worked out from their size, not measured
_BODY = {}
def open_strings(who):
    """the four strings, tapped at the bridge: those that are not being played ring along, most of all when the note is one of theirs or an overtone of it"""
    r = np.random.default_rng(167); c, lam = [], []
    for p in OPEN: k = np.arange(1, 30); f = k * 440 * 2 ** ((p - LOWER[who] - 69 + r.normal(0, 0.03)) / 12); fade = 5.0 + 3e-3 * f; lam.append(2j * np.pi * f - fade); c.append(np.exp(6.28j * r.random(len(f))) * np.sqrt(fade) / k ** 0.3)
    y = ring(np.concatenate(c), np.concatenate(lam), int(1.6 * SR)); return y / np.sqrt((y ** 2).sum())
ANSWER = 0.07          # how much of it there is, against the string that is played
def filled(h, deep):
    """a body without its deepest holes: nowhere between 180 and 1500 Hz is it more than `deep` dB below its surroundings"""
    N = 1 << 16; f = np.fft.rfftfreq(N, 1 / SR); H = np.abs(np.fft.rfft(h.mean(1), N)); at = np.geomspace(60, 6000, 1200); y = 20 * np.log10(np.interp(at, f, H)); x = np.log2(at)
    near = np.exp(-0.5 * ((x[:, None] - x) / 0.35) ** 2); usual = 10 * np.log10((near @ 10 ** (y / 10)) / near.sum(1)); up = np.maximum(0, usual - deep - y) * np.clip((x - np.log2(150)) / 0.25, 0, 1) * np.clip((np.log2(1800) - x) / 0.3, 0, 1)
    k = np.exp(-0.5 * ((x[:, None] - x) / 0.02) ** 2); up = k @ up / k.sum(1); L = np.interp(f, at, up) * np.log(10) / 20; c = np.fft.irfft(L, N); c[1:N // 2] *= 2; c[N // 2 + 1:] = 0          # with the least possible delay
    G = np.exp(np.fft.rfft(c)); return np.stack([np.fft.irfft(np.fft.rfft(h[:, i], N) * G, N)[:len(h)] for i in (0, 1)], 1)
def body(x, stirs=None, who='violin', edge=0.0):
    """mono bridge force -> stereo. stirs: the part of it that makes the other strings ring, if not all: a string does not answer itself, so open notes are left out. The air in the box and four slow movements of the wood carry the low notes; above them a hundred or more small resonances, strongest around 2.5 kHz, where the bridge itself rocks.
    Each overtone meets its own few resonances, so vibrato makes them shimmer against each other. edge: dB more or less where the bridge rocks"""
    key = (who, edge) if edge else who
    if key not in _BODY:
        B = BODY[who]; r = np.random.default_rng(B['seed']); n = int(B.get('long', 0.25) * SR); many = B.get('many', 420); f = np.r_[np.array(B['big'], float), np.sort(np.exp(r.uniform(np.log(B['small'][0]), np.log(B['small'][1]), many)))]; q = np.r_[B['rings'], r.uniform(*B.get('sharp', (22, 45)), many)]
        loud = 0.55 + sum(much * np.exp(-(np.log2(f / hz) / wide) ** 2) for hz, wide, much in B['hills']); loud = loud * 10 ** (np.interp(np.log2(f), np.log2(B['top'][0]), B['top'][1]) / 20) * (np.exp(r.normal(0, B['uneven'], len(f))) if 'uneven' in B else 1); loud = loud * 10 ** (edge / 20 * np.exp(-(np.log2(f / B['hills'][0][0]) / 0.8) ** 2)); loud[:5] = B['loud']; loud = loud * 10 ** (np.interp(np.log2(f), np.log2(B['tone'][0]), B['tone'][1]) / 20) if 'tone' in B else loud; lam = -np.pi * f / q
        size = loud * np.sqrt(f) * np.r_[np.ones(5), np.full(many, 0.42 * np.sqrt(420 / many))]; both = np.r_[B['sign'], r.normal(0, 1, many)]; out = []
        for c in (0, 1): own = np.r_[both[:5], 0.85 * both[5:] + 0.5 * r.normal(0, 1, many)]; out.append(ring(size * own * -1j, 2j * np.pi * f + lam, n))
        both = np.stack(out, 1); both = filled(both, B['holes']) if 'holes' in B else both; _BODY[key] = both / np.sqrt((both ** 2).sum(0).mean())
    x = x + ANSWER * conv(x if stirs is None else stirs, open_strings(who)); return np.stack([conv(x, _BODY[key][:, c]) for c in (0, 1)], 1)
def even(p, who='violin'):
    """a gain that takes out most of the difference in loudness between pitches: the body answers some much more than others, and a player makes up for it. p counts as on a violin"""
    def level(q):
        body(np.zeros(8), who=who); H = np.abs(np.fft.rfft(_BODY[who].mean(1), 1 << 16)); f = np.fft.rfftfreq(1 << 16, 1 / SR); k = np.arange(1, 25); q = q - LOWER[who]
        return np.sqrt(sum(((np.interp(440 * 2 ** ((q + c - 69) / 12) * k, f, H) / k) ** 2 * a_weight(440 * 2 ** ((q - 69) / 12) * k) ** 2).sum() for c in (-0.15, 0, 0.15)))
    if who not in _LEVEL: _LEVEL[who] = {q: level(q) for q in range(55, 101)}
    return (np.median(list(_LEVEL[who].values())) / _LEVEL[who][int(np.clip(p, 55, 100))]) ** BODY[who].get('level', 0.7)
_LEVEL = {}
