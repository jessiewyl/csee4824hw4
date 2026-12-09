import glob, re, statistics as st
from collections import defaultdict

N, R = 1048576, 20
d = defaultdict(list)
for f in glob.glob("*-th*-t*.csv"):
    m = re.match(r"^(before|after)-th(\d+)-t\d+-(region|effect)\.csv$", f)
    if not m: continue
    v, th = m.group(1), int(m.group(2))
    for line in open(f):
        p = line.strip().split(";")
        if line.startswith("#") or len(p) < 5: continue
        try: d[(th, v, p[2])].append(float(p[0]))
        except ValueError: pass

cv = lambda x: st.stdev(x) / st.mean(x) * 100 if len(x) > 1 and st.mean(x) else 0
print(f"{'threads':>7} {'event':20} {'before/incr':>12} {'after/incr':>12} {'change':>8} {'cv(b)':>7} {'cv(a)':>7}")
for th in sorted({k[0] for k in d}):
    per = N * th * R            # normalize by n × threads × repeats
    for ev in ["cycles:u", "instructions:u", "cache-references:u", "cache-misses:u"]:
        b, a = d.get((th, "before", ev)), d.get((th, "after", ev))
        if not b or not a: continue
        mb, ma = st.median(b), st.median(a)
        print(f"{th:>7} {ev:20} {mb/per:12.3f} {ma/per:12.3f} {(ma-mb)/mb*100:7.1f}% {cv(b):6.1f}% {cv(a):6.1f}%")
    print()