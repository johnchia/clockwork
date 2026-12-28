# Clockwork Tag, take 12: the code

Everything that made take 12, the version John picked on Dec 27, 2026. There is no MIDI, no samples and no synth plugin in the chain: the notes are written as text, and Python computes every sound sample by sample.

Running `sh build.sh` in this folder rebuilds the track from nothing. On the machine it was made on, that took about 90 seconds and the result was identical, byte for byte, to the delivered audio and MIDI file.

## What you need

- Python 3 with numpy and Pillow (made with Python 3.13, numpy 2.5, Pillow 13)
- ffmpeg on the PATH (used to read the loudness and to encode mp4, mp3 and m4a)
- about 8 GB of free memory: the mix holds every part in memory at once

Only tried on Linux. The score picture uses the Inter font if it is installed and Pillow's built-in font otherwise; that fallback is the one line changed from the code as it ran.

## The steps (build.sh runs them in this order)

1. `python3 synth12.py` turns the notes into one sound file per part (stems12.npz).
2. `python3 mix12.py` sets the levels, adds the room, and writes mix12.wav. It prints what it measured.
3. `python3 checks12.py` reads mix12.wav back: length, peak, loudness, and the tune's pitches.
4. `python3 picture12.py score12.png "Clockwork Tag, take 12"` draws the score picture.
5. `python3 export_midi.py take12.mid` writes the same notes as a MIDI file.
6. `sh encode.sh mix12.wav score12.png "Clockwork Tag, take 12" out` makes the mp4, mp3 and m4a.

## Where things live

| File | What it holds |
| --- | --- |
| notation.py | The text notation for notes (`d5-` is an eighth note on D5; each `-` adds a sixteenth; `r` is a rest) and the counterpoint checker |
| piece2.py to piece7.py | The notes. Each file builds on the one before, the way the takes did: the round's tune (2), the second tune (3), the upside-down variation and the layout (4), red below blue (5), the organ pedal (6), organ in from bar 9 (7) |
| piece12.py | Take 12's one change to the notes: blue plays only where red rests |
| synth.py | The shared sound code: music-box tines, the box's body, filters, the room |
| synth12.py | Take 12's sound: tuning, faders over time, the organ, and the drum kit with its three pattern wheels (KICK_WHEEL, SNARE_WHEEL, HAT_WHEEL, LEVEL) |
| mix.py, mix12.py | The mixing desk: FADERS and SENDS near the top of mix12.py are the levels |
| checks12.py | The checks run on the finished file |
| picture12.py | The score picture |
| export_midi.py | The MIDI export |
| encode.sh | ffmpeg commands for the delivered files |
| piece.py | Take 1's notes. Not part of take 12's music; synth.py imports it, so it has to be present |
| original-logs/ | What the steps printed when take 12 was first made, to compare against |

## Good places to start changing it

- The tunes: `P`, `Q`, `PB`, `QB` in piece2.py and piece3.py.
- The drum patterns: the three wheels and `LEVEL` in synth12.py.
- The balance: `FADERS` in mix12.py (dB), and `LAYER_DB` and `FADER` in synth12.py.
- Tempo: `BPM` in synth12.py.

Run the two heavy steps (synth12.py, mix12.py) one at a time, not side by side, because of the memory they need.

The code was written by Claude, who measured the result but cannot hear it.
