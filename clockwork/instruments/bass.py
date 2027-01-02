# The basses.
import numpy as np
from ..dsp import SR, bp, fade_out, hp, lp, pk
from ..guitars import oversampled, string

# ---------- the bass ----------
def bass_note(p, dur, vel, r):
    """a warm, round bass: a plain low tone, plus a few overtones that open and close at the start of each note, so it can be followed on small speakers"""
    f = 440.0 * 2 ** ((p - 69) / 12); n = int((dur + 0.12) * SR); t = np.arange(n) / SR; ph = 2 * np.pi * f * t; x = np.sin(ph)
    bright = 420 + 800 * vel * r.uniform(0.9, 1.1) * np.exp(-t / 0.09)
    for k in range(2, 9): x += np.sin(k * ph) / k * 0.9 / np.sqrt(1 + (f * k / bright) ** 4)
    x = np.tanh(0.9 * x) * np.minimum(1, t / 0.006) * (0.8 + 0.2 * np.exp(-t / 0.15)) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.025)); return vel * fade_out(x, 10)
def sine_bass(p, dur, vel, r):
    """almost a pure tone, with just enough second harmonic to place its pitch; it leans in and lets go gently"""
    f = 440.0 * 2 ** ((p - 69) / 12); n = int((dur + 0.30) * SR); t = np.arange(n) / SR; ph = 2 * np.pi * f * t
    x = (np.sin(ph) + 0.07 * np.sin(2 * ph)) * np.sin(np.pi / 2 * np.minimum(1, t / 0.030)) ** 2 * (0.85 + 0.15 * np.exp(-t / 0.4)) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.06)); return vel * fade_out(x, 30)
def picked_bass(p, dur, vel, r):
    """a clean electric bass: a pick, a round low end, and only the hardest notes leaning on the amp"""
    x = string(p, dur, vel, r, ring=11.0, top=3000, pick=0.16, pickup=0.24, life=0.25); x = lp(x, 1100, 0.6) + 0.25 * x; return np.tanh(0.7 * x) / 0.7

OPEN = (28, 33, 38, 43)          # the four strings: E A D G
# Coils: how far from the bridge, as a part of the whole string, under the two low strings and under the two high ones; how much of the string each sees at once; and its share. Then the circuit: henries, ohms, and farads of the winding and the cable, and the volume knobs side by side, in ohms.
# The places are those owners measured on Fender basses. Coils of 6.0 and 3.6 henries: Lemme. The Precision then rings at 2.7 kHz, as was measured on a '58 type with 470 pF of cable; the Jazz has two coils side by side, so half the henries
PICKUPS = {'precision': (((0.172, 0.142, 0.030, 1.0),), (6.0, 10500, 580e-12, 250e3)), 'jazz': (((0.179, 0.179, 0.025, 0.6), (0.076, 0.076, 0.025, 0.6)), (1.8, 3700, 770e-12, 125e3))}
def knob(x, circuit, tone):
    """the wiring inside the bass. The tone knob is a resistor and a capacitor of 47 nF across the coils, so it can only take treble away: 10 is fully up, and 0 leaves little above 400 Hz, with a small bump below that, where the coils ring with the capacitor"""
    henries, ohms, farads, volume = circuit; m = len(x) + 4096; w = 2j * np.pi * np.fft.rfftfreq(m, 1 / SR); w[0] = 1e-3j; knob = 250e3 * (100 ** (tone / 10) - 1) / 99          # the knob turns evenly to the ear, not in ohms
    load = 1 / (1 / volume + 1 / 1e6 + w * farads + 1 / (knob + 1 / (w * 47e-9))); return np.fft.irfft(np.fft.rfft(x, m) * load / (load + ohms + w * henries), m)[:len(x)]

