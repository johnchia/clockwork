# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`clockwork-tag-take-12-code/` is the full source of one music track, "Clockwork Tag, take 12": 112 bars at 98 BPM. Notes are written as text and numpy computes every sample; there are no samples, plugins or MIDI input. Its `README.md` has a per-file table and a list of good places to start changing things.

Needs Python 3 with numpy and Pillow, plus ffmpeg on the PATH.

## Commands

Run everything from inside `clockwork-tag-take-12-code/`; scripts read and write their files in the current directory.

```sh
sh build.sh                    # everything: stems, mix, checks, score picture, MIDI, mp4/mp3/m4a in out/

python3 synth12.py             # notes -> stems12.npz (about 1.2 GB), box_events12.npy, bar_times12.npy
python3 mix12.py               # stems -> mix12.wav, prints measured levels
python3 checks12.py [file.wav] # length, peak, loudness, clicks, pitches read back; needs the .npy files from synth12
python3 picture12.py score12.png "Clockwork Tag, take 12"
python3 export_midi.py take12.mid

python3 piece7.py              # counterpoint check of the notes; also piece2.py to piece6.py. -v on piece3/4 prints the grid
```

- After a notes or drum change, only `synth12.py`, `mix12.py` and `checks12.py` are needed to judge the audio. After a change to `mix12.py` alone, skip `synth12.py`.
- Never run `synth12.py` and `mix12.py` at the same time: the mix needs about 8 GB of memory, and it reads what the synth writes.
- There is no test suite or linter. The regression check is comparing step output with `original-logs/`. An unchanged tree matches those logs, except that newer ffmpeg versions append extra text to the `Summary:` loudness line.
- The result can't be auditioned from here, so report what was measured and leave judgements of sound to the user.

## Architecture

**Pipeline:** `piece12.py` (notes) -> `synth12.py` (one stereo stem per part) -> `mix12.py` (levels, room, wav) -> `checks12.py`, `encode.sh`. `picture12.py` and `export_midi.py` import `piece12` and `synth12` directly, so they follow note, fader and drum changes without the audio being rendered.

**Notes are a chain of takes.** `piece2` -> `piece3` -> ... -> `piece7` -> `piece12`, each importing the one before and overriding some functions. The interface that the rest of the code uses, as `Z`, is a set of functions of a 1-based bar number, which return `None` when the part rests: `lead_bar`, `follow_bar`, `chord_bar`, `pedal_bar`, `bass_bar`, and `drum_pattern` (a key into `LEVEL` in `synth12.py`, or 0).
- Overriding a function in a later file does not change what earlier modules call internally.
- What plays is decided by the last override, so check down the chain before editing. For example, `bass_bar` has returned `None` since `piece6`, and `piece12` drops the blue box wherever the red box plays.
- `piece5` swaps the octaves: `lead` (red box) is now the lower voice and `follow` (blue box) the upper.

**Two generations of code coexist.** `synth.py` and `mix.py` are take 1's scripts, kept as libraries for filters, the box body, the room, `lufs` and so on. Importing `synth.py` also runs take 1's `piece.py`, so that file must stay. `synth12.py` redefines `kick`, `snare`, `hat` and `tom`, and sets its own `BPM`, so changing those in `synth.py` has no effect on take 12.

**Levels are set in several places that interact:**
- `LAYER_DB` (synth12) balances lead, follow and comb chords against each other; `FADER` (synth12) moves parts over time by bar.
- `FADERS` (mix12) then normalises each *group* to a target peak. Lead, follow and chords are one group, `box`, so raising all three in `LAYER_DB` changes nothing, and boosting one lowers the others.
- The organ pedal is the stem `pedal` but the mix group `bass`. The `bass` and `toms` stems are silent in take 12.
- Kick, snare, hats and toms go through a shared saturation and room bus, and the whole mix is trimmed to a -1.5 dBFS peak. A louder drum peak therefore pulls everything else down.

**Randomness is seeded but sequential.** Timing and level jitter come from shared generators, so adding or removing a note or hit shifts the jitter of those after it. Small differences elsewhere in the audio after an edit are expected.

**Places that don't follow automatically:** the section names and bar ranges in `mix12.py`'s report and `picture12.py`'s labels are hard-coded. `export_midi.py` maps only `kick`, `snare`, `ch` and `far`, so any other drum voice in `drum_events()` raises a `KeyError` there. `checks12.py` reads the first 49 lead notes assuming the lead plays alone.
