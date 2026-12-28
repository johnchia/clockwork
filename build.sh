#!/bin/sh
# Rebuilds the track from nothing into build/: sh build.sh
set -e
cd "$(dirname "$0")"
python3 -m clockwork.render        # notes -> one sound file per part (stems.npz)
python3 -m clockwork.mix           # parts -> mix.wav, with the levels it measured
python3 -m clockwork.checks        # reads mix.wav back: length, peak, loudness, the tune's pitches
python3 -m clockwork.picture       # score.png
python3 -m clockwork.export_midi   # score.mid: the same notes as a MIDI file
TITLE=$(python3 -c 'import clockwork; print(clockwork.TITLE)')
mkdir -p build/out && sh clockwork/encode.sh build/mix.wav build/score.png "$TITLE" build/out   # mp4, mp3, m4a
