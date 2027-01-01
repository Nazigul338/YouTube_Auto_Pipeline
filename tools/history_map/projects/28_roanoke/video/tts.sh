cd /home/user/youtube_auto_pipeline; S=/tmp/claude-0/s/515921551081/scratchpad/rk
for i in $L; do for try in 1 2 3; do
 prev=$(gh run list --workflow=history_map_tts.yml -L1 --json databaseId -q '.[0].databaseId')
 gh workflow run history_map_tts.yml --ref claude/youtube-auto-pipeline-87d41t -f voices=Charon -f text="$(cat $S/p$i.txt)" >/dev/null
 id=$prev; while [ "$id" = "$prev" ]; do sleep 4; id=$(gh run list --workflow=history_map_tts.yml -L1 --json databaseId -q '.[0].databaseId'); done
 echo "p$i $id" >> $S/runs.txt
 for n in $(seq 1 60); do st=$(gh run view $id --json status -q .status); [ "$st" = completed ] && break; sleep 8; done
 [ "$st" = completed ] || { gh run cancel $id; sleep 20; continue; }
 rm -rf $S/p$i; gh run download $id -n history-map-tts -D $S/p$i && ls $S/p$i/*.wav && break
 sleep 20; done; ls $S/p$i/*.wav && echo got p$i || exit 1; done
