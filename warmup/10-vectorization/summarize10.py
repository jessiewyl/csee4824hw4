import glob, re, statistics as st
from collections import defaultdict

REPS = {2048: 5000, 1048576: 20, 10000000: 5}
pat = re.compile(r"^(before|after)-n(\d+)-t(\d+)-(region|effect)\.csv$")
data = defaultdict(list)
for f in glob.glob("*.csv"):
    m = pat.match(f)
    if not m: continue
    v, n = m.group(1), int(m.group(2))
    for line in open(f):
        p = line.strip().split(";")
        if line.startswith("#") or len(p) < 5: continue
        try: data[(n, v, p[2])].append(float(p[0]))
        except ValueError: pass

def med_cv(xs):
    m = st.median(xs)
    return m, (st.stdev(xs) / st.mean(xs) * 100 if len(xs) > 1 else 0)

print(f"{'n':>9} {'event':20} {'before/elem':>12} {'after/elem':>12} {'change':>8} {'cv(b)':>7} {'cv(a)':>7}")
for n in sorted({k[0] for k in data}):
    per = n * REPS[n]
    for ev in ["cycles:u", "instructions:u", "cache-references:u", "cache-misses:u"]:
        b, a = data.get((n, "before", ev)), data.get((n, "after", ev))
        if not b or not a: continue
        mb, cb = med_cv(b); ma, ca = med_cv(a)
        print(f"{n:>9} {ev:20} {mb/per:12.4f} {ma/per:12.4f} {(ma-mb)/mb*100:7.1f}% {cb:6.2f}% {ca:6.2f}%")
    print()