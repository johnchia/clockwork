# Reads a song file (songs/*.song): the text that is the source of a track. SONGS.md describes the format.
# Every step of the build takes the song file as its argument; the other modules use SONG, the one being built.
import os, re, sys
from itertools import accumulate, groupby
from pathlib import Path
from .notation import NAMES, Stroke, Swell, midi, name, parse_hand
from .instruments.voice import SYLLABLE
MELODIC = ('glock1', 'glock2', 'rhodes', 'kalimba', 'flute', 'guitar1', 'guitar2', 'guitar3', 'feedback', 'bass', 'pedal', 'piano', 'piano-left') + (BOWED := ('violin1', 'violin2', 'violin3', 'violin4', 'viola', 'cello')) + ('continuo',) + (BOWED_GUITAR := ('bowed-guitar', 'bowed-guitar-low')) + (SINGERS := ('voice', 'choir')) + ('hidden',)
LOWER = {'piano-left': 'piano', 'bowed-guitar-low': 'bowed-guitar'}          # parts that share a stem and a fader with another one
CHORDAL = ('organ', 'pad', 'strings', 'glock-chords'); STRUCK = ('stabs', 'rhodes-chords', 'guitar-wall'); PARTS = MELODIC + CHORDAL + STRUCK + ('air', 'crackle', 'hiss'); BEDS = ('air', 'crackle', 'hiss')
VOICES = ('kick', 'snare', 'clap', 'hat', 'open', 'crash', 'swell', 'knock', 'drum-low', 'drum-high', 'drum-slap', 'shaker', 'tom-high', 'tom-mid', 'tom-low', 'ride', 'foot', 'rim')
GUITARS = ('guitar1', 'guitar2', 'guitar3', 'guitar-wall')
LEVELS = ('glock', 'organ', 'pedal', 'bass', 'rhodes', 'stabs', 'kick', 'snare', 'clap', 'hat', 'open', 'cymbal', 'knock', 'kalimba', 'flute', 'pad', 'air', 'hands', 'shaker', 'strings', 'toms', 'ride', 'feedback', 'crackle', 'hiss', 'piano', 'foot') + GUITARS + BOWED + ('continuo', 'bowed-guitar', 'hidden') + SINGERS
SPLIT = ('glock1', 'glock2', 'glock-chords', 'rhodes-chords')      # in [levels loudness] these have a level each, instead of sharing glock and rhodes
DRUMS = ('kick', 'snare', 'clap', 'hat', 'open', 'cymbal', 'knock', 'hands', 'shaker', 'toms', 'ride', 'foot')
SOUNDS = {'kick': ('soft', 'deep', 'round', 'live', 'jazz', 'big'), 'snare': ('small', 'live', 'jazz', 'big', 'tight'), 'toms': ('rock', 'jazz', 'big'), 'ride': ('rock', 'jazz'), 'bass': ('warm', 'sine', 'picked', 'fingered'), 'crash': ('soft', 'live', 'wash', 'wash-small', 'bloom', 'bloom-thin'), 'air': ('wind', 'hum', 'waves'), 'pad': ('glow',), 'hidden': ('organ', 'voices'), 'cello': ('solo',), 'voice': ('throat', 'nose'), 'choir': ('throat', 'nose')} | {g: ('lead', 'overdrive', 'fuzz') + (('nylon', 'nylon-soft', 'steel') if g != 'guitar-wall' and g in GUITARS else ()) for g in GUITARS + ('bowed-guitar',)}
class SongError(Exception): pass
def number(s):
    try: return float(s)
    except ValueError: raise SongError('expected a number, found "%s"' % s)
def whole(s):
    if not re.fullmatch(r'\d+', s): raise SongError('expected a whole number, found "%s"' % s)
    return int(s)
def span(s):
    m = re.fullmatch(r'(\d+)(?:-(\d+))?', s)
    if not m: raise SongError('expected bars such as 25-56, found "%s"' % s)
    a, z = int(m[1]), int(m[2] or m[1])
    if z < a: raise SongError('bars %s run backwards' % s)
    return a, z
def notes(s):
    try: return [midi(t) for t in s.split()]
    except ValueError as e: raise SongError('"%s" is not a note' % e)
def points(s):
    """'57 -8, 60 -2' -> [(57.0, -8.0), (60.0, -2.0)]"""
    out = []
    for p in s.split(','):
        w = p.split()
        if len(w) != 2: raise SongError('expected "bar value" pairs with commas between them, found "%s"' % p.strip())
        out.append((number(w[0]), number(w[1])))
    if any(b[0] <= a[0] for a, b in zip(out, out[1:])): raise SongError('the bars must go upwards')
    return out
def cells(s, bar=16):
    """'0 4:.5 7! / 2' -> one list of (step, weight) for each bar of the pattern"""
    out = []
    for cell in s.split('/'):
        hits = []
        for w in cell.split():
            if w == '-': continue                                  # a bar with nothing in it
            step, _, weight = w.partition(':'); way = step[-1] if step[-1:] in tuple('erxdz') else ''; step = number(step[:-1] if way else step)          # a letter says how a snare is struck
            if not 0 <= step < bar: raise SongError('step %g is outside the bar (0 to %d)' % (step, bar - 1))
            weight = number(weight) if weight else 1.0; hits.append((int(step) if step == int(step) else step, Stroke(weight, way) if way else weight))
        out.append(hits)
    return out
