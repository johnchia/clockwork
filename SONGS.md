# Writing a song file

A song file is the source of a track. Copy one from `songs/`, or start from the small one below, and build it with `sh build.sh songs/my-song.song`.
To check a file without rendering it, which takes a second or two, run `python3 -m clockwork.song songs/my-song.song`. If something is wrong, it names the line.

```
title    First Try
bars     8
tempo    112
swing    55

[chords]
Am7 = g3 c4 e4
F   = a3 c4 f4

[progression round]
Am7 F

[tune melody]
a4- c5- | e5--- | r- d5- | c5---
a4- c5- | f5--- | e5- c5- | a4---

[tune low]
a1--- | r--- | a1- r- | g1-- g1
f1--- | r--- | f1- r- | g1---

[drums beat]
kick  = 0 8 10:.6 @.9
snare = 4 12 @.8
hat   = 0:.6 2 4:.6 6 8:.6 10 12:.6 14 @.5

[layout]
rhodes  3-8 melody
organ   5-8 round
bass    1-8 low
drums   1-7 beat

[ending]
rhodes  step .04 notes a3 c4 e4 g4

[levels]
rhodes -8   organ -14   bass -6
kick -3     snare -9    hat -12
```

Each section starts with its name in square brackets. Their order is free, except that something must be defined above the line that uses it; `[layout]` and `[ending]` can stand anywhere. Everything after a `#` that follows a space is a comment. Bars count from 1. Levels are in dB: -6 is about half the height, 0 is unchanged.

## The top of the file

| Line | Meaning | If left out |
|---|---|---|
| `title` | On the picture, in the MIDI file and in the file names | the file's name |
| `about` | A sentence under the title on the picture | none |
| `bars` | Length of the song | required |
| `tempo` | Beats per minute | 120 |
| `swing` | Where the second of each pair of sixteenths falls: 50 is straight, 67 a full shuffle | 50 |
| `lead-in` | Seconds of silence first | 0.3 |
| `tail` | Seconds left to ring after the last bar | 6 |
| `slow-down 2.5 2.6` | By the end of the last bar everything takes 2.5 times as long, and 2.6 times after it | steady |

## Notes

- **`[tune name]`**: one bar per line, and every bar must fill 16 sixteenths. A note is a letter, an optional `#` or `b`, and an octave: `f#4`. That is a sixteenth, and each `-` adds one more: `f#4-` is an eighth, `f#4---` a quarter. `f#4*14` is fourteen sixteenths. `r` is a rest. `|` is only for the eye. A line saying `silent` leaves the bar out.
- **`[chords]`**: `name = notes`.
- **`[progression name]`**: chord names, one bar each. `Am7*2` lasts two bars.
- **`[rhythm name]`**: when the chord stabs play, as `step:length` (steps are sixteenths, from 0). `/` starts the next bar. `@ .7` at the end plays them softer.

## Drums

- **`[drums name]`**: one level of the kit, a line per voice: `kick = 0 4 8 12 @.9`. Steps run from 0 to 15, and 2.5 is halfway to step 3. `7:.6` is a softer hit, `/` starts the next bar, `-` is an empty bar, and `@` scales the whole line. The voices are `kick snare clap hat open crash swell knock`, the hand drums `drum-low drum-high drum-slap`, `shaker`, and for a big kit `tom-high tom-mid tom-low ride`.
- **`[hits]`**: patterns with a name, to use in several levels: `ghosts = 3 15 / 7 9`. A second line with the same name carries on from the first.
- Patterns go round from bar 1 of the song. Give them different lengths (3 bars, 5 bars) and they take a long time to repeat together.
- **`[drums fill]`**: added in the bars that `fills` names in the layout.

After the steps, a line can also say:

| Word | Meaning |
|---|---|
| `clap + snare*.4 = ...` | Two voices together, the second at 0.4 of the strength |
| `fill<8` | In a fill bar, stop before step 8 |
| `first 3` | Only the first three steps of each bar |
| `avoid snares` | Leave out steps that the pattern `snares` has |
| `flat` | Ignore the pattern's own strengths |
| `bars 40 68` | Only in these bars; must come last |

## Who plays when

**`[layout]`** gives each part its bars: `rhodes 25-56 hook, 65-72 song`. A tune goes round until its bars run out. `from 5` starts it at its fifth bar. A part can have several lines.

