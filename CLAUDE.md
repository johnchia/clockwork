# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

The full source of a music track, "Clockwork Tag (deep house)": 144 bars at 120 BPM. This is the `deep-house` branch; `master` holds the original piece (98 BPM, different tunes, layout and drums) with the same code structure. Notes are written as text and numpy computes every sample; there are no samples, plugins or MIDI input. `README.md` has a per-file table. Needs Python 3 with numpy and Pillow, plus ffmpeg on the PATH.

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
python3 -m clockwork.piece       # lists long notes that clash with their chord (should be 0)
```

- To judge an audio change, `render`, `mix` and `checks` are enough. After a change to `mix.py` alone, skip `render`.
- Never run `render` and `mix` at the same time: the mix needs about 8 GB of memory, and it reads what the render writes.
- There is no test suite or linter. The regression check is comparing step output with `reference/*.log`; update those logs when a change to the sound is intended. The build is deterministic, so for a pure refactor `mix.wav`, `score.mid` and `score.png` should be byte-identical before and after.
- The result can't be auditioned from here, so report what was measured and leave judgements of sound to the user.

## Architecture

`piece.py` (notes) and `groove.py` (drum patterns) -> `render.py` (plays them on `instruments.py`, one stereo stem per part) -> `mix.py` (levels, room, wav) -> `checks.py`, `encode.sh`. `picture.py` and `export_midi.py` import the notes, patterns and faders directly, so they need no rendered audio.

**Notes interface.** `piece.py` exposes functions of a 1-based bar number that return `None` when the part rests: `keys_bar` (Rhodes), `lead_bar` (glockenspiel with the song), `follow_bar` (glockenspiel answers), `stab_bar`, `chord_bar` and `pedal_bar` (organ, breakdown only), `bass_bar`, and `drum_pattern` (a key into `groove.LEVEL`, or 0). The tunes are written an octave above where the Rhodes plays them (`keys_bar` lowers them) and an octave below where the glockenspiel sounds (`instruments.SOUNDS_UP`, added by `render.py`, `picture.py` and `export_midi.py`). `SECTIONS` names the bar ranges for the reports and the picture.

**Time.** Positions are sixteenths; `render.tg` and `render.tt` turn them into seconds and apply `SWING` to everything. A tune with notes only on even sixteenths is not affected by the shuffle.

**Fader and filter moves** (`FADER`, `stab_bright`, `organ_bright` in `render.py`) are written against bar numbers, so moving a section means moving them too.

**Levels are set in several places that interact:**
- `FADER` (render) moves parts over time by bar; `LAYER_DB` (render) balances the glockenspiel's song against its answers.
- `FADERS` (mix) then normalises each *group* to a target peak over the whole track. Both glockenspiel parts are one group, `bells`, so making one passage louder lowers the others.
- Bass, stabs and organ are separate groups. Bass and stabs dip on each kick (`pump`, applied in render).
- Glockenspiel bars are also levelled per pitch by the A-weighted loudness of the first quarter second of a middling stroke (`bell_level`). Harder strokes and different `take`s keep their natural differences.
- The drums go through a shared saturation bus, and the whole mix is trimmed to a -1.5 dBFS peak. A louder drum peak therefore pulls everything else down.

**The room** (`room.py`) adds reflections computed from each instrument's position in `PLACES`, plus one shared tail; the direct sound is untouched, so moving an instrument changes its depth but not its fader level. Strong early reflections make some pitches of the bells louder than others, so check the level of the tune note by note after changing them.

**Randomness is seeded but sequential.** `instruments.rng` supplies the bar tuning and then the timing and level jitter in `render.py`, so an extra draw, note or hit shifts the jitter of everything after it. Give new randomness inside an instrument its own generator, so that comparisons show only the intended change. The drums do this: each hit gets a generator seeded by its index, so adding a hit changes the colour, not the timing, of the hits after it.

**Places that don't follow automatically:** a new drum voice needs an entry in `render_drums`, in `KIT` in `mix.py` and in `GMD` in `export_midi.py`; a new stem needs a level in `FADERS` and a place in `room.PLACES`. `checks.py` reads the first 29 lead notes, assuming the glockenspiel plays them alone in the breakdown. `picture.py` shows bars 41-48 and 97-104.

There is no limiter, by the user's choice.
