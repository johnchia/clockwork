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
| **The piano dies away fast.** A soft held chord is hard to leave ringing. `[sustain]` `ring` keeps the pedal down at the end, but does not slow the decay | About 9 dB in each of the first two seconds, 5 dB a second after that. A pedal change under a held chord was reported to cost 6 dB more; not measured again |
| **The solo cello is uneven.** At the same strength some notes come out louder: `d3` most, then `g2`, against `c3`. The first note of a phrase can be softer than the next | `d3` 2 dB over `c3`, `g2` 1 to 2 dB. In the song it was 3 to 4 dB, and 5 to 6 dB for the first note, which the test did not show |
| **The solo cello varies between repeats.** Some of that is a player's life, but a song can't ask for less | Up to 1.3 dB on the same note; 2.4 dB in the song |
| **The room can't change by bar.** `[reverb]` and the room are fixed for the whole song, where `[moves]` lets a fader move | |

## Missing for funk

From an agent that had never seen the engine and wrote a funk song with it, in ten minutes and three builds.

- **Horns.** There are none; house stabs stood in.
- **Scratch guitar:** strings damped by the left hand, so a stroke is a short, dry click of pitch and noise. `guitar-wall` with a clean amp stood in. Likely much easier than horns: the plucked string is there and only needs damping.
- **Pitches of the bass and the electric guitars** are not read back by `checks`, as those of the piano, the cello and others are.
- **The guide** did not say enough about how the guitars and the sounds of the kit behave, so the agent read the code.

## The piano against a real performance

What was done for the violin with RV 522: take a recording whose licence allows it and its score, play the same notes at the player's times and strengths, and compare the two note by note. That showed where the violin was weakest far better than blind pairs did.
