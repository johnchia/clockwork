# Clockwork

Clockwork turns text into music. A bow grips a string and lets it slip; a felt hammer strikes a piano string, which shakes a wooden soundboard. The strings and the piano are simulated from how they work, and the other instruments are modelled more simply or shaped by measurement and by ear. There are no samples and no plugins.

Each piece is a text file in `songs/` with its notes, drums, layout and mix, so a person or an AI agent can write one, change a line and hear the difference.

**Listen:** the finished tracks are in the [releases](https://github.com/johnchia/clockwork/releases/latest). They are by [Half-Measured](https://www.youtube.com/@half-measured), the band that plays on this engine. The six songs here are examples, and the engine is tested on them. The band's first fourteen are all in [an earlier version](https://github.com/johnchia/clockwork/tree/913244583077a72839142f85f5cc024451481fdd/songs) of this repo.

| Song file | Track |
| --- | --- |
| songs/clocks.song | Where the Clocks Agree: one tune at five speeds that meet on one note; Rhodes, flute, guitar, kalimba and strings, about 60 BPM |
| songs/lights.song | While the Lights Are Out: jazz for piano and drums, one tune as a waltz, as swing, as a stomp and at full tilt |
| songs/rv522-2.song | The slow movement of Vivaldi's Concerto in A minor for two violins, RV 522, for bowed strings and organ, read from the first edition |
| songs/as-far-as-the-corner.song | As Far as the Corner: a cello answers questions and hears nothing back, until a voice finishes its tune |
| songs/wayfaring-stranger.song | Wayfaring Stranger: the old song, arranged for nylon guitar and flute |
| songs/understory.song | Understory: organic house for kalimba, hand drums and flute, 116 BPM |

`sh build.sh songs/clocks.song` builds one track in one to five minutes, depending on its length; `sh build.sh` builds them all. The finished mp4, mp3 and m4a go to `build/out/`; the mix, score picture and MIDI file go to `build/<song file's name>/`. `PYTHON=/path/to/python3 sh build.sh ...` uses another Python than the first one on the PATH.

To write a new one, see [SONGS.md](SONGS.md). It describes the format and has a small song to start from.

## How the sounds are made

| | Instruments |
| --- | --- |
| Simulated from the mechanism | Violin, viola, cello and bowed guitar: the bow gripping and slipping on the string. Grand piano: hammer, strings and soundboard |
| Built on physical principles, but simplified | Glockenspiel, kalimba, electric guitars and their amps, acoustic guitars, Rhodes, flute, the singing voice, the first reflections of the room |
| Shaped to sound right | Cymbals, most of the drums, organ, pads |

Some were set from measurements of recordings: the voice, the crashes and rides, the bodies of the violin and the cello, the steel-string guitar, the flute and the piano. None of that audio is in here.

## What you need

- Python 3 with numpy and Pillow
- ffmpeg on the PATH (used to read the loudness and to encode mp4, mp3 and m4a)
- 8 GB of memory. With more it does more at the same time

Only tried on Linux. The score picture uses the Inter font if it is installed and Pillow's built-in font otherwise.

## Where things live

| File | What it holds |
| --- | --- |
| songs/ | Six songs, as examples and tests |
| SONGS.md | How to write a song file |
| FUTURE.md | Ideas that nobody has started yet |
| clockwork/song.py | Reads a song file, and says which line is wrong if one is |
| clockwork/notation.py | The text notation for notes, and a counterpoint checker that nothing uses at the moment |
| clockwork/groove.py | Turns the drum patterns into hits |
| clockwork/instruments/ | The sound of each instrument, one file per family: glockenspiel, organ, Rhodes, chord stabs, bass, drums, kalimba, pad, flute, hand drums, shaker, air, grand piano, jazz kit, violin, viola and cello |
| clockwork/guitars.py | Electric guitar strings and the amps they go through, acoustic guitars, and a guitarist's touch |
| clockwork/render.py | Plays the notes on the instruments, one sound file per part |
| clockwork/kept.py | Keeps each part's sound between builds, so that only what changed is played again |
| clockwork/mix.py | The mixing desk: levels, echo, long reverb, drum saturation and room |
| clockwork/room.py | The room: where each instrument stands (`PLACES`), its reflections, and the shared tail |
| clockwork/dsp.py | Filters, envelopes, loudness |
| clockwork/checks.py | Checks run on the finished file |
| clockwork/picture.py, export_midi.py, encode.sh | The score picture, the MIDI export, the mp4/mp3/m4a |
| reference/ | What the render, mix and checks print for each track, to compare against |

## History

The first piece, [Clockwork Tag](https://github.com/johnchia/clockwork/blob/913244583077a72839142f85f5cc024451481fdd/songs/clockwork-tag.song), was made for music boxes, and grew over twelve numbered takes, each a file importing the one before. It started here from take 12, the version John picked on Dec 27, 2026, folded into one set of files; the original take files are in the first commit. Changes are now tracked with git instead of numbered copies.

The deep house version began as a remix of it. The groove, bass and chords came first; the original tune was too busy for them, so it got new tunes. The two versions lived on separate branches until the notes moved out of the Python code and into song files. On Dec 31, 2026 the songs moved to a repo of the band's own, which is private; the first fourteen are still in the history here.

The code was written by Claude, who measured the result but cannot hear it.

## License

- The engine and its documentation, which is everything outside `songs/`, are under the [MIT License](LICENSE).
- The tracks in `songs/`, and the audio, pictures and MIDI files made from them, are © 2026 John Chia under [CC BY 4.0](songs/LICENSE): share and remix them, even commercially, but give credit. The tune of Wayfaring Stranger is traditional and belongs to nobody; the license covers the arrangement.
- Songs you write with the engine are yours.

## Thanks

The singing voice was set from measurements of [VocalSet](https://zenodo.org/records/1442513) (Wilkins, Seetharaman, Wahl and Pardo, 2018, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)): how strong the overtones and the breath are on each vowel, and how the singers slide between notes and use vibrato. None of its audio is here, and the voice is no one singer's.

How far the drums stray from the beat in Half-Heard was measured on the [Groove MIDI Dataset](https://magenta.tensorflow.org/datasets/groove) (Gillick, Roberts, Engel, Eck and Bamman, 2019, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The snare and toms of the `big` kit were set from measurements of Big Rusty Drums (Karoryfer Samples, CC0). So were the strokes of the `tight` snare, and the `fingered` bass from two bass guitars, Growlybass and Fashionbass (also Karoryfer Samples, CC0). Where its pickups sit comes from a [table of pickup positions](https://agschaid.github.io/pickup-position-db) kept by bass players, and the values of their coils from [Helmuth Lemme](https://www.gitec-forum-eng.de/wp-content/uploads/2021/05/Pickup_Measuring_Technique.pdf). None of their notes or audio is here.

The flute's overtones and breath were measured on [TinySOL](https://zenodo.org/records/3685367) (Cella, Ghisi, Lostanlen, Lévy, Fineberg and Maresz, 2020, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), on the [University of Iowa samples](https://theremin.music.uiowa.edu/MIS.html), and on solo recordings of Bach and Andersen from Wikimedia Commons. None of their audio is here.

The piano's tone, and how it fades, were set from measurements of the [Salamander Grand Piano](https://github.com/sfzinstruments/SalamanderGrandPiano) (Alexander Holm, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)), of the University of Iowa samples, and of performances in the [MAESTRO dataset](https://magenta.tensorflow.org/datasets/maestro) (Hawthorne et al., 2019, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)). What `touch hands` does to strengths and times comes from averages over 134 of those performances. None of their notes or audio is here.
