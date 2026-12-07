#!/usr/bin/env bash
set -euo pipefail
if [ "$(uname -s)" != Linux ]; then
  echo "This helper requires Linux CPU and NUMA topology interfaces." >&2
  exit 1
fi
printf 'Allowed CPUs: '; grep Cpus_allowed_list /proc/self/status | awk '{print $2}'
printf 'Allowed memory nodes: '; awk '/Mems_allowed_list/ {print $2}' /proc/self/status
echo 'Topology:'
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
echo 'NUMA memory:'
if command -v numactl >/dev/null 2>&1; then numactl --hardware; else echo 'numactl unavailable'; fi
printf '\nSMT sibling lists (use only CPUs in the allowed set above):\n'
for path in /sys/devices/system/cpu/cpu[0-9]*/topology/thread_siblings_list; do
  cpu=${path%/topology/thread_siblings_list}; cpu=${cpu##*cpu}; echo "CPU $cpu: $(cat "$path")"
done | sort -V
