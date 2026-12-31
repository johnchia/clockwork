#!/bin/sh
# Builds one track, or every track, from nothing: sh build.sh songs/deep-house.song    or: sh build.sh
# Working files go to build/<song file's name>/, the finished mp4, mp3 and m4a to build/out/.
set -e
cd "$(dirname "$0")"
[ $# -gt 0 ] || set -- songs/*.song
for SONG in "$@"; do
    echo "== $SONG"
    NAME=$(basename "$SONG" .song)
    TITLE=$("${PYTHON:-python3}" -c 'from clockwork.song import SONG; print(SONG.title)' "$SONG")
    ARTIST=$("${PYTHON:-python3}" -c 'from clockwork.song import SONG; print(SONG.artist)' "$SONG")
    "${PYTHON:-python3}" -m clockwork.song "$SONG"          # reads the song file and says what is wrong with it, if anything
    "${PYTHON:-python3}" -m clockwork.render "$SONG"        # notes -> one sound file per part (stems.npz)
    "${PYTHON:-python3}" -m clockwork.mix "$SONG"           # parts -> mix.wav, with the levels it measured
    "${PYTHON:-python3}" -m clockwork.checks "$SONG"        # reads mix.wav back: length, peak, loudness, the tunes' pitches
    "${PYTHON:-python3}" -m clockwork.heard "$SONG"         # which parts can be heard, section by section
    "${PYTHON:-python3}" -m clockwork.picture "$SONG"       # score.png
    "${PYTHON:-python3}" -m clockwork.export_midi "$SONG"   # score.mid: the same notes as a MIDI file
    mkdir -p build/out && sh clockwork/encode.sh "build/$NAME/mix.wav" "build/$NAME/score.png" "$TITLE" build/out "$ARTIST"
done
