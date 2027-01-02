# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Music as text. Each `songs/*.song` file is the whole source of one track (notes, drums, layout, mix) and `clockwork/` is the engine they share: numpy computes every sample; there are no samples, plugins or MIDI input. `SONGS.md` documents the format; `README.md` has a per-file table. The songs here are six examples, which are also the engine's tests; all of the band's songs are in the private repo `half-measured`, kept next to this folder. Songs named below that are not in `songs/` are there, and in commit 9132445 here. Needs Python 3 with numpy and Pillow, plus ffmpeg on the PATH.

Edit files in place and let git hold the history; don't create numbered copies ("take 13", `render2.py`). The original take-by-take files are in the first commit.

## Commands

Run from the repository root. Every step takes the song file as its argument. Working files go to `build/<song name>/` and finished audio to `build/out/`; `build/` is git-ignored.

```sh
sh build.sh songs/clocks.song                          # everything, including mp4/mp3/m4a; without an argument, every song

python3 -m clockwork.song songs/clocks.song            # only reads the file: errors with line numbers, long notes that clash with their chord (should be 0), and every pair of tunes against each other
python3 -m clockwork.render songs/clocks.song          # notes -> stems.npz (about 1 GB), bell_events.npy, bar_times.npy
python3 -m clockwork.mix songs/clocks.song             # stems -> mix.wav, prints measured levels
python3 -m clockwork.heard songs/clocks.song           # which parts can be heard in each section; needs the mix
python3 -m clockwork.checks songs/clocks.song          # length, peak, loudness, clicks, pitches read back; optional wav path after the song
python3 -m clockwork.picture songs/clocks.song         # score.png
python3 -m clockwork.export_midi songs/clocks.song     # score.mid

sh check.sh save                                       # regression check, on any machine: builds every song (or those named) and notes a fingerprint of each file in build/fingerprints.txt; run it with the old version checked out
sh check.sh compare                                    # the same with the new version checked out, and says what has changed; also compares the reports with reference/
```

