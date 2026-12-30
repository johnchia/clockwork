# Keeps the sound of each part between builds, so that render.py only plays again what has changed. Nobody has to list what a part depends on: while a part is
# played, everything it asks of the song is written down with the answer. Next time the same questions are asked, and if every answer is the same, so is the sound.
import hashlib, json, os, tempfile, threading, zipfile
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
def mark(x): return hashlib.sha256((x if isinstance(x, bytes) else repr(x).encode())).hexdigest()[:24]
def code(names): return mark(b''.join((HERE / n).read_bytes() for n in names))
class Table:
    """one of the song's dictionaries, noting which entries are looked up"""
    def __init__(self, name, d, seen): self._name, self._d, self._seen = name, d, seen
    def _whole(self): self._seen[json.dumps(['all', self._name])] = mark(sorted(self._d.items())); return self._d
    def _entry(self, k): self._seen[json.dumps(['entry', self._name, k])] = mark(self._d.get(k, 'no entry'))
    def get(self, k, other=None): self._entry(k); return self._d.get(k, other)
    def __getitem__(self, k): self._entry(k); return self._d[k]
    def __contains__(self, k): self._entry(k); return k in self._d
    def __iter__(self): return iter(self._whole())
    def __len__(self): return len(self._whole())
    def __ror__(self, other): return other | self._whole()
    def __getattr__(self, k): return getattr(self._whole(), k)          # items, keys, values and the rest: it depends on all of it
class Watched:
    """the song, noting every question that is asked of it"""
    def __init__(self, song): self._song, self._seen = song, {}
    def __getattr__(self, k):
        v = getattr(self._song, k)
        if isinstance(v, dict): return Table(k, v, self._seen)
        if not callable(v): self._seen[json.dumps(['value', k])] = mark(v); return v
        def ask(*args): out = v(*args); self._seen[json.dumps(['ask', k, args])] = mark(out); return out
        return ask
def answer(song, question):
    kind, name, *rest = json.loads(question); v = getattr(song, name)
    return mark(sorted(v.items()) if kind == 'all' else v.get(rest[0], 'no entry') if kind == 'entry' else v if kind == 'value' else v(*rest[0]))
def load(folder, name, basis, song):
    """which stems of a part make a sound, if the part is kept, or None if anything it was made from is different. basis: a mark of all that is not asked of the song"""
    try:
        note = json.loads((folder / (name + '.json')).read_text())
        if note['basis'] != basis or any(answer(song, q) != a for q, a in note['seen'].items()): return None
        with np.load(folder / (name + '.npz')) as z: return note['sound'] if mark(sorted(z.files)) == note['parts'] else None
    except Exception: return None          # missing, half written, or from an older engine: play it again
def stem(folder, name, k):
    with np.load(folder / (name + '.npz')) as z: return z[k]
class Shelf:
    """a place for many long lines of numbers that are written once and read a little at a time: in a file without a name, which is gone when nobody uses it any more. The system keeps in memory what there is room for"""
    def __init__(self, folder): self.folder, self.free, self.one = folder, np.zeros(0), threading.Lock()
    def put(self, x):
        shape, x = x.shape, x.ravel()
        with self.one: y = self.room(len(x))
        y[:] = x; return y.reshape(shape)
    def room(self, n):
        if n > len(self.free):
            with tempfile.TemporaryFile(dir=self.folder) as f: size = max(n, 1 << 23); f.truncate(8 * size); self.free = np.asarray(np.memmap(f, float, 'r+', shape=(size,)))
        y, self.free = self.free[:n], self.free[n:]; return y
def write(path, arrays):
    """np.savez for (name, array) pairs that are made one at a time, so that only one has to be in memory"""
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_STORED, allowZip64=True) as z:
        for k, x in arrays:
            with z.open(k + '.npy', 'w', force_zip64=True) as f: np.lib.format.write_array(f, x, allow_pickle=False)
def save(folder, name, basis, seen, parts, dtype):
    folder.mkdir(exist_ok=True); note = folder / (name + '.json'); note.unlink(missing_ok=True)          # the note goes first and comes back last, so an interrupted build leaves nothing that looks finished
    names = sorted(parts); sound = []
    def each():
        while parts:
            k, v = parts.popitem(); on = bool(v.any()); sound.extend([k] * on); yield k, v.astype(dtype, copy=False) if on else np.zeros(0)          # a silent part is stored as nothing
    write(folder / (name + '.new.npz'), each()); os.replace(folder / (name + '.new.npz'), folder / (name + '.npz'))
    note.write_text(json.dumps(dict(basis=basis, seen=seen, parts=mark(names), sound=sound)))
