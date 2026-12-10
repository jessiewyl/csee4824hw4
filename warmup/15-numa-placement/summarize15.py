import glob, re, math, statistics as st
from collections import defaultdict

N, R = 8388608, 20
LINES = math.ceil(N / 8) * R
d = defaultdict(list)
for f in glob.glob("node-*-t*.csv"):
    m = re.match(r"^node-(\d+)-(region|cache|numa)-t\d+\.csv$", f)
    if not m: continue
    for line in open(f):
        p = line.strip().split(";")
        if line.startswith("#") or len(p) < 5: continue
        try: d[(m.group(1), p[2])].append(float(p[0]))
        except ValueError: pass

nodes = sorted({k[0] for k in d})
cv = lambda x: st.stdev(x) / st.mean(x) * 100 if len(x) > 1 and st.mean(x) else 0
print(f"{'event':44}" + "".join(f"{'node '+n:>18}" for n in nodes) + "   (per accessed line [CV])")
for ev in sorted({k[1] for k in d}):
    row = f"{ev:44}"
    for n in nodes:
        x = d.get((n, ev))
        row += f"{st.median(x)/LINES:11.4f} [{cv(x):3.0f}%]" if x else f"{'-':>18}"
    print(row)
for n in nodes:
    c, i = d.get((n, "cycles:u")), d.get((n, "instructions:u"))
    if c and i: print(f"IPC node {n}: {st.median(i)/st.median(c):.2f}")