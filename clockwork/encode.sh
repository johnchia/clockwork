#!/bin/sh
# usage: encode.sh mix.wav score.png "Title" outdir   -> Title.m4a, Title.mp3, Title.mp4 (the score picture over the track)
set -e
WAV="$1"; PNG="$2"; NAME="$3"; OUT="$4"
ffmpeg -hide_banner -loglevel error -y -i "$WAV" -c:a aac -b:a 256k -movflags +faststart -metadata title="$NAME" -metadata artist="Claude" "$OUT/$NAME.m4a"
ffmpeg -hide_banner -loglevel error -y -i "$WAV" -c:a libmp3lame -b:a 320k -metadata title="$NAME" -metadata artist="Claude" "$OUT/$NAME.mp3"
ffmpeg -hide_banner -loglevel error -y -loop 1 -framerate 2 -i "$PNG" -i "$WAV" -vf "scale=900:-2,format=yuv420p" -c:v libx264 -tune stillimage -preset medium -crf 20 -r 2 -c:a aac -b:a 256k -shortest -movflags +faststart -metadata title="$NAME" "$OUT/$NAME.mp4"
ls -la "$OUT/$NAME".*
