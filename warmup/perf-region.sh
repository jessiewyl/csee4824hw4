#!/usr/bin/env bash
# Run from an experiment directory, e.g. ../perf-region.sh ./before --n 1048576.
set -euo pipefail
if [ "$#" -eq 0 ]; then echo "usage: $0 PROGRAM [ARGS...]" >&2; exit 2; fi
if [ "$(uname -s)" != Linux ]; then echo "perf measurements require Linux" >&2; exit 1; fi
command -v perf >/dev/null
region_dir=$(mktemp -d)
trap 'rm -f "$region_dir/control" "$region_dir/ack"; rmdir "$region_dir"' EXIT
mkfifo "$region_dir/control" "$region_dir/ack"
# Hold both ends open while perf and the benchmark initialize, avoiding open-order deadlocks.
exec 3<>"$region_dir/control"
exec 4<>"$region_dir/ack"
export LAB_PERF_CONTROL="$region_dir/control"
export LAB_PERF_ACK="$region_dir/ack"
# PERF_EVENTS may contain an event group, e.g. '{cycles:u,instructions:u}'.
# CloudLab requires elevated perf access. Preserve only the benchmark's control
# and worker-placement variables; event/output settings are expanded below.
perf_command=(perf)
if [ "$(id -u)" -ne 0 ]; then
  perf_command=(sudo --preserve-env=LAB_PERF_CONTROL,LAB_PERF_ACK,LAB_WORKER_CPUS perf)
fi
"${perf_command[@]}" stat --delay=-1 --control="fifo:$LAB_PERF_CONTROL,$LAB_PERF_ACK" \
  -x ';' -o "${PERF_OUTPUT:-perf-region.csv}" \
  -e "${PERF_EVENTS:-cycles:u,instructions:u}" -- "$@"
