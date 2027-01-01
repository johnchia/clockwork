#!/bin/sh
# usage: encode.sh mix.wav score.png "Title" outdir ["Artist"]   -> Title.m4a, Title.mp3, Title.mp4 (the score picture over the track)
set -e
WAV="$1"; PNG="$2"; NAME="$3"; OUT="$4"; ARTIST="${5:-}"          # without an artist the tag is left out
FILE=$(printf '%s' "$NAME" | tr / -)                              # a / in the title would name a folder, and ../ one outside $OUT; the tag keeps the title as written
ffmpeg -hide_banner -loglevel error -y -i "$WAV" -c:a aac -b:a 256k -movflags +faststart -metadata title="$NAME" -metadata artist="$ARTIST" "$OUT/$FILE.m4a"
ffmpeg -hide_banner -loglevel error -y -i "$WAV" -c:a libmp3lame -b:a 320k -metadata title="$NAME" -metadata artist="$ARTIST" "$OUT/$FILE.mp3"
ffmpeg -hide_banner -loglevel error -y -loop 1 -framerate 2 -i "$PNG" -i "$WAV" -vf "scale=900:-2,format=yuv420p" -c:v libx264 -tune stillimage -preset medium -crf 20 -r 2 -c:a aac -b:a 256k -shortest -movflags +faststart -metadata title="$NAME" -metadata artist="$ARTIST" "$OUT/$FILE.mp4"
ls -la "$OUT/$FILE".*
