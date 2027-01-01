rm -rf st a*.jpg; bash build.sh; node all.js; for k in 0 1 2 3; do timeout 110 node renderall.js all $1 $k 2>&1 | grep -v "^ *at" | head -5 & done; wait
ffmpeg -v error -y -framerate 1 -i st/%03d.jpg -vf "scale=480:-1,tile=4x6" a%d.jpg; ls a*.jpg
