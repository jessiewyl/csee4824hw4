import glob, re, math, statistics as st
from collections import defaultdict

N, R = 1048576, 100
LINES = math.ceil(N / 8) * R          # accessed lines, per the README
d = defaultdict(list)

for f in glob.glob("*-sched-t*.txt") + glob.glob("*-proc-t*.txt"):
    mode = f.split("-")[0]
    for line in open(f):
        m = re.match(r"\s*([\d,\.]+)\s+(?:msec\s+)?([\w\-:]+)", line)
        if m and not line.strip().startswith("#"):
            try: d[(mode, "proc " + m.group(2))].append(float(m.group(1).replace(",", "")))
            except ValueError: pass
for f in glob.glob("*-region-t*.csv"):
    mode = f.split("-")[0]
    for line in open(f):
        p = line.strip().split(";")
        if line.startswith("#") or len(p) < 5: continue
        try: d[(mode, "region " + p[2])].append(float(p[0]))
        except ValueError: pass

print(f"{'measure':28}{'unrestricted':>16}{'pinned':>16}{'cv(u)':>8}{'cv(p)':>8}")
for key in sorted({k[1] for k in d}):
    u, p = d.get(("unrestricted", key)), d.get(("pinned", key))
    if not u or not p: continue
    cv = lambda x: st.stdev(x) / st.mean(x) * 100 if len(x) > 1 and st.mean(x) else 0
    print(f"{key:28}{st.median(u):16,.2f}{st.median(p):16,.2f}{cv(u):7.1f}%{cv(p):7.1f}%")
for mode in ("unrestricted", "pinned"):
    c = d.get((mode, "region cycles:u"))
    if c: print(f"{mode} region cycles per accessed line: {st.median(c) / LINES:.3f}")