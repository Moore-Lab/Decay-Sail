#!/bin/bash
# Side-camera z loop: one 30 s AOI clip every 150 s (start to start) while a coast run is live. 2026-12-01.
#   z_loop.sh OUTDIR TRACKER_CSV RUN_PID END_EPOCH
# Stops before the next clip when: OUTDIR/STOP exists, RUN_PID is no longer coast_series.py, now >= END_EPOCH,
# free disk < 15 GB, or TRACKER_CSV has not been written for > 10 s. SIGTERM/SIGINT stop the current clip cleanly too.
# Only reads TRACKER_CSV. Does not touch the drive, laser or Basler.
OUT=$1; TRK=$2; RUNPID=$3; END=$4
CLIP_S=30; PERIOD=150; MIN_FREE_KB=$((15*1024*1024)); STALE_S=10
PY=/home/controls/.conda/envs/ueye/bin/python
HERE=$(cd "$(dirname "$0")" && pwd); CAM=$HERE/../../side_cam.py
mkdir -p "$OUT" || exit 1
echo $$ > "$OUT/z_loop.pid"
say() { echo "$(date '+%F %T') $*" | tee -a "$OUT/z_loop.txt"; }
child=""
trap 'say "signal: stopping"; [ -n "$child" ] && kill -TERM "$child" 2>/dev/null; wait; rm -f "$OUT/z_loop.pid"; exit 0' TERM INT
why_stop() {
  [ -e "$OUT/STOP" ] && { echo "STOP file"; return; }
  grep -qa coast_series /proc/$RUNPID/cmdline 2>/dev/null || { echo "run process $RUNPID gone"; return; }
  [ "$(date +%s)" -ge "$END" ] && { echo "end time reached"; return; }
  [ "$(df -Pk "$OUT" | awk 'NR==2{print $4}')" -lt $MIN_FREE_KB ] && { echo "free disk < 15 GB"; return; }
  [ $(( $(date +%s) - $(stat -c %Y "$TRK") )) -gt $STALE_S ] && { echo "tracker CSV stale > ${STALE_S} s"; return; }
  echo ""
}
say "start: out=$OUT tracker=$TRK run_pid=$RUNPID end=$(date -d @$END '+%F %T') clip ${CLIP_S}s every ${PERIOD}s"
n=0
while :; do
  r=$(why_stop); [ -n "$r" ] && { say "stop before clip $n: $r"; break; }
  t0=$(date +%s)
  nice -n 10 $PY "$CAM" record --aoi 388,312,200,100 --pixel-clock 35 -e 0.75 -g 0 --fps 425 -t $CLIP_S \
       --tag z_loop_$(printf %04d $n) -o "$OUT" > "$OUT/record_$(printf %04d $n).log" 2>&1 &
  child=$!; wait $child; rc=$?; child=""
  avi=$(ls "$OUT"/side_gps*_z_loop_$(printf %04d $n)_aoi*.avi 2>/dev/null | tail -1)
  if [ $rc -ne 0 ] || [ -z "$avi" ]; then say "clip $n: record failed rc=$rc (see record_$(printf %04d $n).log); stopping"; break; fi
  sleep 3   # let the tracker flush the rows covering the end of the clip
  res=$(nice -n 19 $PY "$HERE/z_clip.py" "$avi" "$TRK" "$OUT" --n $n 2>&1 | tail -1)
  say "clip $n: $res"
  n=$((n+1))
  while [ $(( $(date +%s) - t0 )) -lt $PERIOD ]; do
    r=$(why_stop); [ -n "$r" ] && break
    sleep 1 & child=$!; wait $child; child=""
  done
done
rm -f "$OUT/z_loop.pid"; say "loop ended after $n clips"