class Song:
    def __init__(self, path):
        self.path = Path(path); self.slug = self.path.stem; self.beats, self.bar = 4, 16          # quarter notes and sixteenths in a bar
        self.about = []; self.artist = ''; self.title, self.tempo, self.swing, self.bars, self.lead_in, self.tail, self.slow_down = self.slug, 120.0, 0.5, None, 0.3, 6.0, None
        self.tunes, self.chords, self.progressions, self.rhythms, self.hits, self.drums = {}, {}, {}, {}, {}, {}
        self.layout, self.drum_layout, self.fills, self.once = {}, [], set(), []
        self.transpose, self.tuning, self.pan, self.sound = {}, {}, {}, {}; self.loose, self.quietest = 0.06, 0.03
        self.moves, self.filters, self.pump, self.levels, self.echo, self.ending = {}, {}, {}, {}, {}, []
        self.amp, self.tremolo, self.touch, self.drum_timing = {}, {}, {}, 0.0; self.ways = set(); self.pickup, self.bass_tone, self.bass_amp = 'precision', 10.0, 'clean'; self.drums_lean, self.drums_late = 0.0, {}; self.ring = 1.0; self.hoarse = 0.0; self.by_loudness = False; self.strong, self.more, self.bows, self.players, self.edge = {}, {}, {}, {}, {}; self.words, self.sung = {}, {}; self.slurs = {}; self.clouds = []; self.hiding = dict(gap=8, every=2, lean=0.0, bright=[(1, 0.0)], hold=[(1, 1.0)], louder=[(1, 4.0)], softer=[(1, 3.5)]); self.sustain, self.late = [], 0.0; self.rings, self.vibrato = False, {}; self.wobble = 0.0; self.quieter = 0.0; self.tempos, self.pauses, self.carried, self.open = [], [], {}, {}; self.reverb, self.reverb_seconds = {}, 5.0; self.drive, self.room, self.sections, self.fullest, self.pictures = 0.566, 0.0, [], None, []
        kind, arg, where = 'song', '', 0; later = []
        for where, raw in enumerate(self.path.read_text().splitlines(), 1):
            self.reading = where; line = re.sub(r'(^|\s)#.*', '', raw).strip()          # a comment starts with # after a space, so f#4 is safe
            if not line: continue
            try:
                m = re.fullmatch(r'\[(\S+)\s*(.*?)\]', line)
                if m:
                    self.closed(kind, arg)
                    kind, arg = m[1], m[2]; table = dict(tune=self.tunes, progression=self.progressions, rhythm=self.rhythms, drums=self.drums, words=self.words).get(kind)
                    if not hasattr(self, 'read_' + kind): raise SongError('there is no section called [%s]' % kind)
                    if table is not None:
                        if not arg: raise SongError('[%s] needs a name' % kind)
                        if arg in table: raise SongError('[%s %s] appears twice' % (kind, arg))
                        table[arg] = []
                elif kind in ('layout', 'ending'): later.append((where, kind, line))      # these refer to the rest, so they are read last
                else: getattr(self, 'read_' + kind)(line, arg)
            except SongError as e: raise SongError('%s, line %d: %s\n    %s' % (self.path, where, e, raw.strip())) from None
        try: self.closed(kind, arg)
        except SongError as e: raise SongError('%s: %s' % (self.path, e)) from None
        self.set_words()
        for where, kind, line in later:
            try: getattr(self, 'read_' + kind)(line, '')
            except SongError as e: raise SongError('%s, line %d: %s\n    %s' % (self.path, where, e, line)) from None
        self.finish()
    # ---------- one method per kind of section; each is given one line ----------
    def read_song(self, line, _):
        k, _, v = line.partition(' '); v = v.strip()
        if k == 'title': self.title = v
        elif k == 'about': self.about.append(v)
        elif k == 'artist': self.artist = v
        elif k == 'bars': self.bars = whole(v)
        elif k == 'beats':
            self.beats = whole(v); self.bar = 4 * self.beats
            if not 3 <= self.beats <= 8: raise SongError('a bar has 3 to 8 beats')
        elif k == 'swing':
            self.swing = number(v) / 100
            if not 0.5 <= self.swing < 0.8: raise SongError('swing goes from 50 (straight) to 75')
        elif k in ('tempo', 'lead-in', 'tail'):
            if number(v) <= 0: raise SongError('%s must be above zero' % k)
            setattr(self, k.replace('-', '_'), number(v))
        elif k == 'slow-down': self.slow_down = tuple(number(x) for x in v.split())
        else: raise SongError('"%s" is not a setting' % k)
        if self.slow_down is not None and len(self.slow_down) != 2: raise SongError('slow-down needs two numbers')
    def read_tune(self, line, arg):
        strong = self.strong.setdefault(arg, [])
        if line == 'silent':
            if self.slurs.get(arg) is not None: raise SongError('the slur from the bar before has to end before a silent bar')
            self.tunes[arg].append(None); strong.append(None); self.more.setdefault(arg, []).append(None); self.bows.setdefault(arg, []).append(None); return
        body, _, scale = line.partition('@'); scale = number(scale) if scale else 1.0
        try: bar, weights, more, bows, self.slurs[arg] = parse_hand(body, self.slurs.get(arg)); self.slur_line = self.reading
        except ValueError as e: raise SongError('"%s" is not a note' % e)
        if bows and bows[0][0] and (not self.tunes[arg] or not self.tunes[arg][-1] or self.tunes[arg][-1][-1][0] is None): raise SongError('a rest cannot be slurred')
        n = sum(d for _, d in bar)
        if n != self.bar: raise SongError('this bar lasts %d sixteenths; it should be %d' % (n, self.bar))
        weights = [w.times(scale) if isinstance(w, Swell) else w * scale for w in weights]
        if not all(0 < x <= 2 for w in weights for x in getattr(w, 'points', (w,))): raise SongError('a strength is above 0 and at most 2; 1 is a usual note')
        # a bar that starts with dashes: lengthen the note it holds on, which may have begun several bars back
        bars = self.tunes[arg]; bars.append(bar); strong.append(weights); self.more.setdefault(arg, []).append(more); self.bows.setdefault(arg, []).append(bows); held = self.carried.setdefault(arg, {}); sounding = self.open.get(arg)
        if line.replace('|', ' ').split()[0].strip('-') == '':
            if sounding is None or sounding[1] != len(bars) - 2: raise SongError('this bar starts by holding a note, but the bar before does not end with one')
            i = sounding[0]; p, d = bars[i][-1]; bars[i][-1] = (p, d + bar[0][1]); held[len(bars) - 1] = p
            self.open[arg] = (i, len(bars) - 1) if len(bar) == 1 else None
        else: self.open[arg] = None
        if self.open[arg] is None and bar[-1][0] is not None: self.open[arg] = (len(bars) - 1, len(bars) - 1)
    def closed(self, kind, arg):
        if kind == 'tune' and self.slurs.get(arg) is not None: raise SongError('the slur that is still open in line %d, the last of [tune %s], has no end: a ")" is missing' % (self.slur_line, arg))
    def read_words(self, line, arg):
        for w in line.replace('|', ' ').split():
            if not SYLLABLE.fullmatch(w): raise SongError('"%s" cannot be sung: a syllable is any of m n l v w y h, then a, e, i, o or u, and perhaps a second vowel it turns into, such as "la", "u" or "li>u"; or "mm", which is hummed' % w)
            self.words[arg].append(w)
    def set_words(self):
        """gives each note of a tune its syllable from [words] of the same name; rests and slurred notes get none"""
        for tune, words in self.words.items():
            if tune not in self.tunes: raise SongError('%s: there are [words %s], but no tune of that name' % (self.path, tune))
            left = list(words); want = sum(p is not None and not j for bar, bows in zip(self.tunes[tune], self.bows[tune]) for (p, _), (j, *_) in zip(bar or (), bows or ()))
            if want != len(left): raise SongError('%s: [words %s] has %d syllables, but the tune has %d notes to sing (a slurred note carries the last vowel on)' % (self.path, tune, len(left), want))
            self.sung[tune] = [None if bar is None else [left.pop(0) if p is not None and not j else None for (p, _), (j, *_) in zip(bar, bows)] for bar, bows in zip(self.tunes[tune], self.bows[tune])]
    def read_chords(self, line, _):
        k, eq, v = line.partition('=')
        if not eq: raise SongError('expected "name = notes"')
        self.chords[k.strip()] = notes(v)
    def read_progression(self, line, arg):
        part = []          # a bar with several chords, as far as it is filled: Em:8 C:8
        for w in line.split():
            c, _, long = w.rpartition(':')
            if w not in self.chords and c and re.fullmatch(r'[1-9]\d*', long):
                if c not in self.chords: raise SongError('there is no chord called "%s"' % c)
                part.append((c, int(long))); full = sum(d for _, d in part)
                if full > self.bar: raise SongError('%s make %d sixteenths, but a bar has %d' % (' '.join('%s:%d' % x for x in part), full, self.bar))
                if full == self.bar: self.progressions[arg].append(tuple(part)); part = []
                continue
            if part: raise SongError('%s needs a length too, as in %s:%d, for it begins inside a bar' % (w, w.partition('*')[0], self.bar - sum(d for _, d in part)))
            c, _, times = w.partition('*')
            if c not in self.chords: raise SongError('there is no chord called "%s"' % c)
            if times and not re.fullmatch(r'[1-9]\d*', times): raise SongError('a chord lasts a whole number of bars, so "%s" will not do. For harmony, which is not heard, two chords can share a bar: Am:8 F:8. For chords that sound, write them as a tune, or as two parts with a rhythm each' % w)
            self.progressions[arg] += [c] * (whole(times) if times else 1)
        if part: raise SongError('%s fill only %d of the %d sixteenths of a bar' % (' '.join('%s:%d' % x for x in part), sum(d for _, d in part), self.bar))
    def read_rhythm(self, line, arg):
        body, _, scale = line.partition('@')
        if '/' in scale: raise SongError('one @ at the very end sets the strength of the whole rhythm; for one hit, write no strength here and use two rhythms')
        self.rhythms[arg] = ([[(s, int(d)) for s, d in cell] for cell in cells(body, self.bar)], number(scale) if scale else 1.0)
    def read_hits(self, line, _):
        k, eq, v = line.partition('=')
        if not eq: raise SongError('expected "name = steps"')
        self.hits.setdefault(k.strip(), []).extend(cells(v.strip().rstrip('/'), self.bar))      # a second line with the same name carries on from the first
    def read_drums(self, line, arg):
        who, eq, rest = line.partition('=')
        if not eq: raise SongError('expected "voice = steps"')
        voices = []
        for w in who.split('+'):
            v, _, scale = w.strip().partition('*'); voices.append((self.voice(v), number(scale) if scale else 1.0))
        L = dict(voices=voices, scale=1.0, first=99, avoid=None, flat=False, limit=self.bar, bars=None); words = rest.split(); steps = []
        while words:
            w = words.pop(0); value = lambda: words.pop(0) if words else ''
            if w[0] == '@': L['scale'] = number(w[1:])
            elif w == 'first': L['first'] = whole(value())
            elif w == 'avoid': L['avoid'] = self.pattern(value())
            elif w == 'flat': L['flat'] = True
            elif w.startswith('fill<'): L['limit'] = number(w[5:])
            elif w == 'bars': L['bars'] = {whole(x) for x in words}; words = []
            elif w in self.hits: L['cells'] = self.hits[w]
            elif re.match(r'[\d./-]', w): steps.append(w)
            else: raise SongError('"%s" is neither a step nor a pattern from a [hits] section' % w)
        if steps: L['cells'] = cells(' '.join(steps), self.bar)
        if 'cells' not in L: raise SongError('no steps given')
        ways = {w.way for bar in L['cells'] for _, w in bar if isinstance(w, Stroke)}
        if ways and {v for v, _ in voices} != {'snare'}: raise SongError('the letters after a step (%s) are for the snare alone' % ' '.join(sorted(ways)))
        self.ways |= ways; self.drums[arg].append(L)
    def read_layout(self, line, _):
        part, _, rest = line.partition(' '); rest = rest.strip()
        if part == 'fills': self.fills = set(range(whole(rest.split()[1]), self.need_bars() + 1, whole(rest.split()[1]))) if rest.startswith('every ') else {whole(x) for x in rest.split()}; return
        if part in ('crash', 'swell'):
            body, _, scale = rest.partition('@')
            if any(whole(b) > self.need_bars() for b in body.split()): raise SongError('a bar is past the end (the song has %d bars)' % self.bars)
            self.once += [(whole(b), self.voice(part), number(scale or '1')) for b in body.split()]; return
        if part not in PARTS + ('drums', 'harmony'): raise SongError('there is no part called "%s"; the parts are %s' % (part, ', '.join(PARTS + ('drums', 'harmony'))))
        out = self.drum_layout if part == 'drums' else self.layout.setdefault(part, [])
        for item in rest.split(','):
            w = item.split()
            if len(w) < 2: raise SongError('expected "bars name", found "%s"' % item.strip())
            a, z = span(w[0]); what, start = w[1], 1 if part != 'drums' else None          # drum patterns count from bar 1 of the song, unless the layout says from where
            if z > self.need_bars(): raise SongError('bar %d is past the end (the song has %d bars)' % (z, self.bars))
            extra = dict(zip(w[2::2], w[3::2])); known = ('from', 'after', 'up', 'down') if part in MELODIC else ('from',)
            if len(w) % 2 or len(extra) != len(w) // 2 - 1 or not set(extra) <= set(known): raise SongError('did not understand "%s"; after the name can come %s, each with a whole number' % (' '.join(w[2:]), ', '.join(known)))
            if 'from' in extra: start = whole(extra['from'])
            for thing in what.split('/') if part not in BEDS else ():
                known = self.drums if part == 'drums' else self.tunes if part in MELODIC else self.progressions if thing == what.split('/')[0] else self.rhythms
                if thing not in known: raise SongError('there is no %s called "%s"' % ('drum level' if part == 'drums' else 'tune' if part in MELODIC else 'progression or rhythm', thing))
            if part in STRUCK and what.count('/') != 1: raise SongError('%s need a progression and a rhythm, such as "full/busy"' % part)
            if part in MELODIC and not part.startswith('piano') and any(c and part not in BOWED + BOWED_GUITAR + ('continuo', 'choir') or g for m in self.more[what] or () for c, g in m or ()): raise SongError('"%s" has chords (+) or crushed notes (>), which only the piano plays; the continuo, the choir, the bowed strings and the bowed guitar can have chords' % what)
            if part in MELODIC and part not in BOWED + SINGERS and any(isinstance(w, Swell) for m in self.strong[what] for w in m or ()): raise SongError('"%s" has notes that swell (:.4>.9), which only the violins, the viola, the cello and the singers can do' % what)
            if part in BOWED_GUITAR + SINGERS and any(b[1] or b[2] for m in self.bows[what] for b in m or ()): raise SongError('"%s" has trills (~) or hard pulls (^), which only the violins, the viola and the cello play' % what)
            if part in MELODIC and part not in BOWED + BOWED_GUITAR + SINGERS and any(any(b) for m in self.bows[what] for b in m or ()): raise SongError('"%s" has slurs, trills (~) or hard pulls (^), which only the violins, the viola and the cello play (slurs also the bowed guitar and the singers)' % what)
            if part in BEDS and what != 'on': raise SongError('%s is just "on"' % part)
            if any(a <= y and x <= z for x, y, *_ in out): raise SongError('bars %s are already taken in this part' % w[0])
            if {'after', 'up', 'down'} & set(extra):
                late, up = whole(extra.get('after', '0')), whole(extra.get('up', '0')) - whole(extra.get('down', '0'))
                if late >= self.bar * (z - a + 1): raise SongError('"after %d" is in sixteenths, and bars %s have only %d' % (late, w[0], self.bar * (z - a + 1)))
                what, start = self.shifted(what, start, z - a + 1, late, up), 1
            out.append((a, z, what, start))
    def shifted(self, tune, start, count, late, up):
        """writes out a tune for `count` bars, from its bar `start`, beginning `late` sixteenths into the first and moved by `up` semitones -> the name of the new tune"""
        new = '%s from %d for %d after %d up %d' % (tune, start, count, late, up); bars = self.tunes[tune]; sung = self.sung.get(tune)
        if new in self.tunes: return new
        found = []          # (where it starts, pitch, length, strength, what the hand adds)
        for i in range(count):
            j = (start - 1 + i) % len(bars); at = self.bar * i + late
            for (p, d), w, (chord, crushed), (joined, hard, upper), word in zip(bars[j] or (), self.strong[tune][j] or (), self.more[tune][j] or (), self.bows[tune][j] or (), sung[j] or () if sung else [None] * 99):
                if p is not None and at < self.bar * count: found.append((at, p + up, d, w, (tuple(q + up for q in chord), tuple(q + up for q in crushed)), (joined, hard, None if upper is None else tuple(q + up for q in upper)), word))
                at += d
        out, strong, more, bows, words, carried = [], [], [], [], [], {}; still, until = None, 0          # the note that runs over the barline, and where it ends
        for b in range(count):
            here = [f for f in found if self.bar * b <= f[0] < self.bar * (b + 1)]; at = self.bar * b; bar = []
            if until > at: carried[b] = still
            for s, p, d, w, m, bow, word in here:
                if s > at: bar.append(((None, s - at), 1.0, ((), ()), (False, False, None), None))
                bar.append(((p, d), w, m, (bow[0] and (len(bar) > 0 or 0 < until == s), *bow[1:]), word)); at = s + d; still, until = p, at
            if at < self.bar * (b + 1): bar.append(((None, self.bar * (b + 1) - at), 1.0, ((), ()), (False, False, None), None))
            quiet = not here and b not in carried; out.append(None if quiet else [x[0] for x in bar]); strong.append(None if quiet else [x[1] for x in bar]); more.append(None if quiet else [x[2] for x in bar]); bows.append(None if quiet else [x[3] for x in bar]); words.append(None if quiet else [x[4] for x in bar])
        self.tunes[new], self.strong[new], self.more[new], self.bows[new], self.carried[new] = out, strong, more, bows, carried
        if sung: self.sung[new] = words
        return new
    def read_parts(self, line, _):
        w = line.split()
        if len(w) != 3: raise SongError('expected "part setting value"')
        who, what, v = w
        if who == 'drums' and what == 'loose': self.loose = number(v)
        elif who == 'piano' and what == 'late': self.late = number(v) / 1000
        elif who == 'drums' and what == 'timing': self.drum_timing = number(v) / 1000
        elif who == 'drums' and what == 'lean': self.drums_lean = number(v) / 1000
        elif who in VOICES and what == 'late': self.drums_late[self.voice(who)] = number(v) / 1000
        elif who == 'bass' and what == 'pickup':
            if v not in ('precision', 'jazz'): raise SongError('the pickup is precision or jazz')
            self.pickup = v
        elif who == 'bass' and what == 'amp':
            if v not in ('clean', 'tube'): raise SongError('the amp of the bass is clean or tube')
            self.bass_amp = v
        elif who == 'bass' and what == 'tone':
            self.bass_tone = number(v)
            if not 0 <= self.bass_tone <= 10: raise SongError('tone is 0 (dark) to 10 (nothing taken away)')
        elif who == 'crash' and what == 'ring':
            self.ring = number(v)
            if not 0.5 <= self.ring <= 2: raise SongError('ring is 0.5 to 2 times the usual length')
        elif who == 'cello' and what == 'hoarse':
            self.hoarse = number(v)
            if not 0 <= self.hoarse <= 2: raise SongError('hoarse is 0 (clean) to 2 (very scratchy)')
        elif what == 'tremolo' and who in GUITARS[:3]:
            self.tremolo[who] = whole(v)
            if not 1 <= self.tremolo[who] <= 4: raise SongError('tremolo is 1 to 4 strokes in each sixteenth')
        elif what == 'touch' and who in GUITARS[:3] and v == 'fingers': self.touch[who] = v
        elif what == 'touch' and who == 'piano' and v == 'hands': self.touch[who] = v
        elif what == 'players' and who in BOWED + ('bowed-guitar',) + SINGERS:
            self.players[who] = whole(v)
            if not 1 <= self.players[who] <= (2 if who == 'bowed-guitar' else 8): raise SongError('1 to 8 can play a part together, or 2 bowed guitars')
        elif what == 'edge' and who in BOWED:
            self.edge[who] = number(v)
            if not -12 <= self.edge[who] <= 6: raise SongError('edge is -12 to 6 dB')
        elif who == 'drums' and what == 'quietest': self.quietest = number(v)
        elif what == 'transpose' and who in MELODIC: self.transpose[who] = int(number(v))
        elif what == 'tuning' and who in ('glock1', 'glock2', 'organ'): self.tuning[who] = number(v)
        elif what == 'pan' and who in VOICES: self.pan[self.voice(who)] = number(v)
        elif what == 'sound' and v in SOUNDS.get(who, ()): self.sound[who] = v
        else: raise SongError('%s has no setting "%s %s"' % (who, what, v))
    def read_time(self, line, _):
        w = line.split()
        if w[0] == 'tempo': self.tempos += points(line[5:])
        elif w[0] == 'pause' and len(w) == 3: self.pauses.append((number(w[1]), number(w[2])))
        else: raise SongError('expected "tempo 1 72, 9 60" (bar and beats per minute) or "pause 17 .8" (bar and seconds)')
        if any(b[0] <= a[0] for a, b in zip(self.tempos, self.tempos[1:])): raise SongError('the bars must go upwards')
        if any(not 20 <= v <= 300 for _, v in self.tempos): raise SongError('a tempo is 20 to 300')
        if any(not (1 < b <= self.need_bars() + 1 and 0 < s <= 3) for b, s in self.pauses): raise SongError('a pause goes before a bar from 1.06 to the end, and lasts up to 3 seconds')
    def read_sustain(self, line, _):
        w = line.split()
        if len(w) not in (2, 3) or w[2:] not in ([], ['ring']): raise SongError('expected bars and how often the pedal is lifted, in sixteenths: "1-8 16"; the last bars of a song can add "ring"')
        a, z = span(w[0]); every = whole(w[1])
        if w[2:]:
            if z != self.bars: raise SongError('only the pedal of the last bar can ring on: after it nothing is played')
            self.rings = True
        if not every: raise SongError('the pedal has to be lifted at least every so often')
        self.sustain.append((a, z, every))
    def read_hidden(self, line, _):
        k, v = (line.split(None, 1) + [''])[:2]
        if re.match(r'\d', k):
            a, z = span(k); own = notes(v)
            if not own: raise SongError('no notes given')
            if any(a <= y and x <= z for x, y, _ in self.clouds): raise SongError('bars %s have their notes already' % k)
            self.clouds.append((a, z, tuple(sorted(set(own)))))
        elif k in ('louder', 'softer', 'bright', 'hold'): self.hiding[k] = points(v)
        elif k in ('gap', 'every'):
            self.hiding[k] = whole(v)
            if not self.hiding[k]: raise SongError('%s is at least 1 sixteenth' % k)
        elif k == 'lean': self.hiding[k] = number(v)
        else: raise SongError('expected bars and the notes that always sound, or gap, every, lean, bright, hold, louder or softer')
    def read_moves(self, line, _): k, _, v = line.partition(' '); self.moves[self.known(k, tuple(p for p in PARTS if p not in LOWER) + DRUMS + ('drums',))] = points(v)
    def read_vibrato(self, line, _):
        k, _, v = line.partition(' '); self.vibrato[self.known(k, BOWED + ('flute',))] = points(v)
        if any(not 0 <= y <= 2 for _, y in self.vibrato[k]): raise SongError('vibrato is 0 (a plain note) to 2; 1 is the usual')
    def read_amp(self, line, _): k, _, v = line.partition(' '); self.amp[self.known(k, GUITARS + ('bowed-guitar', 'bass'))] = points(v)
    def read_filter(self, line, _):
        k, unit, v = (line.split(None, 2) + ['', ''])[:3]; self.known(k, ('mix', 'drums') + tuple(p for p in PARTS if p not in (*BEDS, *LOWER)) + DRUMS)
        if unit not in ('hz', 'octaves'): raise SongError('say "hz" or "octaves" (above 100 Hz) after the part')
        self.filters[k] = (unit, points(v))
    def read_pump(self, line, _): k, d, back = (line.split() + ['0.2'])[:3]; self.pump[self.known(k, ('bass', 'stabs', 'organ', 'rhodes', 'pad', 'kalimba', 'flute'))] = (number(d), number(back))
    def read_levels(self, line, arg):
        if arg not in ('', 'loudness'): raise SongError('it is either [levels] or [levels loudness]')
        if self.levels and self.by_loudness != (arg == 'loudness'): raise SongError('use one kind of [levels], not both')
        self.by_loudness = arg == 'loudness'; names = tuple(k for k in LEVELS if k != 'glock') + SPLIT if self.by_loudness else LEVELS
        self.levels.update({self.known(k, names): number(v) for k, v in self.pairs(line)})
    def read_echo(self, line, _): self.echo.update({self.known(k, ('glock1', 'glock2', 'glock-chords', 'stabs', 'rhodes', 'bass', 'organ', 'kalimba', 'flute', 'pad', 'strings', 'continuo', 'bowed-guitar', 'hidden') + GUITARS + BOWED + SINGERS): number(v) for k, v in self.pairs(line)})
    def read_reverb(self, line, _):
        for k, v in self.pairs(line):
            if k != 'seconds': self.reverb[self.known(k, ('glock1', 'glock2', 'glock-chords', 'stabs', 'rhodes', 'bass', 'organ', 'kalimba', 'flute', 'pad', 'air', 'hands', 'shaker', 'echo', 'strings', 'kick', 'snare', 'toms', 'ride', 'cymbal', 'feedback', 'piano', 'foot', 'continuo', 'bowed-guitar', 'hidden') + GUITARS + BOWED + SINGERS)] = number(v)
            elif 1 <= number(v) <= 12: self.reverb_seconds = number(v)
            else: raise SongError('the reverb can last 1 to 12 seconds')
    def read_mix(self, line, _):
        for k, v in self.pairs(line): setattr(self, self.known(k, ('drive', 'room', 'wobble', 'quieter')), number(v))
        if not 0 <= self.wobble <= 50: raise SongError('wobble is 0 to 50 cents')
        if not 0 <= self.quieter <= 20: raise SongError('quieter is 0 to 20 dB')
    def read_sections(self, line, _):
        w, _, nm = line.partition(' ')
        if not re.match(r'\d', w): raise SongError('the bars come first here: "1-8 %s"' % w)
        a, z = span(w); full = nm.endswith('*'); nm = nm.rstrip('* ').strip(); self.sections.append((nm, a, z))
        if full: self.fullest = (nm, a, z)
    def read_ending(self, line, _):
        w = line.split(); who = self.known(w[0], ('glock1', 'glock2', 'glock-chords', 'rhodes', 'bass', 'kalimba')); o = dict(who=who, level=0.0, hard=0.6, start=0.0, step=0.0, widen=0.0, length=4.0, gain=1.0); i = 1
        while i < len(w) and w[i] != 'notes':
            if w[i] not in o or w[i] == 'who' or i + 1 == len(w): raise SongError('did not understand "%s"' % w[i])
            o[w[i]] = number(w[i + 1]); i += 2
        o['notes'] = notes(' '.join(w[i + 1:]))
        if not o['notes']: raise SongError('no notes given')
        self.ending.append(o)
    def read_picture(self, line, _): b, _, text = line.partition(' '); self.pictures.append((whole(b), text.strip()))
    # ---------- helpers ----------
    def voice(self, v): return {'hat': 'ch', 'open': 'oh', 'knock': 'far'}.get(self.known(v, VOICES), v)
    def known(self, k, names):
        if k not in names: raise SongError('"%s" is not one of: %s' % (k, ', '.join(names)))
        return k
    def pattern(self, k): self.known(k, tuple(self.hits)); return self.hits[k]
    def pairs(self, line):
        w = line.split()
        if len(w) % 2: raise SongError('expected names and numbers in pairs')
        return list(zip(w[::2], w[1::2]))
    def need_bars(self):
        if not self.bars: raise SongError('the song needs a "bars" line at the top')
        return self.bars
    def finish(self):
        if not self.bars: raise SongError('%s: the song needs a "bars" line at the top' % self.path)
        if not self.sections: self.sections = [('all', 1, self.bars)]
        self.fullest = self.fullest or max(self.sections, key=lambda s: s[2] - s[1])
        for kind in ('tunes', 'progressions', 'rhythms', 'hits'):
            for k, v in getattr(self, kind).items():
                if not v: raise SongError('%s: [%s %s] is empty' % (self.path, kind.rstrip('s') if kind != 'hits' else kind, k))
        if max(z for _, _, z in self.sections) > self.bars: raise SongError('%s: a section runs past bar %d' % (self.path, self.bars))
        for part, unit in (('organ', 'hz'), ('stabs', 'hz'), ('pad', 'hz'), ('strings', 'hz')): self.filters.setdefault(part, (unit, [(1.0, 1200.0)]))
        if not self.by_loudness and set(self.moves) & set(DRUMS + ('drums',)): raise SongError('%s: [moves] on the drums need [levels loudness]' % self.path)
        shared = {'glock1', 'glock2', 'glock-chords', 'rhodes-chords'} & set(self.filters)
        if shared and not self.by_loudness: raise SongError('%s: [filter] on %s needs [levels loudness]' % (self.path, ', '.join(sorted(shared))))
        for part, rows in self.layout.items():
            for _, _, what, _ in rows if part != 'harmony' and part not in MELODIC else ():
                if any(isinstance(c, tuple) for c in self.progressions.get(what.split('/')[0], ())): raise SongError('%s: "%s" has bars with more than one chord, which only harmony can follow; %s holds a chord for a whole bar' % (self.path, what.split('/')[0], part))
        for g in GUITARS[:3]:
            if g in self.amp and self.sound.get(g) in ('nylon', 'nylon-soft', 'steel'): raise SongError('%s: %s is an acoustic guitar, which has no amp: take it out of [amp]' % (self.path, g))
            if g in self.touch and g in self.tremolo: raise SongError('%s: %s can have touch or tremolo, not both' % (self.path, g))
        if self.hoarse and self.sound.get('cello') != 'solo': raise SongError('%s: "cello hoarse" needs "cello sound solo"' % self.path)
        if bool(self.clouds) != ('hidden' in self.layout): raise SongError('%s: a hidden tune needs both a line in [layout] and the notes around it in [hidden]' % self.path)
        for b in range(1, self.bars + 1) if self.clouds else ():
            at = self.bar * (b - 1)
            for p, d in self.line('hidden', b) or ():
                if p is not None and p not in (self.around(b) or ()): raise SongError('%s: %s in bar %d of the hidden tune is not among the notes around it in [hidden]' % (self.path, name(p), b))
                if p is not None and at % self.hiding['every']: raise SongError('%s: a note in bar %d of the hidden tune falls between two strikes of the chord' % (self.path, b))
                at += d
        used = {LOWER[p] if p in LOWER else p if self.by_loudness else 'glock' if p.startswith('glock') else 'rhodes' if p == 'rhodes-chords' else p for p in list(self.layout) + [o['who'] for o in self.ending] if p != 'harmony'}
        for L in [L for v in self.drums.values() for L in v]: used |= {{'ch': 'hat', 'oh': 'open', 'far': 'knock', 'crash': 'cymbal', 'swell': 'cymbal', 'drum-low': 'hands', 'drum-high': 'hands', 'drum-slap': 'hands', 'tom-high': 'toms', 'tom-mid': 'toms', 'tom-low': 'toms', 'rim': 'snare'}.get(v, v) for v, _ in L['voices']}
        if self.once: used.add('cymbal')
        missing = sorted(used - set(self.levels))
        if missing: raise SongError('%s: [levels] has no level for %s' % (self.path, ', '.join(missing)))
    # ---------- what plays in bar b (from 1); None = the part rests ----------
    def around(self, b): return next((own for a, z, own in self.clouds if a <= b <= z), None)          # the notes that hide a tune
    def at(self, table, b):
        for a, z, what, start in table:
            if a <= b <= z: return what, b - a + start - 1
        return None, 0
    def line(self, part, b):
        what, i = self.at(self.layout.get(part, ()), b)
        if what is None: return None
        bar = self.tunes[what][i % len(self.tunes[what])]; up = self.transpose.get(part, 0)
        if bar is None: return None
        bar = [(None if p is None else p + up, d) for p, d in bar]; over = sum(d for _, d in bar) - self.bar * (1 + next(z for a, z, *_ in self.layout[part] if a <= b <= z) - b)
        return bar if over <= 0 else bar[:-1] + [(bar[-1][0], bar[-1][1] - over)]          # a note held on stops where the part's bars run out
    def held(self, part, b):
        """the note this part is still holding from the bar before, or None"""
        what, i = self.at(self.layout.get(part, ()), b)
        if what is None: return None
        first = any(a == b for a, *_ in self.layout[part]); p = self.carried.get(what, {}).get(i % len(self.tunes[what])); return None if first or p is None else p + self.transpose.get(part, 0)
    def strengths(self, part, b):
        """how hard each note of line(part, b) is played, against the usual"""
        what, i = self.at(self.layout.get(part, ()), b); return self.strong[what][i % len(self.strong[what])]
    def hand(self, part, b):
        """for each note of line(part, b): the notes below it in its chord, and the notes crushed in before it"""
        what, i = self.at(self.layout.get(part, ()), b); up = self.transpose.get(part, 0); return [(tuple(p + up for p in c), tuple(p + up for p in g)) for c, g in self.more[what][i % len(self.more[what])]]
    def bowing(self, part, b):
        """for each note of line(part, b): whether it is slurred to the one before, whether it is a hard pull, and the notes of its trill: (the upper one, and the lower one if it closes with a turn), or None"""
        what, i = self.at(self.layout.get(part, ()), b); up = self.transpose.get(part, 0); return [(j, h, None if u is None else tuple(q + up for q in u)) for j, h, u in self.bows[what][i % len(self.bows[what])]]
    def syllables(self, part, b):
        """what a singer sings on each note of line(part, b); None: the last vowel goes on"""
        what, i = self.at(self.layout.get(part, ()), b); return self.sung[what][i % len(self.sung[what])] if what in self.sung else [None] * 99
    def chord(self, part, b):
        what, i = self.at(self.layout.get(part, ()), b)
        if what is None: return None
        prog = self.progressions[what.split('/')[0]]; return self.chords[prog[i % len(prog)]]
    def chord_names(self, b):
        """the harmony of bar b -> ((where it begins, how many sixteenths, the chord's name), ...), or None"""
        for part in ('harmony', 'organ', 'pad', 'strings', 'stabs'):
            what, i = self.at(self.layout.get(part, ()), b)
            if what is not None:
                prog = self.progressions[what.split('/')[0]]; c = prog[i % len(prog)]; c = c if isinstance(c, tuple) else ((c, self.bar),); at = accumulate((d for _, d in c), initial=0); return tuple((a, d, nm) for a, (nm, d) in zip(at, c))
    def stabs(self, b, part='stabs'):
        """-> (chord, [(step, length)], strength) or None"""
        what, i = self.at(self.layout.get(part, ()), b)
        if what is None: return None
        rhythm, scale = self.rhythms[what.split('/')[1]]; return self.chord(part, b), rhythm[i % len(rhythm)], scale
    def drum_level(self, b):
        """-> (level, which bar of its patterns this is, from 0)"""
        for a, z, what, start in self.drum_layout:
            if a <= b <= z: return what, b - 1 if start is None else b - a + start - 1
        return None, 0
