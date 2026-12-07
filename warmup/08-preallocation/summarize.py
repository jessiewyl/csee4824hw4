import re, sys, glob, statistics as st
from collections import defaultdict

d = sys.argv[1] if len(sys.argv) > 1 else "results/n1048576"
data = defaultdict(list)          # (variant, event) -> values, one per trial
pat = re.compile(r"^\s*([\d,\.]+)\s+(?:msec\s+)?([\w\-:]+)")

for f in sorted(glob.glob(f"{d}/*-proc-*-t*.txt")):
    variant = f.split("/")[-1].split("-")[0]
    for line in open(f):
        m = pat.match(line)
        if m and not line.strip().startswith("#"):
            try:
                data[(variant, m.group(2))].append(float(m.group(1).replace(",", "")))
            except ValueError:
                pass

events = sorted({e for _, e in data})
print(f"{'event':22}{'before mean':>16}{'after mean':>16}{'change':>9}{'cv(b)':>8}{'cv(a)':>8}")
for e in events:
    b, a = data.get(("before", e), []), data.get(("after", e), [])
    if not b or not a:
        continue
    mb, ma = st.mean(b), st.mean(a)
    cvb = st.stdev(b) / mb * 100 if len(b) > 1 and mb else 0
    cva = st.stdev(a) / ma * 100 if len(a) > 1 and ma else 0
    chg = (ma - mb) / mb * 100 if mb else float("nan")
    print(f"{e:22}{mb:16,.0f}{ma:16,.0f}{chg:8.1f}%{cvb:7.2f}%{cva:7.2f}%")

for v in ("before", "after"):
    c, i = data.get((v, "cycles:u")), data.get((v, "instructions:u"))
    if c and i:
        print(f"IPC {v}: {st.mean(i) / st.mean(c):.2f}")