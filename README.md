# Clockwork Tag

A piece for two glockenspiels, organ and a light drum kit. There is no MIDI, no samples and no synth plugin in the chain: the notes are written as text, and Python computes every sound sample by sample.

`sh build.sh` rebuilds the track from nothing into `build/`, in well under two minutes.

## What you need

- Python 3 with numpy and Pillow
- ffmpeg on the PATH (used to read the loudness and to encode mp4, mp3 and m4a)
- about 8 GB of free memory: the mix holds every part in memory at once

Only tried on Linux. The score picture uses the Inter font if it is installed and Pillow's built-in font otherwise.

## Where things live

| File | What it holds |
| --- | --- |
| clockwork/piece.py | The notes: three tunes, chords, pedal, and who plays in which bar |
| clockwork/notation.py | The text notation (`d5-` is an eighth note on D5; each `-` adds a sixteenth; `r` is a rest) and the counterpoint checker |
| clockwork/groove.py | The drum patterns: three wheels (kick, snare, hat) and how much of each plays at each level |
| clockwork/instruments.py | The sound of each instrument: glockenspiel, organ, pedal, kit |
| clockwork/render.py | Plays the notes on the instruments, one sound file per part; tempo and fader moves over time |
| clockwork/mix.py | The mixing desk: `FADERS` are the levels, `WET` is the amount of room |
| clockwork/room.py | The room: where each instrument stands (`PLACES`), its reflections, and the shared tail |
| clockwork/dsp.py | Filters, envelopes, loudness |
| clockwork/checks.py | Checks run on the finished file |
| clockwork/picture.py, export_midi.py, encode.sh | The score picture, the MIDI export, the mp4/mp3/m4a |
| reference/ | What the render, mix and checks print for the current version, to compare against |

## Good places to start changing it

- The tunes: `PA`, `QA`, `PV`, `QV`, `PB`, `QB` in piece.py.
- The drum patterns: the wheels and `LEVEL` in groove.py.
- The sounds: instruments.py. `SOUNDS_UP` sets how far above the written notes the glockenspiels sound.
- The balance: `FADERS` in mix.py (dB), and `LAYER_DB` and `FADER` in render.py.
- Tempo: `BPM` in render.py.

## History

The piece was first made for music boxes, and grew over twelve numbered takes, each a file importing the one before. It started here from take 12, the version John picked on Dec 27, 2026, folded into one set of files; the original take files are in the first commit. Changes are now tracked with git instead of numbered copies.

The code was written by Claude, who measured the result but cannot hear it.
