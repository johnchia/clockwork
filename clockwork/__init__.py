from pathlib import Path
TITLE = 'Clockwork Tag (deep house)'                          # on the score picture, in the MIDI file and in the file names
BUILD = Path(__file__).resolve().parent.parent / 'build'      # everything generated goes here
BUILD.mkdir(exist_ok=True)
