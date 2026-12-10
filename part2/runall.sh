#!/bin/bash
# Run every algorithm x type x distribution x size and append to results/<MACHINE>/results.csv.
# Usage (from the sorting/ folder):
#   MACHINE=c220g5 CPU=2 ./scripts/runall.sh
# Optional overrides: SIZES="256 16384" TYPES="u32" DISTS="uniform dups" ./scripts/runall.sh
set -euo pipefail
cd "$(dirname "$0")"

MACHINE=${MACHINE:-$(hostname -s)}
CPU=${CPU:-2}
SIZES=${SIZES:-"256 16384 1048576 16777216"}
TYPES=${TYPES:-"u32 f32 rec"}
DISTS=${DISTS:-"uniform nearly dups longtail reverse allequal"}
SEED=${SEED:-12345}
ALGOS=(stable_sort spreadsort heapsort)

make -s
OUT=results/$MACHINE
mkdir -p "$OUT"
CSV=$OUT/results.csv

# Record the machine and build (once per run).
{
  echo "== date";      date
  echo "== cpu";       lscpu
  echo "== caches";    lscpu -C 2>/dev/null || true
  echo "== numa";      numactl -H 2>/dev/null || true
  echo "== os";        head -2 /etc/os-release; uname -r
  echo "== compiler";  g++ --version | head -1
  echo "== build";     make -B -n
  echo "== pinned cpu"; echo "$CPU"
  echo "== thp";       cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null || true
} > "$OUT/machine.txt" 2>&1

[ -f "$CSV" ] || ./sorting --header > "$CSV"

round=0
for n in $SIZES; do
  # Small inputs: sort many copies per timed region so each measurement is long enough.
  if   (( n <= 1024 ));    then BATCH=2000; T=20
  elif (( n <= 65536 ));   then BATCH=20;   T=20
  elif (( n <= 2000000 )); then BATCH=1;    T=10
  else                          BATCH=1;    T=5
  fi
  for type in $TYPES; do
    for dist in $DISTS; do
      # Rotate the algorithm order so no algorithm always runs first.
      for k in 0 1 2; do
        algo=${ALGOS[$(( (k + round) % 3 ))]}
        echo "[$(date +%T)] n=$n type=$type dist=$dist algo=$algo"
        taskset -c "$CPU" ./sorting --algo "$algo" --type "$type" --dist "$dist" \
          --n "$n" --trials "$T" --batch "$BATCH" --seed "$SEED" >> "$CSV"
      done
      round=$((round + 1))
    done
  done
done
echo "Done: $CSV"