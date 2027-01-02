cd /home/user/youtube_auto_pipeline; S=/tmp/claude-0/s/515921551081/scratchpad/tt2/vo; W=history_map_tts.yml
last(){ gh run list --workflow=$W -L1 --json databaseId -q '.[0].databaseId'; }
for a in "$@"; do i=${a%%:*}; v=${a##*:}; prev=$(last)
 gh workflow run $W --ref claude/youtube-auto-pipeline-87d41t -f voices=$v -f text="$(cat $S/$i.txt)" >/dev/null || exit 2
 id=$prev; while [ "$id" = "$prev" ]; do sleep 4; id=$(last); done; echo "$i $v $id" | tee -a $S/runs.txt
 for n in $(seq 1 60); do [ "$(gh run view $id --json status -q .status)" = completed ] && break; sleep 8; done
 rm -rf $S/$i; gh run download $id -n history-map-tts -D $S/$i; ls $S/$i/*.wav || { gh run view $id --log 2>/dev/null | grep -iE "429|quota|error" | cut -c1-260 | tail -4; exit 1; }; done
