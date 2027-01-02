# Future work

Ideas worth doing that nobody has started. When one is done, take it out; git remembers it.

## Physically simulated drums

**Now:** the `big` kit (`instruments/bigkit.py`) copies how recorded drums sound over time, octave by octave. There is no skin or stick in it. Each hit is made on its own and added to the others, only strength changes its colour, and in between a soft and a hard stroke it is a blend of the two.

**What a simulation would add**

- Strokes that affect each other: the stick lands on a skin that is still moving. This matters most in rolls and fast fills.
- Where the stick lands, from the middle to the edge.
- Real settings in the song file: size, the tuning of each skin, one head or two, how much towel is in the kick.

It may not make a better single hit. The copied drums are already close to the recordings, and a simulation would start further away.

**How hard**

| Drum | | Why |
| --- | --- | --- |
| Toms | moderate | Two round skins joined by the air between them, and a stick that bounces off. As a sum of modes it should be light to compute. A hard stroke stretches the skin and raises the pitch |
| Kick | moderate | The same with a soft beater. The towels have to be tuned by comparing with a recording |
| Snare | hard | The wires jump on and off the bottom skin, and that rattle is most of the sound |
| Cymbals | very hard | Struck hard, the metal turns chaotic and energy spills from low tones into high ones. The present cymbals are liked, so leave them |

**Order**

1. How the drums are played: timing, accents, variation. It comes first because it affects every bar, and it carries over to simulated drums.
2. One tom, compared with `tom-mid` of the `big` kit, the tom a listener found the most realistic. Go on only if it wins by ear.
3. The other toms and the kick.
4. The snare.

**Learned so far**

- A first try with a sum of ringing modes failed by ear: the kick was a "solid door", the snare all rimshots, and the toms "made of a mysterious material". A few clear tones between 320 and 2500 Hz sound like metal or glass; a real skin has many, close together.
- When each octave comes and goes matters as much as how much of it there is. The comments at the top of `bigkit.py` say which mistake sounded like what.
- To compare with: Big Rusty Drums (Karoryfer Samples, CC0) has kick, snare and toms at many strengths, from several microphones. Use recordings only for measuring; no sample goes into the engine or into git.

## Limits met while writing songs

Small ones, found while composing for cello and piano. "Measured" means measured again on a plain test: even quarter notes at 60 BPM, or one soft chord.

| Limit | Measured |
| --- | --- |
| **The solo cello is uneven.** At the same strength some notes come out louder: `d3` most, then `g2`, against `c3`. The first note of a phrase can be softer than the next | `d3` 2 dB over `c3`, `g2` 1 to 2 dB. In the song it was 3 to 4 dB, and 5 to 6 dB for the first note, which the test did not show |
| **The solo cello varies between repeats.** Some of that is a player's life, but a song can't ask for less | Up to 1.3 dB on the same note; 2.4 dB in the song |
| **The room can't change by bar.** `[reverb]` and the room are fixed for the whole song, where `[moves]` lets a fader move | |

## Missing for funk

From an agent that had never seen the engine and wrote a funk song with it, in ten minutes and three builds.

- **Horns.** There are none; house stabs stood in.
- **Scratch guitar:** strings damped by the left hand, so a stroke is a short, dry click of pitch and noise. `guitar-wall` with a clean amp stood in. Likely much easier than horns: the plucked string is there and only needs damping.
- **Pitches of the bass and the electric guitars** are not read back by `checks`, as those of the piano, the cello and others are.
- **The guide** did not say enough about how the guitars and the sounds of the kit behave, so the agent read the code.

## The bass guitar, after RCModalBass

[RCModalBass](https://github.com/RCJacH/ReaScripts/wiki/RCModalBass-Manual) (RCJacH, 2026) is a bass for REAPER that is computed, as ours is: each string a sum of overtones, heard by pickups at their places, then a tone circuit. Judged from its manual and the licence in its source; it was not run or heard.

**Its code can't be used here.** The licence allows free use, change and sharing, but not selling, and MIT allows selling. Write everything anew, from the manual's ideas and the papers it cites. Music made with it is free of the restriction.

What it does that `fingered_bass` does not, the most promising first:

1. **Strings that remember.** A new note on a string takes over the vibration that is there; ours starts every note from silence. Should help quick riffs most. It needs one voice for each string, as the piano has for a key that is struck again, and a choice of string that lasts beyond one note.
2. **Two plucking fingers** that take turns, the middle one a little nearer the bridge. The same idea as the hands of the tight snare.
3. **Real contact with the frets** when a string is played hard: buzz and clank depend on the height of the string and how it moves. Ours is shaped noise. See Issanchou et al. (2018), [String/frets contacts in the electric bass sound](https://researchportal.ip-paris.fr/en/publications/stringfrets-contacts-in-the-electric-bass-sound-simulations-and-e/).
4. **Pitch that rises with the force of the stroke**, from the stretching of the string; ours has a fixed small bend. See Bank (2009), [Energy-based synthesis of tension modulation in strings](https://dafx.de/paper-archive/2009/papers/paper_76.pdf).
5. **Stiffness for each string** from its gauge and length; ours is one number for all.
6. **Slides, hammered notes, ghost notes, slap and pop.** Ghost notes matter most for funk.

To compare with: its manual names the [IDMT-SMT-Bass](https://www.idmt.fraunhofer.de/en/publications/datasets/bass.html) recordings, made for telling playing styles apart. Their licence has not been checked.

The same author's RCBassAmp has the same licence.

## The piano after the real performances

The piano was compared with three recorded performances, key by key at the player's times and strengths, and its felt, its hammer speed and the fading of its strings were set from that. Left to do:

- **A setting for brightness**, such as `piano bright 5`, with the present tone as the default. Over two minutes each, three recordings (on Yamaha concert grands, known for a bright tone) have 4 to 7 dB more than ours from 4 to 8 kHz, but it depends on the passage: in nine seconds of Albéniz ours was 5 dB too dark, in nine of Chopin within 1 dB. A first try, `* np.sqrt((1 + (f / 3500) ** 4) / (1 + (f / 5600) ** 4))` on `loud` in `board` (`piano.py`), was right for the Albéniz and 5 dB too bright for the Chopin, and raised 2 to 4 kHz, already too strong, by 2 dB more: start higher up. The listener could tell it was brighter, but barely, at the end of a long day of listening.
- **Narrower low notes.** Below 300 Hz the two sides are alike by 0.1 to 0.2 (1 is the same), on the recordings by 0.5 to 0.8.
- **Smoother gaps between quick notes.** The knock of a key is a tick with near silence after it; on a real piano the sound between notes falls far less.

## The long reverb

Behind quick, high piano notes `[reverb]` sounds like a file with too low a bitrate; the small room does not. Heard in The Entertainer, 1:24 to 1:30, by leaving out one thing at a time. Rounding is not the cause: its error is 138 dB below the reverb. `room.long_tail` is made of random noise, separate for each ear, which may be it. To try: echoes that grow denser, a tail that moves slowly, sides that are more alike in the lows. A change here alters every song that has a `[reverb]`.
