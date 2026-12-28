#!/bin/sh
# Rebuilds Clockwork Tag, take 12, from nothing. Run it inside this folder: sh build.sh
set -e
python3 synth12.py                                         # notes -> one sound file per part (stems12.npz)
python3 mix12.py                                           # parts -> mix12.wav, with the levels it measured
python3 checks12.py                                        # reads mix12.wav back: length, peak, loudness, the tune's pitches
python3 picture12.py score12.png "Clockwork Tag, take 12"  # the score picture
python3 export_midi.py take12.mid                          # the same notes as a MIDI file
mkdir -p out && sh encode.sh mix12.wav score12.png "Clockwork Tag, take 12" out   # mp4, mp3, m4a
