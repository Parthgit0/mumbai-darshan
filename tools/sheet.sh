#!/bin/sh
# sheet.sh name count: puts work/look/<name>0..n.jpg on one sheet, two across
cd "$(dirname "$0")/../work/look"; n=$2; r=$(( (n + 1) / 2 )); in=""; for i in $(seq 0 $((n-1))); do in="$in -i $1$i.jpg"; done
f=""; for i in $(seq 0 $((n-1))); do f="$f[$i:v]scale=960:540[v$i];"; done; l=""; p=""; for i in $(seq 0 $((n-1))); do l="$l[v$i]"; p="$p$( [ $i -gt 0 ] && echo '|')$(( (i%2)*960 ))_$(( (i/2)*540 ))"; done
ffmpeg -v error -y $in -filter_complex "$f${l}xstack=inputs=$n:layout=$p:fill=black" -frames:v 1 -q:v 3 $1_all.jpg
