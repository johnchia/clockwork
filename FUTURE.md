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
