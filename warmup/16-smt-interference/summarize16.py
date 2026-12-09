import glob, re, math, statistics as st
from collections import defaultdict

N, R = 1048576, 20
LINES = math.ceil(N / 8) * R
d = defaultdict(list)
for f in glob.glob("*-t*.csv"):
    m = re.match(r"^(alone|sibling|other)-(region|cache)-t\d+\.csv$", f)
    if not m: continue
    for line in open(f):
        p = line.strip().split(";")
        if line.startswith("#") or len(p) < 5: continue
        try: d[(m.group(1), p[2])].append(float(p[0]))
        except ValueError: pass

cv = lambda x: st.stdev(x) / st.mean(x) * 100 if len(x) > 1 and st.mean(x) else 0
print(f"{'event':20}{'alone':>14}{'sibling':>14}{'other':>14}   (per accessed line; CV in brackets)")
for ev in ["cycles:u", "instructions:u", "cache-references:u", "cache-misses:u"]:
    row = f"{ev:20}"
    for mode in ("alone", "sibling", "other"):
        x = d.get((mode, ev))
        row += f"{st.median(x)/LINES:9.3f}[{cv(x):3.0f}%]" if x else f"{'-':>14}"
    print(row)
for mode in ("alone", "sibling", "other"):
    c, i = d.get((mode, "cycles:u")), d.get((mode, "instructions:u"))
    if c and i: print(f"IPC {mode}: {st.median(i)/st.median(c):.2f}")