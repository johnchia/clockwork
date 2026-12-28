# Clockwork Tag (deep house)

A deep house relative of Clockwork Tag, at 120 BPM: a hook on a Rhodes, a glockenspiel that answers it, chord stabs, bass and drums, with an organ in the breakdown. It lives on the `deep-house` branch; the original piece is on `master`. There is no MIDI, no samples and no synth plugin in the chain: the notes are written as text, and Python computes every sound sample by sample.

`sh build.sh` rebuilds the track from nothing into `build/`, in well under two minutes.

## What you need

- Python 3 with numpy and Pillow
- ffmpeg on the PATH (used to read the loudness and to encode mp4, mp3 and m4a)
- about 8 GB of free memory: the mix holds every part in memory at once

Only tried on Linux. The score picture uses the Inter font if it is installed and Pillow's built-in font otherwise.

## Where things live

| File | What it holds |
| --- | --- |
| clockwork/piece.py | The notes: the hook, the song, chords, bass, and who plays in which bar |
| clockwork/notation.py | The text notation (`d5-` is an eighth note on D5; each `-` adds a sixteenth; `r` is a rest) and the counterpoint checker |
| clockwork/groove.py | The drum patterns, and how much of the kit plays at each level |
| clockwork/instruments.py | The sound of each instrument: glockenspiel, organ, Rhodes, chord stabs, bass, drums |
| clockwork/render.py | Plays the notes on the instruments, one sound file per part; tempo, shuffle, fader and filter moves, and the dip on each kick |
| clockwork/mix.py | The mixing desk: `FADERS` are the levels, `ECHO` the echo, `WET` the amount of room |
| clockwork/room.py | The room: where each instrument stands (`PLACES`), its reflections, and the shared tail |
| clockwork/dsp.py | Filters, envelopes, loudness |
| clockwork/checks.py | Checks run on the finished file |
| clockwork/picture.py, export_midi.py, encode.sh | The score picture, the MIDI export, the mp4/mp3/m4a |
| reference/ | What the render, mix and checks print for the current version, to compare against |

## Good places to start changing it

- The tunes: `HOOK`, `SONG` and their `_ANSWER`s in piece.py. The layout is the functions below them.
- The drum patterns: `LEVEL` and the wheels in groove.py.
- The sounds: instruments.py. `SOUNDS_UP` sets how far above the written notes the glockenspiels sound.
- The balance: `FADERS` in mix.py (dB), and `LAYER_DB` and `FADER` in render.py.
- Tempo and shuffle: `BPM` and `SWING` in render.py.

## History

This version began as a remix of the glockenspiel piece on `master`. The groove, bass and chords came first; the original tune was too busy for them, so it got new tunes. About the original: The piece was first made for music boxes, and grew over twelve numbered takes, each a file importing the one before. It started here from take 12, the version John picked on Dec 27, 2026, folded into one set of files; the original take files are in the first commit. Changes are now tracked with git instead of numbered copies.

The code was written by Claude, who measured the result but cannot hear it.
