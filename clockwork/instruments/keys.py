# Electric keyboards.
import numpy as np
from ..dsp import SR, env, fade_out, lp

# ---------- electric piano, after a Rhodes: a struck tine in front of a magnetic pickup ----------
def keys_note(p, dur, vel, r):
    """The tine swings almost purely; the pickup, set a little off its centre, bends that into a warmer tone. A harder stroke swings
    wider, so it barks, and mellows as it dies away. The bright ping at the start is the tine's own second mode."""
    f = 440.0 * 2 ** ((p - 69 + r.uniform(-0.015, 0.015)) / 12)
    n = int((dur + 0.35) * SR); t = np.arange(n) / SR; ring = 4.5 * (261.6 / f) ** 0.5
    swing = (0.35 + 0.75 * vel) * (0.55 * np.exp(-t / 0.35) + 0.45) * env(n, ring) * np.minimum(1, t / 0.0015); ph = 2 * np.pi * f * t
    d = swing * np.sin(ph) + 0.32; x = 1 / (1 + 1.6 * d * d); x = np.diff(x, prepend=x[0]) * SR / (2 * np.pi * f)             # the pickup hears how fast the field changes
    x += 0.10 * vel * np.sin(6.27 * ph) * env(n, 0.35) + 0.035 * vel * np.sin(2 * np.pi * 1.003 * f * t + 1) * env(n, ring)    # the ping, and the tone bar slightly apart
    k = int(0.012 * SR); x[:k] += 0.02 * vel * lp(r.normal(0, 1, k), 1800) * np.hanning(k)                                    # the hammer
    x = lp(x, 2200 + 2600 * vel) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.07)); return fade_out(x, 20)

# ---------- chord stabs: a short, soft organ-like chord whose brightness snaps shut ----------
def stab_note(p, dur, bright, r):
    n = int((dur + 0.5) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2)); side = 1 if p % 2 else -1
    shut = bright * (0.45 + 1.1 * np.exp(-t / 0.09)); e = np.minimum(1, t / 0.004) * np.exp(-t / 0.35) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.09))
    for pan, cents in ((0.75 * side, 6.0), (-0.75 * side, -6.0)):
        f = 440.0 * 2 ** ((p - 69 + cents / 100) / 12); ph = 2 * np.pi * f * t + r.uniform(0, 6.28); x = np.zeros(n)
        for k in range(1, 16):
            if f * k > 6500: break
            x += np.sin(k * ph) / k / np.sqrt(1 + (f * k / shut) ** 4)
        out[:, 0] += np.cos((pan + 1) * np.pi / 4) * x * e; out[:, 1] += np.sin((pan + 1) * np.pi / 4) * x * e
    k = int(0.02 * SR); out[-k:] *= np.linspace(1, 0, k)[:, None]; return out
