#!/bin/sh
# Χρήση: sh reels/make_reel.sh <spec.json> <out.mp4>
# Φτιάχνει το reel με μουσική (συντεθειμένη, χωρίς δικαιώματα).
set -e
DIR=$(dirname "$0"); TMP=$(mktemp -d)
DUR=$(python3 "$DIR/render.py" "$1" video "$TMP/v.mp4")
python3 "$DIR/music.py" "$TMP/m.wav" "$DUR"
ffmpeg -y -loglevel error -i "$TMP/v.mp4" -i "$TMP/m.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -shortest -movflags +faststart "$2"
rm -rf "$TMP"; ls -la "$2"
