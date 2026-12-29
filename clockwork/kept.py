# Keeps the sound of each part between builds, so that render.py only plays again what has changed. Nobody has to list what a part depends on: while a part is
# played, everything it asks of the song is written down with the answer. Next time the same questions are asked, and if every answer is the same, so is the sound.
import hashlib, json, os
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
    """the kept sound of a part, or None if anything it was made from is different. basis: a mark of all that is not asked of the song"""
    try:
        note = json.loads((folder / (name + '.json')).read_text())
        if note['basis'] != basis or any(answer(song, q) != a for q, a in note['seen'].items()): return None
        with np.load(folder / (name + '.npz')) as z: return {k: z[k] if z[k].size else None for k in z.files} if mark(sorted(z.files)) == note['parts'] else None
    except Exception: return None          # missing, half written, or from an older engine: play it again
def save(folder, name, basis, seen, parts, dtype):
    folder.mkdir(exist_ok=True); note = folder / (name + '.json'); note.unlink(missing_ok=True)          # the note goes first and comes back last, so an interrupted build leaves nothing that looks finished
    np.savez(folder / (name + '.new.npz'), **{k: v.astype(dtype) if v.any() else np.zeros(0) for k, v in parts.items()}); os.replace(folder / (name + '.new.npz'), folder / (name + '.npz'))          # a silent part is stored as nothing
    note.write_text(json.dumps(dict(basis=basis, seen=seen, parts=mark(sorted(parts)))))
