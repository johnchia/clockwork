# Take 12 notes: take 7's, with the blue box kept only where the red box rests (its solos in bars 17-24 and 65-72).
# John, Dec 27: "You want to try again, perhaps removing blue to make room? The drums should then be fairly prominent and need a boost."
from piece7 import *
import piece7 as _P
def follow_bar(b): return _P.follow_bar(b) if _P.lead_bar(b) is None else None