- To judge an audio change, `render`, `mix`, `heard` and `checks` are enough. After a change to `[levels]`, `[echo]`, `[mix]`, `mix.py` or `room.py` alone, skip `render`.
- Never run `render` and `mix` of the same song at the same time: the mix reads what the render writes. Every song builds on a machine with 8 GB. Each step looks at the free memory (and at any memory limit set on it, such as systemd's `MemoryMax`) when it starts and then uses more than half of it if that makes it quicker (`crew` in `dsp.py`, `NEEDS` in `render.py`), so two steps started together can take too much: give each a share with `CLOCKWORK_MEMORY` (in GB). A stereo part of `half-heard` is 0.4 GB as float64, so read parts one at a time, change big arrays in place, and measure a new instrument for `NEEDS`. The bowed guitar waits until the others are done (`play_all`) and then uses several processes of its own. `render` plays each part (`job_list`) in a process of its own, and only those that changed (see **Kept parts**).
- There is no test suite or linter. The regression check is comparing step output with `reference/<song name>/*.log`; update those logs when a change to the sound is intended. The build is deterministic, so for a pure refactor every song's `mix.wav`, `score.mid` and `score.png` should be byte-identical before and after.
- An engine change affects every song. For everyday changes the six here are enough. They do not use the choir, the bowed guitar, the guitar wall, the big kit, the hidden tune, the chord stabs, the organ or the second glockenspiel, so before a release, or after touching any of those, check the songs in `half-measured` too: `sh check.sh compare ../half-measured/songs/*.song` (save first, with the old version). Without that repo, take them from this one: `git worktree add ../fourteen 9132445` and use `../fourteen/songs/`. A song that changes here changes there first; the copy here follows. A new sound or behaviour that only one track wants should be a setting in the song file whose default leaves the others alone.
- The result can't be auditioned from here, so report what was measured and leave judgements of sound to the user.

## Architecture

`song.py` parses the file named on the command line (or in `$SONG`) **at import**, into the object `SONG`; every other module imports that, so one process handles one song. Then `groove.py` (drum hits) -> `render.py` (plays the notes on `instruments/`, one file per family of sounds, one stereo stem per part) -> `mix.py` (levels, echo, room, wav) -> `checks.py`, `encode.sh`. `picture.py` and `export_midi.py` use `SONG` and `render.py`'s clock and faders directly, so they need no rendered audio.

**What plays in bar b** (counted from 1) comes from `SONG.line(part, b)`, `.chord(part, b)`, `.stabs(b)` and `.drum_level(b)`; they return `None` when the part rests. `SONG.chord_names(b)` gives the harmony, which can change inside a bar; chords that sound cannot. The glockenspiel sounds `bells.SOUNDS_UP` above the pitch in the file; `render.py`, `picture.py`, `export_midi.py` and `checks.py` each add it.

**Names differ inside the engine.** In song files: `glock1`, `glock2`, `glock-chords`, `rhodes`, `hat`, `open`, `knock`. As stems (the mix and audibility reports use the song files' names, the render report the stems'): `lead`, `follow`, `chords`, `keys`, `hats`, `openhat`, `far`. `rhodes-chords` is mixed into `keys`, and the three hand drums into `hands`. The maps are `PART` in `render.py` and `STEM` in `mix.py`; drum voices are translated by `Song.voice`.

**Time.** A bar has `SONG.bar` sixteenths: 16, unless the file says `beats`; never count on 16. Positions are sixteenths; `render.tg` and `render.tt` turn them into seconds and apply the swing (`shuffle`) and the slow-down to everything. A tune with notes only on even sixteenths is not affected by the swing. `[time]` (tempo changes and pauses) goes into the same clock, `T16`. A note held over a barline is kept in the bar where it starts, longer than the bar; the bars it runs through begin with a rest, and `SONG.held` says what is still sounding there.

**Kept parts** (`kept.py`). `render.py` stores each job's stems in `build/<song name>/kept/` and reuses them. What a job depends on is not listed anywhere: it sees `SONG` through `kept.Watched`, which records every question and the answer, and the stems are reused if all the answers are still the same. What does not go through `SONG` is in `BASIS`: the clock, the events it is given, the numpy version, and the source of `render.py`, `dsp.py`, `guitars.py` and the job's files in `FAMILY`. So a job must read the song through `SONG` inside its render function, not from a module global set at import, and a new instrument file has to be in `FAMILY`. To play everything again, delete `kept/`.

**Threads.** `dsp.at_once` runs independent pieces of work side by side and returns them in order. Add the results up in that order and draw random numbers before it, so the output stays the same to the last bit.

**`after`, `up` and `down`** in the layout are done when the file is read: `Song.shifted` writes the moved tune out as a new one, so nothing after `song.py` knows about them.

**Levels are set in several places that interact:**
- `[moves]` moves parts over time by bar; `LAYER_DB` (render) balances the glockenspiel layers.
- `[levels]` (mix) then normalises each *group* to a target peak over the whole track. All glockenspiel layers are one group, so making one passage louder lowers the others.
- Glockenspiel bars are also levelled per pitch by the A-weighted loudness of the first quarter second of a middling stroke (`bell_level`). Harder strokes and different `take`s keep their natural differences.
- The drums go through a shared saturation bus, and the whole mix is trimmed to a -1.5 dBFS peak. A louder drum peak therefore pulls everything else down.

With `[levels loudness]`, meant for new songs, none of that sharing applies: `render.py` ignores `[moves]`, and `mix.py` measures each part's loudness, sets its level and then moves the fader (`level`, `moved`), so a move affects only its own bars. Understory uses the older kind, and so do Clockwork Tag, Deep House and Load-Bearing.

**The desk** (`mix.py`): `on_desk` applies a part's fader and filter, `tape` the filter and wobble of the whole mix. `heard.py` subtracts each part from the finished mix, so anything new that changes the sound after the stems has to go through one of these two, or the report goes wrong. `organ`, `stabs`, `pad` and `strings` have their filter in `render.py` instead.

**What can be heard** (`heard.py`) is a masking estimate whose limits were set from the user's verdicts on Load-Bearing. When the user says a part is lost or too loud, compare that with the report and record the verdict in the comment at the top of the file.

**The room** (`room.py`) adds reflections computed from each instrument's position in `PLACES`, plus one shared tail; the direct sound is untouched, so moving an instrument changes its depth but not its fader level. Strong early reflections make some pitches of the bells louder than others, so check the level of the tune note by note after changing them. `room.long_tail` is a separate, optional reverb that only the parts in a song's `[reverb]` go to.

**The piano** has two parts, `piano` and `piano-left`, on one stem. A chord goes through the engine as its highest note, so everything that reads `SONG.line` keeps working; `SONG.hand(part, b)` gives the notes below it and the crushed notes before it. `render_piano` collects both hands before playing, because a key struck again stops its own earlier note and the pedal (`[sustain]`) holds keys past their length. `piano_note` returns only the force of the strings on the bridge, in mono; `render_piano` sums all notes by bridge zone and `piano_body` turns the sum into sound (the soundboard, and the open strings while the pedal is down), so a note on its own has to go through `piano_body` to sound like a piano.

**Bowed strings** (`instruments/bowed.py`) are simulated step by step: `stroke` describes one movement of the bow, `strokes` plays many at once and repeats any that are slow to catch or slip into the octave (`whistles`), and `body` turns the sum into sound. `render_bowed` gathers slurred notes into strokes (`bow_strokes`), and each player of a part gets their own. Slurs, trills and hard pulls come from `SONG.bowing`, kept apart from `SONG.hand`; a chord in a bowed tune is broken into sixteenths (`broken`). A note that swells has a `Swell` (`notation.py`) for its strength: an ordinary number, the average, that also carries the way through the note, so code that knows nothing of swells still works, but arithmetic on it returns a plain number and loses the way. All string logic counts from the violin's pitches; `LOWER` shifts the others. A whole string orchestra takes a few minutes to render, one process per part.

**The solo cello** (`sound solo`; `render_solo`, `bowed.line`) is one simulation for a whole phrase, in which the bow turns round instead of starting again. `cut` splits it at turns of the bow into overlapping pieces, only so that they can be played side by side. Its tone is the `tone` table of `BODY['solo-cello']`, fitted to a recording. What made it convincing to the user was the unbroken line and 5 to 10 dB less between 1 and 4 kHz. Three faults the user heard later, and what they were: a crackle on b3, from a deep hole in the body near one of its overtones (`holes`); hoarseness, from too uneven a grip, which throws single slips off the beat (`rosin` in `line`, now the setting `hoarse`); and a rumble on high notes, from bow noise below the pitch (`above`). When a sound seems rough on some notes only, play a scale and measure each note.

**Singers** (`instruments/voice.py`): `sing` plays one phrase in one breath, from tables measured on real singers (`TONE`, `AIR`). `MEND` takes out what was still off when the result was measured the same way, so measure again after changing `MOUTH` or `SLOPE`. Syllables come from `SONG.syllables`, which `[words]` fills in. The hum (`mm`, the shapes `M` in the throat and `N` in the nose) is an estimate, not measured; `BUZZ` sets how bright each is. The lead singer (`solo`) has a good deal that the choir does without, and each came from something the user heard: too few overtones at 2 to 4 kHz (a child, or a computer), a 3rd overtone too strong (a square wave), overtones that all moved together in the vibrato (`GRAIN`; real ones swell and fade one by one), any single overtone that flares for a twentieth of a second between two sounds (a blip or a warble), a hiss on the v (a scratch), and quick random movement of the overtones (gargling, or singing into a fan: left out). After a change here, look at every overtone over time through the joins and the held notes; the level of the whole shows none of it. The **bowed guitar** (`render_bowed_guitar`) uses the cello's `stroke`, heard by a pickup and sent through `amp`.

**The singer needs notes of her own.** In Half-Heard a listener found the voice more synthetic wherever violins played her notes in the same octave: the overtones of the two melt into one sound. Give the other parts their own notes, mostly below hers. Violins far above her bit, having most of their sound above 2 kHz, until a `[filter]` took that off. `heard.py` measures loudness and shows none of this.

**The hidden tune** (`render_hidden`, `instruments/cloud.py`): every strike of the chord starts with the same phases, so an unchanged chord is the same to the last bit. With phases that ran on, close notes made false accents of up to 4 dB, heard as extra notes. Several voices a few cents apart had the same kind of effect, so each note is one steady tone. How far a tune note stands above its surroundings in dB did not predict whether the user heard it.

**The flute** (`instruments/flute.py`, `render_flute`) plays a whole breath at a time, not note by note; a rest of a tenth of a second ends one. Colour and breath noise come from tables by pitch and by how hard it is blown, and `[moves]` changes the colour too. Neighbouring notes are in two voices that take turns: when one voice slid from note to note, over about 10 ms, the user heard "weird modulation while switching notes". Audible breaths between phrases fooled a listening model, but the user heard them as artificial, so there are none.

**Chords under a tune need their root.** In Understory the pad once played G and D minor without their roots, which makes them E minor and F major; only a low bass note said otherwise, and the user heard wrong harmony when the flute came in. The checks for clashing notes show nothing of this.

**Guitars** (`guitars.py`, outside `instruments/`) differ from every other instrument: all the strings of one player are summed dry, and then the whole part goes through one amp, because distortion has to act on the notes together. So `[moves]` applies after the amp and `[amp]` before it.

**The bass guitar** (`sound fingered`, `instruments/bass.py`): `fingered_bass` is one string as its pickup hears it, with the tone knob worked out as the circuit it is (`knob`); `clean_amp` or `bass_amp` then takes the whole part. The older basses sounded like a game console to the user, the more so the higher they played, because every note kept one colour; real overtones start strong and collapse within a third of a second. Without pickup and amp it sounded like bare strings recorded close by. The valve amp is a guess, with a boom at 80 Hz and a hole at 400 Hz.

**The tight snare** (`tight_snare` in `bigkit.py`): a letter in the pattern becomes a `Stroke` (`notation.py`), a number like `Swell` that also knows how it is played; `groove.hands` gives each stroke a hand and a spot on the skin, and the spot decides which tones sound (`moved`). The user heard the fault twice: one kind of stroke only, and then centre hits that were all alike, which made a run sound like one sample getting louder.

**Acoustic guitars** (`ACOUSTIC` in `guitars.py`: `sound nylon`, `sound steel`) go through a wooden box instead of the amp. `nylon-soft` is `nylon` with a slower finger. `steel` was fitted to a recording by playing the same notes at the player's times and comparing overtones, decay and tone. **Touch** (`fingers`, `astray`) is how hard and when each note is plucked, guessed from its place in the bar. The user found it made more difference than the tone of the guitar: without it the same nylon guitar "sounds machine like". Most of it is contrast: the notes between tune and bass are 5 to 7 dB softer. Against strengths already written by hand (a parked piece for guitar and flute) the guesses, together with the drift in time, came out slightly worse, so touch is for parts with no strengths of their own. The user also heard "a machine" in a picked part whose strengths were written but nearly even: the real player varied by 3.4 dB at the same place from bar to bar, that part by 0.5. In Wayfaring Stranger it is about 2 dB, with several picking orders and a tempo that breathes inside the phrase.

**Randomness is seeded but sequential.** `rng` in `instruments/bells.py` supplies the bar tuning and then the timing and level jitter of the bells in `render.py`, and `drum_events` draws one number per hit in the order of the lines in `[drums]`. So an extra note or hit, or reordered drum lines, shifts the jitter of everything after it. Give new randomness inside an instrument its own generator, so that comparisons show only the intended change.

**Places that don't follow automatically:** a new drum voice needs an entry in `VOICES`, `LEVELS` and `Song.voice` in `song.py`, in `render_drums`, in `KIT` and `STEM` in `mix.py`, in `GMD` in `export_midi.py` and in `room.PLACES`. A new part needs `PARTS` and `LEVELS` in `song.py`, a render function, `STEM`, `PLACES`, a row in `picture.py` and a track in `export_midi.py`. Document new settings in `SONGS.md`.

There is no limiter, by the user's choice.