def load():
    path = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('SONG', '')
    if not path.endswith('.song'): sys.exit('which song? Name a song file, such as songs/clocks.song')
    try: return Song(path)
    except FileNotFoundError: sys.exit('there is no file %s' % path)
    except SongError as e: sys.exit(str(e))
SONG = load()
BUILD = Path(__file__).resolve().parent.parent / 'build' / SONG.slug; BUILD.mkdir(parents=True, exist_ok=True)      # everything generated goes here
def root(chord):
    """the pitch class a chord's name starts with (F for Fmaj9), or None: a bass note F is not a clash even if the chord is written without it"""
    m = re.match(r'([A-G])([#b]?)(?=$|\d|m|M|sus|dim|aug|add|[-+(ø°])', chord)
    return None if not m else (midi(m[1].lower() + m[2] + '4')) % 12
def stretches(bars): return ', '.join('%d-%d' % (r[0], r[-1]) if len(r) > 1 else '%d' % r[0] for r in ([b for _, b in g] for _, g in groupby(enumerate(bars), lambda e: e[1] - e[0])))
def strangers():
    """places where the harmony line, which names the chords on the picture and checks the tunes, is not what the chord parts play"""
    out = []
    for part in ('organ', 'pad', 'strings', 'glock-chords') + STRUCK:
        lost, late = {}, {}
        for b in range(1, SONG.bars + 1):
            what, i = SONG.at(SONG.layout.get(part, ()), b); own, j = SONG.at(SONG.layout.get('harmony', ()), b)
            if what is None or own is None: continue
            a, h = (SONG.progressions[w.split('/')[0]] for w in (what, own)); a, h = a[i % len(a)], h[j % len(h)]; hs = [c for c, _ in h] if isinstance(h, tuple) else [h]; h = ' then '.join(hs); extra = set().union(*({p % 12 for p in SONG.chords[a]} - {p % 12 for p in SONG.chords[c]} - {root(c)} for c in hs))
            if a != h and what.split('/')[0] == own: late[b] = (a, h)
            elif extra: lost[b] = (a, h)
        for found, why in ((late, 'the same progression, but at a different place in it'), (lost, 'notes that are not in it')):
            if found: b = min(found); out.append('%s against harmony in bars %s: %s (bar %d plays %s, harmony says %s)' % (part, stretches(sorted(found)), why, b, *found[b]))
    return out
