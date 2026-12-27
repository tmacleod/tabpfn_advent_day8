#!/bin/bash
# Rebuild the film: timeline, sound, four picture parts at once, then join.
set -e
cd "$(dirname "$0")"
PY=../../video_tools/env/bin/python
$PY timeline.py >/dev/null && $PY mix.py
N=$($PY -c "import json;print(int(json.load(open('build/timeline.json'))['end']*30))")
P=6; : > build/parts.txt
for i in $(seq 0 $((P-1))); do
  ~/.local/bin/uv run -q --with playwright --python 3.13 python shoot.py part $((N*i/P)) $((N*(i+1)/P)) build/part$i.mp4 &
  echo "file part$i.mp4" >> build/parts.txt
done
wait
ffmpeg -v error -y -f concat -i build/parts.txt -i build/mix.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart build/film.mp4
ffprobe -v error -show_entries format=duration,size -of csv=p=0 build/film.mp4
