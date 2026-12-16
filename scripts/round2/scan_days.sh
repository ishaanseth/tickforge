#!/bin/bash
# Stream Nasdaq sample days through tf_scan without storing the gz. The file is
# fetched in 256 MB byte ranges, each retried until complete, so a dropped
# connection costs one chunk. Several workers can share one list: each day is
# claimed with mkdir before it starts.
# Usage: scan_days.sh scripts/round2/days.txt   (run up to 4 at once; output in
# $TICKFORGE_SCAN, default data/scan)
set -o pipefail
BASE="https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH"
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
U=$ROOT/scripts/universe
SCAN=${TICKFORGE_SCAN:-$ROOT/data/scan}
CH=$((256*1024*1024))

stream() {  # $1 url, $2 temp chunk path: write the whole file to stdout
  local url=$1 tmp=$2 total off end got tries
  total=$(curl -sS -r 0-0 -D - -o /dev/null "$url" | tr -d '\r' | awk -F/ 'tolower($0) ~ /^content-range/ {print $2}')
  [ -z "$total" ] && { echo "no size for $url" >&2; return 1; }
  off=0
  while [ $off -lt $total ]; do
    end=$((off+CH-1)); [ $end -ge $total ] && end=$((total-1))
    for tries in $(seq 1 30); do
      curl -sS --fail -r $off-$end -o "$tmp" "$url" 2>>"$tmp.err"
      got=$(stat -c %s "$tmp" 2>/dev/null || echo 0)
      [ "$got" -eq $((end-off+1)) ] && break
      sleep 5
    done
    [ "$got" -eq $((end-off+1)) ] || { echo "chunk $off failed" >&2; return 1; }
    cat "$tmp" || return 1
    off=$((end+1))
  done
  rm -f "$tmp"
}

while read -r day file; do
  [ -z "$day" ] && continue
  out=$SCAN/$day
  mkdir -p $SCAN/.claims
  mkdir $SCAN/.claims/$day 2>/dev/null || continue
  for attempt in 1 2; do
    rm -rf "$out"; mkdir -p "$out"
    echo "=== $day $file attempt $attempt $(date +%T)"
    if stream "$BASE/$file" "$SCAN/.chunk_$day" | tee >(md5sum | cut -d' ' -f1 > "$out/md5") | \
         $ROOT/build/tf_scan - "$out" "$U/slow.txt" "$U/fast.txt" > "$out/scan.log" 2>&1; then
      sleep 2; cat "$out/scan.log"; echo "md5 $(cat $out/md5)"; echo "$file" > "$out/source"; touch "$out/done"; break
    fi
    echo "failed $day"; cat "$out/scan.log"; sleep 20
  done
  echo "end $day $(date +%T)"
done < "$1"
echo ALLDONE $(date +%T)
