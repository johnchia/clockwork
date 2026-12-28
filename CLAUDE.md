# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

The full source of one music track, "Clockwork Tag": 112 bars at 98 BPM. Notes are written as text and numpy computes every sample; there are no samples, plugins or MIDI input. `README.md` has a per-file table. Needs Python 3 with numpy and Pillow, plus ffmpeg on the PATH.

Edit files in place and let git hold the history; don't create numbered copies ("take 13", `render2.py`). The original take-by-take files are in the first commit.

## Commands

Run from the repository root. Everything generated goes to `build/`, which is git-ignored.

```sh
sh build.sh                      # everything, including mp4/mp3/m4a in build/out/

python3 -m clockwork.render      # notes -> stems.npz (about 1 GB), bell_events.npy, bar_times.npy
python3 -m clockwork.mix         # stems -> mix.wav, prints measured levels
python3 -m clockwork.checks      # length, peak, loudness, clicks, pitches read back; optional wav path
python3 -m clockwork.picture     # score.png
python3 -m clockwork.export_midi # score.mid
python3 -m clockwork.piece       # counterpoint check of the notes against the pedal
```

- To judge an audio change, `render`, `mix` and `checks` are enough. After a change to `mix.py` alone, skip `render`.
- Never run `render` and `mix` at the same time: the mix needs about 8 GB of memory, and it reads what the render writes.
- There is no test suite or linter. The regression check is comparing step output with `reference/*.log`; update those logs when a change to the sound is intended. The build is deterministic, so for a pure refactor `mix.wav`, `score.mid` and `score.png` should be byte-identical before and after.
- The result can't be auditioned from here, so report what was measured and leave judgements of sound to the user.

## Architecture

`piece.py` (notes) and `groove.py` (drum patterns) -> `render.py` (plays them on `instruments.py`, one stereo stem per part) -> `mix.py` (levels, room, wav) -> `checks.py`, `encode.sh`. `picture.py` and `export_midi.py` import the notes, patterns and faders directly, so they need no rendered audio.

**Notes interface.** `piece.py` exposes functions of a 1-based bar number that return `None` when the part rests: `lead_bar` (red glockenspiel, lower octave), `follow_bar` (blue glockenspiel, upper octave, solos only), `chord_bar`, `pedal_bar`, and `drum_pattern` (a key into `groove.LEVEL`, or 0). Tunes are written at the blue part's pitch. The glockenspiels sound `instruments.SOUNDS_UP` semitones above the written notes; `render.py` and `export_midi.py` add it, while the score picture and counterpoint check use written pitch. Drum events are placed in sixteenths from the start of bar 1; `render.tg` turns those into seconds.

**Levels are set in several places that interact:**
- `LAYER_DB` (render) balances lead, follow and comb chords against each other; `FADER` (render) moves parts over time by bar.
- `FADERS` (mix) then normalises each *group* to a target peak. Lead, follow and chords are one group, `bells`, so raising all three in `LAYER_DB` changes nothing, and boosting one lowers the others. An instrument's own output level is mostly normalised away; its peak-to-loudness ratio is not.
- Glockenspiel bars are also levelled per pitch by the A-weighted loudness of the first quarter second of a middling stroke (`bell_level`). Harder strokes and different `take`s keep their natural differences.
- Kick, snare and hats go through a shared saturation bus, and the whole mix is trimmed to a -1.5 dBFS peak. A louder drum peak therefore pulls everything else down.

**The room** (`room.py`) adds reflections computed from each instrument's position in `PLACES`, plus one shared tail; the direct sound is untouched, so moving an instrument changes its depth but not its fader level. Strong early reflections make some pitches of the bells louder than others, so check the level of the tune note by note after changing them.

**Randomness is seeded but sequential.** `instruments.rng` supplies the bar tuning and then the timing and level jitter in `render.py`, so an extra draw, note or hit shifts the jitter of everything after it. Give new randomness inside an instrument its own generator, so that comparisons show only the intended change. The drums do this: each hit gets a generator seeded by its index, so adding a hit changes the colour, not the timing, of the hits after it.

**Places that don't follow automatically:** the section names and bar ranges in `mix.py`'s report and the labels in `picture.py` are hard-coded. A new drum voice needs an entry in `render_drums` and in `GMD` in `export_midi.py`. `checks.py` reads the first 49 lead notes assuming the lead plays alone.
