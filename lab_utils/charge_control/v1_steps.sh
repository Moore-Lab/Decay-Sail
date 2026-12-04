#!/usr/bin/env bash
# v1_steps.sh — DC steps on the centre electrode V1 (CTR), output switch on for the run, with logging.
#
#   bash v1_steps.sh                         # default: 1600 3200 4800 1600 3200 4800 counts, 30 s on / 30 s off
#   LEVELS="1600 3200" ON=20 OFF=20 bash v1_steps.sh
#
# What it does (worker2, live — run only with Molly's go and when no other session is driving):
#   1. Refuses unless V1_SW2R = 768 (output off, limiter on), V1_OFFSET = 0, DRVON off, all levels 0..4800.
#   2. Asks you to type "yes".
#   3. Output ON (reads SW2R and sets only bit 1024), BASE s at 0, then for each level: OFFSET = level for ON s,
#      OFFSET = 0 for OFF s.
#   4. On exit, error or Ctrl-C: OFFSET -> 0, wait 2 s (TRAMP ramp), output OFF (clears only bit 1024), prints state.
# Log: one CSV line per write (host time, front-end GPS read live, level, readbacks) in $OUTDIR.
# Plan and expected sizes: analysis/charge_state_20261203/HANDOFF.md (T1).

set -u
CH='Y1:RDS-OUTS_V1'
LEVELS=${LEVELS:-"1600 3200 4800 1600 3200 4800"}
ON=${ON:-30}
OFF=${OFF:-30}
BASE=${BASE:-60}
CAP=4800
OUTDIR=${OUTDIR:-$HOME/wt_charge_out}
mkdir -p "$OUTDIR"
LOG="$OUTDIR/v1_steps_$(date +%Y%m%d_%H%M%S).csv"

int() { printf '%.0f' "$1"; }
fe_gps() { caget -t Y1:DAQ-DC0_GPS; }
log() {   # $1 = event label
  local line
  line="$(date +%Y-%m-%dT%H:%M:%S.%N | cut -c1-23),$(fe_gps),$1,$(caget -t ${CH}_OFFSET),$(caget -t ${CH}_SW2R)"
  echo "$line" >> "$LOG"
  echo "$line"
}

# ---- preflight (read-only) ----
sw2=$(int "$(caget -t ${CH}_SW2R)")
off=$(int "$(caget -t ${CH}_OFFSET)")
drv=$(caget -t Y1:RDS-OUTS_DRVON)
fail=0
[ "$sw2" = 768 ] || { echo "REFUSE: ${CH}_SW2R = $sw2, expected 768"; fail=1; }
[ "$off" = 0 ]   || { echo "REFUSE: ${CH}_OFFSET = $off, expected 0"; fail=1; }
case "$drv" in 0|OFF|Off|off) ;; *) echo "REFUSE: DRVON = $drv, expected off"; fail=1;; esac
for L in $LEVELS; do
  case "$L" in ''|*[!0-9]*) echo "REFUSE: level '$L' is not a whole number of counts"; fail=1; continue;; esac
  [ "$L" -le "$CAP" ] || { echo "REFUSE: level $L above cap $CAP"; fail=1; }
done
[ "$fail" = 0 ] || exit 1

n=$(echo $LEVELS | wc -w)
echo "Plan: output ON, ${BASE} s at 0, then levels [$LEVELS], ${ON} s on / ${OFF} s off each (~$(( (BASE + n*(ON+OFF)) / 60 + 1 )) min)."
echo "Log: $LOG"
read -r -p 'Rotor at rest, no other session driving, meter on CTR? Type yes to start: ' ok
[ "$ok" = yes ] || { echo 'Not started.'; exit 1; }

echo 'host_time,fe_gps,event,offset_readback,sw2r_readback' > "$LOG"

cleanup() {
  trap - EXIT INT TERM
  echo '--- cleanup: offset -> 0, output off ---'
  caput -t ${CH}_OFFSET 0 >/dev/null
  sleep 2
  s=$(int "$(caget -t ${CH}_SW2R)")
  caput -t ${CH}_SW2S $(( s & ~1024 )) >/dev/null
  sleep 1
  log end
  echo "Final: OFFSET $(caget -t ${CH}_OFFSET), SW2R $(caget -t ${CH}_SW2R) (expect 0, 768)"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

# ---- run ----
caput -t ${CH}_SW2S $(( sw2 | 1024 )) >/dev/null
sleep 1
log output_on
sleep "$BASE"
for L in $LEVELS; do
  caput -t ${CH}_OFFSET "$L" >/dev/null; log "level_$L"; sleep "$ON"
  caput -t ${CH}_OFFSET 0 >/dev/null;    log level_0;    sleep "$OFF"
done