def fingered_bass(p, dur, vel, r, pickup='precision', tone=10.0):
    """one string of an electric bass plucked with the fingers, as its pickup hears it; clean_amp or bass_amp makes that the sound of a bass. Measured on two real ones: the overtones start as strong as the note and collapse within a third of a second,
    the higher the faster, which leaves the round tone behind them. Where they stood still, every note had one colour from start to end and sounded like a game console. The nearest string is used, and a fretted note is plucked and heard
    further along what is left of its string, so every note has a colour of its own. A hard stroke is much brighter, and the string rattles against the frets"""
    coils, circuit = PICKUPS[pickup]; f = 440.0 * 2 ** ((p - 69 + r.uniform(-0.04, 0.04)) / 12); n = int((dur + 0.16) * SR); t = np.arange(n) / SR; x = np.zeros(n); hard = float(np.clip((vel - 0.35) / 0.8, 0, 1))
    string = max([o for o in OPEN if o <= p] or [p]); short = 2 ** ((p - string) / 12); high = string >= 38; pluck = min(0.46, 0.20 * r.uniform(0.85, 1.15) * short); ph = 2 * np.pi * np.cumsum(f * (1 + 0.004 * vel * np.exp(-t / 0.05))) / SR; most = 1100 + 3600 * hard ** 1.3
    for k in range(1, 41):
        fk = f * k * np.sqrt(1 + 1.1e-4 * k * k)
        if fk > 7000: break
        tip = 1 / np.sqrt(1 + (fk / most) ** 2.4); heard = sum(g * np.sin(np.pi * k * min(0.49, (up if high else low) * short)) * np.sinc(k * wide * short) for low, up, wide, g in coils); a = np.sin(np.pi * k * pluck) * heard / k ** (0.75 - 0.5 * hard) * tip
        a = np.sign(a or 1) * np.hypot(a, 0.03 / k ** 0.6 * tip) * 10 ** (r.normal(0, 1.5) / 20); slow = 3.5 + 2.6 * min(k - 1, 9) * r.uniform(0.7, 1.3); quick = 75 * r.uniform(0.7, 1.3); stays = (0.8, 0.5, 0.42, 0.36)[min(k, 4) - 1]          # dB a second; and how much of it is left to the slow part
        x += a * np.sin(ph * (fk / f) + r.uniform(-0.3, 0.3)) * (stays * 10 ** (-slow * t / 20) + (1 - stays) * 10 ** (-(slow + quick) * t / 20))
    x /= np.abs(x[:int(0.2 * SR)]).max() + 1e-9; m = min(n, int(0.5 * SR)); u = t[:m]; rattle = bp(r.normal(0, 1, m), 1400, 0.45) * np.exp(-u / 0.06) * (0.5 + 0.5 * np.sin(ph[:m]) ** 2); tip = bp(r.normal(0, 1, m), 500, 0.5) * np.exp(-u / 0.008)
    x[:m] += (0.02 + 0.13 * hard ** 1.5) * rattle / (np.abs(rattle).max() + 1e-9) + (0.06 + 0.08 * hard) * tip / (np.abs(tip).max() + 1e-9); x *= np.minimum(1, t / 0.0025) * np.where(t < dur, 1.0, np.exp(-(t - dur).clip(0) / 0.022))
    x = knob(x + 0.10 * x * x, circuit, tone); return 0.75 * vel * fade_out(x, 10)          # the magnet pulls harder when the string comes near
def clean_amp(x):
    """a modern amp that never runs out of power, so it adds nothing and holds nothing back, and an even cabinet: it only leaves out what lies below 35 Hz and, gently, above 5 kHz"""
    return lp(hp(x, 35), 5000, 0.6)
def bass_amp(x, drive):
    """a valve amp and a closed cabinet with one fifteen-inch speaker, for the whole part at once. drive: dB into it, for each sample: 4 is warm, 12 growls. The valves and their power supply hold loud notes back a little, which evens out the line;
    the speaker adds weight around 80 Hz and lets almost nothing above 3 kHz through. Without it the part sounded like bare strings with the microphone close by"""
    g = 10 ** (np.asarray(drive) / 20); y = pk(pk(pk(hp(x, 32), 85, 0.7, 3.5), 480, 0.7, -3.0), 1300, 0.7, 2.5) * g; loud = np.sqrt(np.maximum(lp(y * y, 6.0, 0.5), 0)); y = y / (1 + 0.7 * loud)
    y = oversampled(y, lambda v: np.tanh(1.1 * v + 0.22) - np.tanh(0.22)); y = hp(y, 25); y = oversampled(1.2 * y, lambda v: v / (1 + np.abs(v) ** 2.5) ** 0.4)
    y = pk(pk(pk(hp(y, 42, 1.0), 82, 1.1, 2.5), 330, 0.9, -2.5), 1900, 0.9, 3.0); return lp(lp(y, 2900, 0.85), 4200) / (0.6 + 0.4 * g)