def voices():
    """how each pair of tunes gets on: where they stand a half step apart (or that and some octaves), and where both move the same way into an octave or a fifth from another one"""
    lines = {}
    for part in [p for p in MELODIC if p in SONG.layout and p not in ('pedal', 'feedback')]:
        sound = lines[part] = {}; up = 12 if part.startswith('glock') else 0          # the glockenspiel sounds an octave above what is written
        for b in range(1, SONG.bars + 1):
            at = SONG.bar * (b - 1)
            for p, d in SONG.line(part, b) or ():
                if p is not None: sound.update({s: (p + up, at) for s in range(at, at + d)})
                at += d
    out = []; names = list(lines)
    for i, one in enumerate(names):
        for two in names[i + 1:]:
            x, y = lines[one], lines[two]; together = sorted(set(x) & set(y)); meet = []          # every pair of notes that sound together: (when, for how long, pitches)
            for s in together:
                k = (x[s], y[s])
                if meet and meet[-1][1] == k and meet[-1][0] + meet[-1][2] == s: meet[-1][2] += 1
                else: meet.append([s, k, 1])
            if len(together) < SONG.bar: continue
            grate = [s for s, ((p, _), (q, _)), long in meet if (max(p, q) - min(p, q)) % 12 == 1 and (long > 1 or s % 4 == 0)]; same = 0; moves = 0; parallel = []
            for (s, ((p, _), (q, _)), long), (t, ((p2, _), (q2, _)), _) in zip(meet, meet[1:]):
                if s + long == t and p != p2 and q != q2:
                    moves += 1; same += p2 - p == q2 - q
                    if (p - q) % 12 == (p2 - q2) % 12 and (p - q) % 12 in (0, 5, 7) and (p2 - p) * (q2 - q) > 0 and ((p - q) % 12 != 5 or p < q) and ((p - q) % 12 != 7 or p > q): parallel.append(t)
            where = lambda at: '%d in bars %s' % (len(at), stretches(sorted({s // SONG.bar + 1 for s in at}))) if at else 'none'
            out.append('%s with %s, %.3g bars together. Half-step clashes: %s. %s' % (one, two, len(together) / SONG.bar, where(grate), 'One doubles the other' if moves > 7 and same > 0.8 * moves else 'Parallel octaves or fifths: ' + where(parallel)))
    return out
if __name__ == '__main__':
    bad = 0
    for b in range(1, SONG.bars + 1):
        own = SONG.chord_names(b)
        if own is None: continue
        for part in ('rhodes', 'glock1', 'glock2', 'kalimba', 'flute', 'piano') + BOWED + SINGERS:
            pos = 0
            for p, d in SONG.line(part, b) or ():
                a, pos = pos, pos + d
                for at, long, c in own:
                    pcs = {p % 12 for p in SONG.chords[c]} | {root(c)}; over = min(pos, at + long) - max(a, at)          # how long the note and the chord sound together
                    if p is not None and (d if len(own) == 1 else over) > 1 and p % 12 not in pcs and (p - 1) % 12 in pcs: bad += 1; print('  bar %d: %s has %s, a half step above %s in %s' % (b, part, name(p), NAMES[(p - 1) % 12], c))
    print('%s reads cleanly: %d bars at %g BPM. Longer notes a half step above a chord note, which can grate: %d' % (SONG.path, SONG.bars, SONG.tempo, bad))
    for line in strangers(): print('  check: ' + line)
    for line in voices(): print('  ' + line)