| Part | Plays |
|---|---|
| `glock1`, `glock2` | A tune, sounding an octave above what is written |
| `rhodes`, `kalimba`, `flute`, `bass`, `pedal` | A tune |
| `guitar1`, `guitar2`, `guitar3` | A tune on electric guitar: left, right, and one played twice for both sides |
| `feedback` | A tune of long notes that swell out of nothing |
| `organ` | A progression, held for a bar at a time |
| `pad`, `strings` | A progression, held for as long as the chord stays the same, swelling in and out |
| `air` | Distant wind: `air 1-16 on` |
| `glock-chords` | A progression, struck twice a bar on the glockenspiel |
| `stabs`, `rhodes-chords`, `guitar-wall` | A progression and a rhythm: `17-24 round/busy` |
| `drums` | A drum level |
| `harmony` | A progression that is not heard: the picture names its chords, and the tunes are checked against it |
| `fills` | `every 8`, or bar numbers |
| `crash`, `swell` | Bar numbers, and `@.7` for strength. A swell is a cymbal played backwards that arrives on the first beat |

**`[ending]`** is a last chord after the final bar: a part, its settings, then `notes`. `start` is seconds to wait, `step` seconds between notes, `widen` makes each gap larger than the last, `hard` is how hard it is struck (0 to 1). `level` (dB) is for the glockenspiels; `gain` (a multiplier) and `length` (seconds) are for the Rhodes and bass.

**`[sections]`** names stretches of bars for the picture and the mix report. The one ending in `*` is where levels are read.

## Sound

| Section | Example | Meaning |
|---|---|---|
| `[levels]` | `glock -15   bass -5` | The loudest moment of each part. Every part that plays needs one: `glock organ pedal bass rhodes stabs kalimba flute pad air`, and for the drums `kick snare clap hat open cymbal knock hands shaker`. `rhodes` covers its tune and its chords; `hands` covers the three hand drums. For a band, also `guitar1 guitar2 guitar3 guitar-wall feedback strings toms ride` |
| `[moves]` | `organ 57 -8, 60 -2` | Fader moves: dB at each bar, with a straight line between. Works on every part but the drums |
| `[filter]` | `organ hz 57 500, 72 2200` | How bright the organ, stabs, pad or strings are at each bar. `octaves` instead of `hz` counts octaves above 100 Hz |
| `[amp]` | `guitar1 1 4, 89 4, 112 16` | How hard a guitar is driven at each bar, in dB: 0 is clean, 15 breaks up, 30 roars |
| `[pump]` | `bass 7 .2` | Dips by 7 dB on each kick and is back after 0.2 seconds. For `bass stabs organ rhodes pad kalimba flute` |
| `[echo]` | `glock1 -7` | How much goes to the echo, which repeats every three sixteenths |
| `[reverb]` | `seconds 5.5`, `pad -14` | A long, soft space, besides the small room every part stands in, and how much of each part goes to it. `echo` sends the echo there too |
| `[parts]` | `rhodes transpose -12` | In semitones, for any part that plays a tune |
| | `glock1 tuning 3` | In cents, for `glock1`, `glock2` and `organ` |
| | `kick sound deep` | `deep`, `soft`, `round` (low, with no click) or `live` (a big kit). `snare sound live` and `crash sound live` go with it; `crash sound wash` is a large crash that swells after the hit, and `wash-small` a smaller, more metallic one |
| | `bass sound warm` | `warm`, `sine` for a nearly pure tone, or `picked` for a bass guitar |
| | `guitar-wall sound overdrive` | The amp, for any guitar: `lead` (smooth and singing), `overdrive` or `fuzz` |
| | `air sound hum` | `wind`, or `hum` for amps left on |
| | `guitar3 tremolo 2` | Fast picking, this many strokes to a sixteenth |
| | `drums timing 5` | How far hits stray from the beat, in milliseconds |
| | `hat pan .2` | -1 is left, 1 is right |
| | `drums loose .06` | How much the strength of the hits varies |
| | `drums quietest .03` | The softest a hit may get |
| `[mix]` | `drive .566  room 0` | Saturation on the drums, and dB of room for everything |
| `[picture]` | `41 THE HOOK` | Draw eight bars from bar 41, with this heading |

Both glockenspiels and the struck chords share the level `glock`, so making one passage louder with `[moves]` lowers the rest of them. The finished mix is turned up or down so its highest peak is at -1.5 dB.

The sound of the instruments is not in the song file: that is `clockwork/instruments.py`, shared by every song.
