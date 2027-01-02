ffmpeg -v error -y -f concat -i l.txt -i a.wav -c:v copy -af "alimiter=limit=.7,loudnorm=I=-14.5:TP=-1.5" -ar 48000 -c:a aac -b:a 192k -movflags +faststart $1
