#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 2 ]; then echo "usage: $0 TARGET_CPU COMPETITOR_CPU" >&2; exit 2; fi
target=$1
competitor=$2
# Start a fresh invocation for each trial. Terminate only our own child process.
taskset -c "$competitor" ./benchmark --n 1048576 --repeats 10000 > competitor.log &
worker=$!
trap 'kill "$worker" 2>/dev/null || true; wait "$worker" 2>/dev/null || true' EXIT
# Wait until the benchmark has produced output (its stream may be block buffered).
while [ ! -s competitor.log ]; do
    if ! kill -0 "$worker" 2>/dev/null; then echo "Competitor failed or exited before target" >&2; exit 1; fi
    sleep 0.01
done
case "${MEASURE:-0}" in
  0) taskset -c "$target" ./benchmark --n 1048576 --repeats 20 ;;
  1) taskset -c "$target" sudo perf stat -x ';' -o "${PERF_OUTPUT:-target.csv}" \
       -e "${PERF_EVENTS:-cycles:u,instructions:u,context-switches,cpu-migrations}" \
       -- ./benchmark --n 1048576 --repeats 20 ;;
  region) taskset -c "$target" ../perf-region.sh ./benchmark --n 1048576 --repeats 20 ;;
  *) echo "MEASURE must be 0, 1, or region" >&2; exit 2 ;;
esac
if ! kill -0 "$worker" 2>/dev/null; then
    echo "Competitor ended too soon; discard this trial" >&2
    exit 1
fi
