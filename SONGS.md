# Writing a song file

A song file is the source of a track. Copy `songs/clocks.song`, or start from the small one below, and build it with `sh build.sh songs/my-song.song`. Take the structure from `clocks.song`, not the style: the tempo, instruments, harmony and form should come from the piece you want to write. `songs/understory.song` sets its levels the older way, plain `[levels]`, where turning one part up can turn others down. Borrow its drum patterns, but use `[levels loudness]`. There are more songs to learn from in [an earlier version](https://github.com/johnchia/clockwork/tree/913244583077a72839142f85f5cc024451481fdd/songs) of this repo.
To check a file without rendering it, which takes a second or two, run `python3 -m clockwork.song songs/my-song.song`. If something is wrong, it names the line. After a build, see [Reading the reports](#reading-the-reports).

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

[sections]
1-2  intro
3-8  tune *

[ending]
rhodes  step .04 notes a3 c4 e4 g4

[levels loudness]
rhodes -24   organ -27   bass -20
kick -20     snare -28   hat -38
```

Each section starts with its name in square brackets. Their order is free, except that something must be defined above the line that uses it; `[layout]` and `[ending]` can stand anywhere. Everything after a `#` that follows a space is a comment. Bars count from 1. Levels are in dB: -6 is about half the height, 0 is unchanged.

## The top of the file

| Line | Meaning | If left out |
|---|---|---|
| `title` | On the picture, in the MIDI file and in the file names | the file's name |
| `about` | A sentence under the title on the picture | none |
| `artist` | Who the finished audio and video files name as the artist | none |
| `bars` | Length of the song | required |
| `beats` | Quarter notes in a bar, 3 to 8: `beats 3` is a waltz, and each bar then fills 12 sixteenths. It has to stand above the tunes | 4 |
| `tempo` | Beats per minute | 120 |
| `swing` | Where the second of each pair of sixteenths falls: 50 is straight, 67 a full shuffle | 50 |
| `lead-in` | Seconds of silence first | 0.3 |
| `tail` | Seconds left to ring after the last bar | 6 |
| `slow-down 2.5 2.6` | By the end of the last bar everything takes 2.5 times as long, and 2.6 times after it. The slowing starts at the beginning of the last bar. For changes anywhere else, see [Time](#time) | steady |

## Notes

- **`[tune name]`**: one bar per line, and every bar must fill 16 sixteenths (or four for each beat, if the file says `beats`). A note is a letter, an optional `#` or `b`, and an octave: `f#4`. That is a sixteenth, and each `-` adds one more: `f#4-` is an eighth, `f#4---` a quarter. `f#4*14` is fourteen sixteenths. `r` is a rest. `|` is only for the eye: a run of dashes after it carries the note on, so `e5--- | -- d5-` holds the e for six sixteenths. A line that starts with dashes holds on the last note of the line above, across the barline: `c5*8 | d5*8` and then `---- | c5*12` holds the d for twelve sixteenths. It works within one tune, not from one tune into the next. A line saying `silent` leaves the bar out. A tune is one note at a time. Notes on the beat are played a little harder than those between; `c5---:.6` plays that note at 0.6 of its usual strength and `c5---:1.3` leans into it (above 0, at most 2; most instruments have little left above 1.3). `@.8` at the end of the line does it for the whole bar. Strength changes the tone as well as the level, which it moves only a little: 0.6 is about 4 dB softer. Shape a long crescendo with `[moves]`.
- **`[chords]`**: `name = notes`.
- **`[progression name]`**: chord names, one bar each. `Am7*2` lasts two bars. A chord that sounds cannot last less than a bar; for quicker changes, write broken chords as a tune. For `harmony`, which is not heard, chords can share a bar, each with its length in sixteenths: `G:8 C:8`. Together they have to fill it.
- **`[rhythm name]`**: when the chord stabs play, as `step:length` (steps are sixteenths, from 0). `/` starts the next bar. `@ .7` at the very end plays the whole rhythm softer; single hits have no strength of their own.

## Time

`[time]` bends the tempo for every part at once:

```
[time]
tempo  1 58, 9.5 58, 10.99 48, 11 58
pause  26 .5
```

- **`tempo`**: pairs of a bar and beats per minute, with a straight line between, so the tempo here eases down through the end of bar 10 and is back at once in bar 11. Bars can be fractions. It replaces the `tempo` at the top, which still sets the time between echoes.
- **`pause`**: before this point everything waits for that many seconds, and whatever is sounding is held. `pause 26 .5` is a breath before bar 26.
- An ease of 10 to 20 per cent into the end of a phrase is heard as breathing; much more is heard as stopping. Leave a groove with drums steady.

## Piano

`piano` and `piano-left` are two tunes on one instrument, and only they can use these:

- **A chord** is notes joined with `+`: `c4+e4+g4--:.8`. It counts as one note of the tune, so its strength and length are shared.
- **A crushed note** slips off one key onto the next just before the beat: `g#4>a4-`. Several in a row make a run or a glissando: `a4>b4>c5>d5>e5`. They take no time of their own.
- **`[sustain]`** is the right pedal: `1-8 16` holds it down in bars 1 to 8 and changes it every 16 sixteenths. Without it a note stops when its length is up, which suits fast playing. `23-26 8 ring`, for a song's last bars, leaves the pedal down at the end, so the last chord rings through the `tail` until it dies away.
- Both hands share the level, the fader, the filter and the reverb called `piano`. To balance the hands, put `@.8` at the end of the tune lines of one of them.
- `[parts]` `piano late 6` plays it that many milliseconds behind the beat.
- `[parts]` `piano touch hands` plays both parts the way two hands would, on top of the strengths in the file: loudness swells over each gesture and each phrase, a tune gets louder as it climbs, neighbouring notes differ a little, the notes stray 10 to 20 ms from the beat, and the top of a chord lands just before the rest. How much comes from 134 recorded performances. Without it a piece with even strengths sounds like a machine.
- Check the balance of the hands by ear: a low left hand easily covers the right. Close chords with the root at the bottom (`g2+d3+f3`) can carry better than single low notes, and need less strength.

Strength matters more here than on other instruments: 0.5 is soft and mellow, 1 a normal stroke, and 1.4 as hard as it goes.

For swing at a fast tempo, let a sixteenth in the file be an eighth note of the music, with `swing 62` to `66`, so a line holds two bars. Bars of three then take six sixteenths, and eight of them fill three lines. In drum patterns, steps `0 .52 1.02` are a triplet at `swing 64`.

## Strings

`violin1` to `violin4`, `viola` and `cello` are bowed, and each plays one tune. Only they can use these:

- **A slur** is notes in brackets, played in one stroke of the bow: `(e5- d5-)`. A leap of a minor third or more inside it is played by rolling the bow over to another string. It can run over barlines: leave the bracket open and close it in a later line, `(e5*8 g5*8` and then `a5*12) r*4`. A rest ends the breath of a phrase, so it cannot be inside. A bow is only so long: at a slow tempo keep a slur under about five seconds. Every note outside brackets gets a stroke to itself, down and up by turns.
- **A swell** is a strength that changes while the note sounds: `e5*16:.4>.9` grows from 0.4 to 0.9, and `:.4>1>.4` grows and dies away, with as many steps as you like, evenly spaced. The bow really moves faster and presses harder, so the note gets brighter as well as louder (clearly on a violin, hardly on a cello), where `[moves]` during one long note is only a fader. In a slur the swell of each note is followed in turn, all in the one stroke. The singers have it too. Without one, a long note opens and closes a little by itself.
- **A trill** names the note above it first: `f5~e5---` begins on f5 and shakes between the two, coming to rest on e5. `f5~d5~e5---` closes with a turn through the third note: d5, e5.
- **A chord** is joined with `+`, as on the piano: `a4+c5+e5*12`. The bow reaches two strings at the most, so it is broken into sixteenths, up from the lowest note and down again, which is what soloists did with the long chords in old concertos. A sixteenth keeps only its top note, and an eighth the lowest and the top.
- **A hard pull** is `^e4-`: it bites, and then fades as the bow slows. For short, heavy notes; on a long one it dies away.
- The rest follows from the length: notes shorter than 0.35 seconds are detached, longer ones are sustained with vibrato, and a note longer than five seconds is played with several strokes.
- `[parts]` `viola players 2` is two people on the part, each with their own hands and tuning. Two sound like a pair, four or more like a section, and every player adds to the time it takes to render.
- `[parts]` `violin1 edge -6` takes 6 dB off the hard, bright tone around 2.5 kHz that a violin has up close (for the cello, around 1 kHz). For several playing together in a room, a `[filter]` such as `violin1 hz 1 6000` takes off the very highest overtones, as distance does.

- `[parts]` `cello sound solo` is for a cello with the tune to itself. The string is never let go within a phrase, so the sound carries through every change of the bow, long notes open out and only the last one closes, and the tone is rounder. A phrase ends at a rest, so write rests where the player should breathe. It is always one player, and hard pulls are ignored. Because the line doesn't stop between notes, a sudden step in `[moves]` is heard as a jump: spread it over two bars or put it in a rest. `songs/as-far-as-the-corner.song` has it. `cello hoarse 0.5` roughens it: 0, the usual, is a clean player; 1 has a lot of rosin on the bow and scratches now and then; 2 is the most. It only works with `sound solo`.

`continuo` is a small organ for the chords over a bass line. It plays a tune in which `+` joins the notes of a chord, as on the piano, so chords can change on any beat. `pedal` can play the bass itself; with `[parts]` `pedal transpose -12` it sounds an octave below the cello, as a double bass would.

`songs/rv522-2.song`, a slow movement by Vivaldi, has slurs, trills and chords. The fast movements around it are in [an earlier version](https://github.com/johnchia/clockwork/tree/913244583077a72839142f85f5cc024451481fdd/songs).

### A bowed guitar

`bowed-guitar` and `bowed-guitar-low` are an electric guitar played with a cello bow: usually a tune and the open strings under it. They are played by the same people through the same amp, so they share one level and one fader, under the name `bowed-guitar`. Slurs work as on the violin, and a leap inside one goes to another string while the old one rings on. The notes of a chord such as `e2+b2*16` sound together. The bow creeps in, so notes shorter than a second hardly speak. `[amp]` sets how hard the amp is driven (12 is nearly clean, 24 is thick), and `[parts]` `bowed-guitar players 2` adds a second, steadier player with a cleaner amp.

## Voices

`voice` is a singer, and `choir` eight of them. They sing a tune, and `[words NAME]` gives the tune of the same name its syllables:

```
[tune song]
b4*6 e5*10
(d#5*8 b4*8)

[words song]
la u  ne
```

- **A syllable** is any of the soft consonants `m n l v w y h`, then a vowel, `a e i o u` as in Italian. `li>u` begins on one vowel and turns into another. There are no hard consonants, so think of a language of your own, not of English. `mm` is hummed, with the lips closed, and `hmm` begins with a little breath through the nose. `[parts]` `voice sound nose` puts the hum in the nose instead of the throat, with more buzz.
- Every note takes the next syllable, except that **a slurred note** carries the last vowel on. Line breaks and spaces in `[words]` don't matter; the number has to fit. A slur can run over a barline, and a long note can swell, `b4*16:.4>1>.4`, as on the [strings](#strings). Without `[words]` everything is sung on "a".
- Notes that touch are joined in one breath. Leave a rest of a quarter note or so for a breath, about every ten seconds.
- **The singer** of `voice` adds things of her own: she slides into notes and lands a little past them, and gives about two long notes in three a full vibrato and the others hardly any. The choir sings more plainly.
- **The choir** can sing chords, `e3+b3+g#4*16`, which are shared out among its singers. `[parts]` `choir players 4` changes how many there are; `voice players 2` is the singer doubled.
- Keep the `[reverb]` of a solo voice low (-13 or so). When it comes close to the level of the voice, long notes beat against their own echo, like a phaser.

`songs/as-far-as-the-corner.song` has a singer. [Half-Heard](https://github.com/johnchia/clockwork/blob/913244583077a72839142f85f5cc024451481fdd/songs/half-heard.song) has a singer, a choir and a bowed guitar.

## A hidden tune

The ear notices a note that was missing from a chord and comes back. `hidden` plays a tune that way: a chord is struck over and over, and each note of the tune is left out of it for a while before it is due. The tune is an ordinary `[tune]`, given to `hidden` in `[layout]`, and `[hidden]` says what surrounds it:

```
[hidden]
1-36    g4 bb4 c5 d5 f5 g5 bb5
gap     8
lean    2.5
louder  1 3.5, 28 3.5, 36 1
```

- **Bars and notes** are the chord, which sounds in those bars whether there is a tune or not. Every note of the tune has to be in it. Notes a half step apart make the ear hear others that aren't there, so five to seven notes of a gentle scale work best.
- `every 2` is how often the chord is struck, in sixteenths; the tune's notes have to begin on a strike. `gap 8` is how long a note stays away. `lean` is how many dB softer the strikes off the beat are.
- **The help the ear gets** is set by bar, as in `[moves]`: `louder`, how many dB a returning note is above the rest; `softer`, how much weaker the strikes without one are; `bright`, 0 to 1, how much its sound differs from the chord's; `hold`, how much it is held (1) or pulses with the chord (0).
- `[parts]` `hidden sound voices` is softer than `organ`.

**Let the listener hear the tune first**, on another instrument and at the same speed. Then it can be followed with hardly any help: `louder 1`, `bright 0`, `hold .2`. A tune nobody had heard before was not noticed at all, not even with `louder 6`; with `bright .6` and `hold 1` it sounds like an instrument that was left on. Keep other tunes out of its range while it plays. [Afterimage](https://github.com/johnchia/clockwork/blob/913244583077a72839142f85f5cc024451481fdd/songs/afterimage.song) is made of this.

## Drums

- **`[drums name]`**: one level of the kit, a line per voice: `kick = 0 4 8 12 @.9`. Steps run from 0 to 15, and 2.5 is halfway to step 3. `7:.6` is a softer hit, `/` starts the next bar, `-` is an empty bar, and `@` scales the whole line. The voices are `kick snare clap hat open crash swell knock`, the hand drums `drum-low drum-high drum-slap`, `shaker`, and for a big kit `tom-high tom-mid tom-low ride`. `foot` is the hi-hat closed with the pedal, and `rim` the stick knocked on the snare's hoop (it shares the level of `snare`).
- **`[hits]`**: patterns with a name, to use in several levels: `ghosts = 3 15 / 7 9`. A second line with the same name carries on from the first.
- **Ghost notes** are quieter than their number suggests, as a soft stroke on a snare is also duller. Against a stroke of strength 1 (the number in the pattern times the one after `@`), a `small` or `live` snare is about 4 dB down at .7, 8 at .5, 11 at .4, 14 at .3, 18 at .2 and 24 at .1. `jazz` falls 1 to 5 dB further. A kick goes down 6 dB for each halving.
- **How a snare is struck** is a letter after the step: `4r 7e:.3 10 15d:.4`. `r` is a rimshot, skin and rim at once, for backbeats that crack. `e` is near the edge: thinner, good for ghost notes. `x` is the stick laid across the drum. `d` is a drag, two quick soft strokes that lead into this one. `z` is a buzz: the stick is pressed down and bounces. `d` and `z` work on every snare; `r`, `e` and `x` need `snare sound tight`, and do nothing on the others. On `tight` the hands also take turns in quick runs, and every stroke lands on a spot of its own.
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

**`[layout]`** gives each part its bars: `rhodes 25-56 hook, 65-72 song`. A tune, progression or rhythm starts at its beginning in the first of those bars, and goes round until they run out. `from 5` starts it at its fifth bar instead. So `pad 1-16 round` and `stabs 5-16 round/busy` with an eight-bar progression are out of step: the stabs need `from 5`. Only drum patterns count from bar 1 of the song, unless you say `from 1` there too. A part can have several lines, but it plays one tune at a time, so there is no duet of two flutes.

After the name of a tune can also come `after 6`, which starts it six sixteenths into the first bar, and `up 12` or `down 12`, which move it by semitones for those bars only. They go together, in any order, also with `from`. So a canon needs one tune, written once:

```
flute    9-24 theme
kalimba  9-16 theme after 8 up 12, 17-24 theme after 8
```

The tune runs until the bars run out, and a note still sounding there is cut off. To move a part for the whole song, use `transpose` in `[parts]`.

| Part | Plays |
|---|---|
| `glock1`, `glock2` | A tune, sounding an octave above what is written |
| `rhodes`, `kalimba`, `flute`, `bass`, `pedal` | A tune |
| `piano`, `piano-left` | The two hands of one grand piano: tunes that can have chords in them; see [Piano](#piano) |
| `violin1` to `violin4`, `viola`, `cello` | A tune with a bow, by one player or several; see [Strings](#strings) |
| `bowed-guitar`, `bowed-guitar-low` | Tunes that can have chords, played with a bow on an electric guitar; see [A bowed guitar](#a-bowed-guitar) |
| `voice`, `choir` | A tune with `[words]`; see [Voices](#voices) |
| `hidden` | A tune made of the notes missing from a chord; see [A hidden tune](#a-hidden-tune) |
| `continuo` | Chords on a small organ, written as a tune |
| `guitar1`, `guitar2`, `guitar3` | A tune on electric guitar: left, right, and one played twice for both sides |
| `feedback` | A tune of long notes that swell out of nothing |
| `organ` | A progression, held for a bar at a time |
| `pad`, `strings` | A progression, held for as long as the chord stays the same, swelling in and out |
| `air`, `crackle`, `hiss` | Distant wind, a worn record, and tape hiss: `air 1-16 on` |
| `glock-chords` | A progression, struck twice a bar on the glockenspiel |
| `stabs`, `rhodes-chords`, `guitar-wall` | A progression and a rhythm: `17-24 round/busy` |
| `drums` | A drum level |
| `harmony` | A progression that is not heard: the picture names its chords, and the tunes are checked against it. The check also says where the chord parts play something else |
| `fills` | `every 8`, or bar numbers |
| `crash`, `swell` | Bar numbers, and `@.7` for strength. A swell is a cymbal played backwards that arrives on the first beat |

**`[ending]`** is optional. Without it the piece ends with its last bar, which can stop, fade with `[moves]` or hold a note; most songs here have one, so use it only if the piece asks for it. It is a last chord after the final bar, for `glock1`, `glock2`, `glock-chords`, `rhodes`, `kalimba` or `bass`: the part, its settings, then `notes`. `start` is seconds to wait, `step` seconds between notes, `widen` makes each gap larger than the last, `hard` is how hard it is struck (0 to 1). `level` (dB) is for the glockenspiels; `gain` (a multiplier) and `length` (seconds) are for the Rhodes, kalimba and bass.

**`[sections]`** names stretches of bars for the picture and the reports, the bars first: `1-8 intro`, `9-24 verse *`. The one ending in `*` is where levels are read; without a star, the longest.

## Sound

| Section | Example | Meaning |
|---|---|---|
| `[levels loudness]` | `glock1 -28   bass -20` | How loud each part is while it plays. **Use this in a new song**; see [Levels](#levels) |
| `[levels]` | `glock -15   bass -5` | The older kind: the loudest moment of each part. Every part that plays needs one: `glock organ pedal bass rhodes stabs kalimba flute pad air`, and for the drums `kick snare clap hat open cymbal knock hands shaker`. `rhodes` covers its tune and its chords; `hands` covers the three hand drums. For a band, also `guitar1 guitar2 guitar3 guitar-wall feedback strings toms ride`. Also `piano` and `foot`, and every part under [Strings](#strings) |
| `[moves]` | `organ 57 -8, 60 -2` | Fader moves: dB at each bar, with a straight line between. Bars can be fractions: `27.5` is the middle of bar 27, so a swell can peak on any beat. With `[levels loudness]` it also works on the drums, by the names in `[levels]`, or `drums` for the whole kit |
| `[filter]` | `organ hz 57 500, 72 2200` | How bright a part is at each bar: everything above that many Hz fades away. For any part, any drum by its name in `[levels]`, `drums`, or `mix` for the whole track (it leaves `crackle` and `hiss` alone). About 800 is muffled, 2500 mellow, 8000 only a little dull. `octaves` instead of `hz` counts octaves above 100 Hz. Closing a filter also makes the part quieter |
| `[amp]` | `guitar1 1 4, 89 4, 112 16` | How hard a guitar is driven at each bar, in dB: 0 is clean, 15 breaks up, 30 roars |
| `[vibrato]` | `cello 1 1, 14 1, 15 0` | How much a bowed instrument or the flute has at each bar: 1 is the usual, 0 a plain, still note, up to 2. The solo cello keeps the same amount through a phrase |
| `[pump]` | `bass 7 .2` | Dips by 7 dB on each kick and is back after 0.2 seconds. For `bass stabs organ rhodes pad kalimba flute` |
| `[echo]` | `glock1 -7` | How much goes to the echo, which repeats every three sixteenths |
| `[reverb]` | `seconds 5.5`, `pad -14` | A long, soft space, besides the small room every part stands in, and how much of each part goes to it. `echo` sends the echo there too |
| `[parts]` | `rhodes transpose -12` | In semitones, for any part that plays a tune |
| | `glock1 tuning 3` | In cents, for `glock1`, `glock2` and `organ` |
| | `kick sound deep` | `deep`, `soft`, `round` (low, with no click) or `live` (a big kit). `snare sound live` and `crash sound live` go with it; `snare sound tight` is a small, dry drum with several ways to strike it (see [Drums](#drums)); `kick`, `snare`, `toms` and `ride` can all be `jazz`: a small, open kit that is quiet when played quietly. `kick`, `snare` and `toms` can be `big`: a large kit measured from recordings, with towels in the kick, which gets brighter the harder it is hit. `crash sound bloom` is a big crash and `bloom-thin` a lighter one, both shaped after recordings: a short clang, then a bright wash that grows out of it, wide in stereo. `crash sound wash` is a large crash that swells after the hit, and `wash-small` a smaller, more metallic one |
| | `bass sound warm` | `warm`, `sine` for a nearly pure tone, `picked` for a bass guitar played with a pick, or `fingered` for one played with the fingers: each note starts bright and turns round, a harder one is brighter and rattles, and it stays a bass guitar when it plays high |
| | `bass pickup precision` | for `fingered`: `precision` (round and solid) or `jazz` (two coils, hollower in the middle). `bass tone 10` is the knob on the bass, from 10 (fully up, the usual) to 0 (dark and round); it only takes treble away. `bass amp clean` (the usual) adds nothing of its own; `bass amp tube` is a valve amp with a fifteen-inch speaker, and `bass 1 4` under `[amp]` sets how hard that is driven, in dB: 4 is warm (the usual), 12 growls |
| | `guitar-wall sound overdrive` | The amp, for any guitar: `lead` (smooth and singing), `overdrive` or `fuzz` |
| | `voice sound nose` | Where a hummed `mm` sits, for `voice` and `choir`: in the `throat`, round and soft, unless this says `nose`, which has more buzz. It changes only the hum |
| | `air sound waves` | `wind`; `waves`, where every stretch in the layout is one wave that breaks a quarter of the way through (`air 1-7 on, 10-14 on`), with silence between; or `hum` for amps left on |
| | `guitar1 sound nylon` | An acoustic guitar instead of an electric one, for `guitar1` to `guitar3`: `nylon` (round), `nylon-soft` (the same guitar plucked slowly, further from the bridge: darker, with no click) or `steel` (brighter, and rings longer). It has no `[amp]`. A note rings on to the end of the bar, or until its string is needed for a note less than three semitones away |
| | `guitar3 tremolo 2` | Fast picking, this many strokes to a sixteenth |
| | `guitar1 touch fingers` | Plays a guitar part the way a guitarist's fingers would, for `guitar1` to `guitar3`. The engine guesses each note's job in its bar: bass and tune notes stand out, those in between are tucked 5 to 7 dB under them, and the hands stray about 14 ms from the beat. Without it, picked patterns sound like a machine. A strength written on a note (`a4*4:.6`) takes the place of the guess for that note. Strengths written with care sound slightly better than the guesses, so use touch for parts that have none; `[moves]` makes whole passages softer. Two parts with touch drift together, like one player's thumb and fingers, and the thumb lands just before a finger |
| | `crash ring 1.6` | How many times as long the crashes `bloom` and `bloom-thin` ring, 0.5 to 2: for one that is left to sound alone |
| | `drums timing 5` | How far hits stray from the beat, in milliseconds, each on its own |
| | `drums lean 9` | How far the whole kit pushes and pulls together, in milliseconds. Drummers on slow rock beats do about 11 of this, and 8 of the other |
| | `ride late 4` | One drum or cymbal a little behind the others, in milliseconds. A drummer's kick and snare come about 4 ahead of the cymbal |
| | `hat pan .2` | -1 is left, 1 is right |
| | `drums loose .06` | How much the strength of the hits varies |
| | `drums quietest .03` | The softest a hit may get |
| `[mix]` | `drive .566  room 0  wobble 6` | Saturation on the drums (0.566 if left out; more rounds the hits off harder), and dB more or less of room for everything. `wobble` is an old tape machine's unsteady speed, in cents: 4 is felt more than heard, 8 is clearly worn, 15 is seasick. `quieter 3` leaves the finished file 3 dB lower than usual, for a slow movement that should not be as loud as its neighbours |
| `[picture]` | `41 THE HOOK` | Draw eight bars from bar 41, with this heading |

The finished mix is turned up or down so its highest peak is at -1.5 dB, so one very tall drum hit makes everything else quieter.

## Levels

With `[levels loudness]` a level is the loudness of the part on its own while it plays, in LUFS, before any `[moves]`. Rests don't count. Only the differences between parts matter: adding 5 to every level changes nothing. A fader move changes only the bars it covers. A level is an average over everything the part plays, so adding many soft hits to a drum makes its loud ones louder. Every part has its own level, so `glock1`, `glock2`, `glock-chords`, `rhodes` and `rhodes-chords` are all separate; `[echo]`, `[reverb]` and `[pump]` for `rhodes` cover its chords too.

Places to start, read from finished tracks. Two parts at the same level need not be equally easy to hear, so check with the audibility report.

| Part | Level | | Part | Level |
|---|---|---|---|---|
| `kick` | -20 | | `bass` | -20 |
| `snare` | -28 (in a rock kit -21) | | `rhodes` | -24 |
| `clap` | -31 | | `rhodes-chords` | -28 |
| `hat` | -38 | | `kalimba` | -24 |
| `open` | -34 | | `flute` | -22 |
| `shaker` | -40 | | `glock1`, `glock2` | -30 |
| `cymbal` | -30 | | `glock-chords` | -40 |
| `knock`, `hands` | -32 | | `pad`, `organ`, `pedal` | -26 |
| `toms` | -23 | | `stabs` | -32 |
| `ride` | -36 | | `air` | -38 |
| `crackle` | -44 | | `hiss` | -54 |
| `piano` | -20 | | `foot` | -35 |

For a jazz kit beside a piano at -20: `kick -25`, `snare -22`, `toms -21`, `ride -30`, `cymbal -26`.

For a band, against the same kick: `guitar1 -19`, `guitar2 -30`, `guitar3 -19`, `guitar-wall -15`, `strings -19`, `feedback -27`.

For a string orchestra: soloists `violin1` and `violin2` -20, `violin3`, `violin4` and `viola` -24, `cello` -21, `pedal` -27, `continuo` -28.

With the older `[levels]`, a level is the height of the part's loudest moment. Both glockenspiels and the struck chords share `glock`, and the Rhodes tune and chords share `rhodes`, so making one passage louder with `[moves]` lowers the rest of them.

## Ranges

The notes each part has played in finished tracks, as written in the file. They are what has been heard to work, not limits.

| Part | Notes | | Part | Notes |
|---|---|---|---|---|
| `glock1`, `glock2` (sounds an octave higher) | `g#3` to `g#6` | | `guitar1` | `a2` to `e6` |
| `rhodes` | `f2` to `c5` | | `guitar2` | `e4` to `f#5` |
| `kalimba` | `d4` to `c6` | | `guitar3` (with `transpose 12`) | `g#3` to `g#4` |
| `flute` | `d4` to `c6` | | `guitar-wall` | `e2` to `e4` |
| `bass` | `e1` to `c3` | | `strings` | `a2` to `c#6` |
| `pedal` | `c#2` to `c#3` | | `feedback` | `b4` to `f#5` |
| `organ`, `pad`, `rhodes-chords` | `d#3` to `g4` | | `stabs` | `g3` to `f#5` |
| `voice` | `g3` to `b5` | | `choir` | `a2` to `g5` |
| `bowed-guitar` | `b3` to `b4` | | `bowed-guitar-low` | `e2` to `f#3` |
| `violin1` to `violin4` | `a3` to `d6` | | `viola` | `e3` to `c5` |
| `cello` | `e2` to `f4` | | `continuo` | `b3` to `e5` |
| `piano` | `a3` to `g#6` | | `piano-left` | `d1` to `d4` |

A bass note below about `d2` is hard to hear on small speakers.

## What they sound like

| Name | Sound |
|---|---|
| `glock1`, `glock2`, `glock-chords` | Steel bars, hard mallets; bright, and ringing for seconds |
| `rhodes` | Electric stage piano, warm, with a slow sway from side to side |
| `piano`, `piano-left` | A grand piano, seen from the player's side: low notes to the left. Brighter the harder it is struck |
| `violin1` to `violin4`, `viola`, `cello` | Bowed strings, one player each: the bow really grips and slips, so soft and hard differ in kind. For a soft bed of strings use `strings` |
| `bowed-guitar` | A cello bow on steel strings through a guitar amp: rough, slow to speak, close to feedback |
| `voice`, `choir` | Soft, breathy singing. The vowels were set from measurements of real singers, but it is nobody's voice. The hum (`mm`) is an estimate; `songs/as-far-as-the-corner.song` ends with one |
| `continuo` | A small pipe organ, brighter than `organ` |
| `kalimba` | Plucked metal tongues; short and woody |
| `flute` | One player, a phrase to a breath: a rest starts a new one. Notes in a phrase are slurred or tongued, and long ones get vibrato. Blown harder, by a note's strength or by `[moves]`, it gets brighter as well as louder, most of all low down; above about `c6` it is nearly pure. So it needs no `[filter]` to sound gentle |
| `organ`, `pedal` | Soft pipes, steady; the pedal is its low register |
| `pad` | Slow, wide and warm; `strings` is bowed and more present |
| `pad` with `sound glow` | The same pad, with more going on: its tone opens and closes every ten seconds and leans slowly from side to side, and faint high overtones come and go above it |
| `stabs` | Short, filtered chords, as in house music |
| `guitar1`, `guitar2` | Plucked electric guitar; clean at `[amp]` 4, it fades by about 16 dB a second, and it sings longer the harder it is driven |
| `guitar1`, `guitar2` with `sound nylon`, `nylon-soft` or `steel` | An acoustic guitar played with the fingertips, near the middle. `steel` was fitted to a recording; `nylon` is an estimate |
| `guitar3` | The same played twice, wide; meant for fast `tremolo` picking |
| `guitar-wall` | Strummed, distorted chords on both sides |
| `bass` | Round and soft; `picked` is a bass guitar with a plectrum |
| `feedback` | A pure, swelling tone, close to a flute. It takes about 1.5 seconds to open, so short notes hardly sound. Also good lower down, from about `a3` |
| `kick` | All kinds sit at 50 to 160 Hz; `deep` keeps the most on a small speaker |
| `snare`, `clap` | Small and tight; `live` is a big rock snare, `big` a more natural one. The clap is several hands |
| `hat`, `open`, `shaker` | A tick, a hiss and seeds, all above 4000 Hz |
| `knock` | A soft low thump at 70 to 90 Hz, far away. Not a rim click, and gone on small speakers |
| `drum-low`, `drum-high`, `drum-slap` | Hand drums at about 150 and 220 Hz, and a slap |
| `tom-high`, `tom-mid`, `tom-low` | Toms at about 160, 115 and 80 Hz |

For a worn, lo-fi sound, combine a little `wobble`, `crackle`, and filters on the drums and keys.

## Reading the reports

- **`clockwork.song`** lists longer notes of the tunes, the bowed strings and the singers a half step above a chord note of `harmony`. In a bar with several chords, each note is compared with the chords it sounds over. They can be meant. A chord called `Fmaj9` counts F as its own even if you leave it out. Lines starting with `check:` say where a chord part and `harmony` disagree: "a different place in it" is almost always a mistake, "notes that are not in it" may be a richer voicing.
- **`clockwork.mix`** gives the loudness of the whole track, then for the starred section each part's level, peak and average, then the level of each section, and how the sound is spread from low to high.
- **`clockwork.heard`** says how much of each part can still be heard under the others, section by section. Below 3 it is probably lost; 3 to 6 is faint, which is fine for a background but not for a tune; a part that carries a section is usually above 10. If a tune is low, moving it to an octave that is less crowded, or lowering what covers it, often helps more than turning it up. The limits come from one listener, so an ear overrules them. Those numbers assume a full-range speaker; the last line names parts that nearly vanish on a phone or a laptop.
- **`clockwork.checks`** reads up to eight bars of each tune back from the finished file, from the first bar where no other tune or stab covers it. It stops early where one does, and says so if a tune is never alone. The bowed strings and singers are read from their own stems instead, all the way through: how far off half the notes are at most, and the worst one. Up to 25 cents is usual. `NOT AT THEIR PITCH` means a note is missing or sounds an octave up. It also gives the loudest moment and the level of every bar, to see the shape of the whole.

The first report also compares every two tunes that play at the same time for a bar or more, in total: `flute with bass, 26 bars together. Half-step clashes: none. Parallel octaves or fifths: 1 in bars 51`. A half-step clash is two notes a half step apart, or that and some octaves, that last longer than a sixteenth or fall on a beat. Parallel octaves or fifths are places where both tunes move the same way from one octave or fifth to another, so that they stop sounding like two voices. That matters between two independent tunes; between a tune and the bass, or in rock guitars, it is often what you want. None of this is an error.

A build plays only the parts again that have changed since the last one, and says which. Moving one note, or a fader, leaves the other parts alone; a change of tempo, swing or length means playing everything again.

After a change to `[levels]` or `[echo]`, `[reverb]` and `[mix]` alone, `clockwork.render` can be skipped; with `[levels loudness]` also after `[moves]`, and after `[filter]` on anything but `organ stabs pad strings`.

Nothing here can tell whether the music is good. Say what you measured, and have somebody listen.

The sound of the instruments is not in the song file: that is `clockwork/instruments/`, one file per family, shared by every song.
