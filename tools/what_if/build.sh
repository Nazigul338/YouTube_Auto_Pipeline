#!/bin/sh
# What If видеосун жыйноо: build.sh wi10 <workdir>
# <workdir>: words.json (сөздөрдүн убактысы) жана tts/s0.wav…  Жыйынтык <workdir>/out ичинде.
set -e
cd "$(dirname "$0")"
EP=$1 W=$2
export NODE_PATH="${NODE_PATH:-$(npm root -g)}"
mkdir -p "$W/out"
node render.js "$EP" "$W"
python3 audio.py "$W"
printf "file part0.mp4\nfile part1.mp4\nfile part2.mp4\nfile part3.mp4\n" > "$W/list.txt"
ffmpeg -y -v error -f concat -safe 0 -i "$W/list.txt" -i "$W/mix.wav" -map 0:v -map 1:a \
  -c:v libx264 -preset medium -crf 24 -maxrate 1100k -bufsize 4M -pix_fmt yuv420p \
  -c:a aac -b:a 192k -aac_pns 0 -shortest -movflags +faststart "$W/out/$EP.mp4"
python3 srt.py "$W" "$W/out/${EP}_en.srt"
node thumb.js "$W/out/${EP}_thumbnail.jpg"
