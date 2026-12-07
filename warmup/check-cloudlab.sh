#!/usr/bin/env bash
# Build and execute the examples on the actual teaching platform.
set -euo pipefail
cd "$(dirname "$0")"
if [ "$(uname -s)" != Linux ] || [ "$(uname -m)" != x86_64 ]; then
  echo 'Run this check on the CloudLab Linux x86_64 node.' >&2
  exit 1
fi
compiler=${CXX:-g++}
if "$compiler" -dM -E -x c++ /dev/null | grep '^#define __clang__' >/dev/null; then
  echo 'Select GCC for the PGO check, e.g. CXX=g++.' >&2
  exit 1
fi
make clean
make -j4 CXX="$compiler"
make -C 02-profile-guided-optimization pgo CXX="$compiler"
python3 - <<'PY'
from pathlib import Path
import re, subprocess
count = 0
for directory in sorted(Path('.').glob('[0-9][0-9]-*')):
    for n in (2, 257, 4096):
        for distribution in ('regular', 'random'):
            results = []
            for name in ('before', 'after', 'benchmark'):
                binary = directory / name
                if not binary.is_file():
                    continue
                output = subprocess.check_output([str(binary.resolve()), '--n', str(n),
                    '--repeats', '2', '--distribution', distribution], text=True)
                values = re.findall(r'checksum=(\d+)', output)
                assert len(values) == 2 and values[0] == values[1], (directory, output)
                results.append(values)
                count += 1
            assert results and all(value == results[0] for value in results), (directory, results)
    print(directory.name, 'PASS')
print(count, 'invocations passed; this is a build/correctness smoke check, not a performance study.')
PY
./topology_helper.sh
sudo perf --version
sudo perf stat -e cycles:u,instructions:u -- /bin/true
PERF_OUTPUT=region-check.csv ./perf-region.sh \
  ./13-cache-warming/before --n 1048576 --repeats 5
if grep -Eq '<not supported>|<not counted>' region-check.csv; then
  echo 'Scoped counters did not run; inspect region-check.csv.' >&2
  exit 1
fi
echo 'Build, PGO, execution, and scoped perf checks passed. Run the placement comparisons on verified topology.'
