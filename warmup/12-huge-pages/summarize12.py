import glob, re, math, statistics as st
from collections import defaultdict

REPEATS = 20
STRIDE = 512          # 4096-byte page / 8-byte element
pat = re.compile(r"^(before|after)-n(\d+)-t(\d+)-(region|effect|walk)\.csv$")
data = defaultdict(list)
running = defaultdict(list)

for f in glob.glob("*.csv"):
    m = pat.match(f)
    if not m:
        continue
    v, n = m.group(1), int(m.group(2))
    for line in open(f):
        if line.startswith("#") or not line.strip():
            continue
        parts = line.strip().split(";")
        if len(parts) < 5:
            continue
        try:
            val = float(parts[0])
        except ValueError:
            continue
        data[(n, v, parts[2])].append(val)
        running[(n, v, parts[2])].append(float(parts[4]))

def stats(xs):
    med = st.median(xs)
    cv = st.stdev(xs) / st.mean(xs) * 100 if len(xs) > 1 and st.mean(xs) else 0
    return med, cv

events = ["cycles:u", "instructions:u", "dTLB-loads:u", "dTLB-load-misses:u",
          "dtlb_load_misses.stlb_hit:u", "dtlb_load_misses.walk_completed:u",
          "dtlb_load_misses.walk_active:u"]
sizes = sorted({k[0] for k in data})
print(f"{'n':>10} {'pages':>7} {'event':34} {'before/page':>12} {'after/page':>12} {'change':>8} {'cv(b)':>7} {'cv(a)':>7} {'run%':>6}")
for n in sizes:
    pages = math.ceil(n / STRIDE)
    per = pages * REPEATS
    for ev in events:
        b, a = data.get((n, "before", ev)), data.get((n, "after", ev))
        if not b or not a:
            continue
        mb, cvb = stats(b)
        ma, cva = stats(a)
        chg = (ma - mb) / mb * 100 if mb else float("nan")
        run = min(running[(n, "before", ev)] + running[(n, "after", ev)])
        print(f"{n:>10} {pages:>7} {ev:34} {mb/per:12.4f} {ma/per:12.4f} {chg:7.1f}% {cvb:6.2f}% {cva:6.2f}% {run:6.1f}")
    cb, ib = data.get((n, "before", "cycles:u")), data.get((n, "before", "instructions:u"))
    ca, ia = data.get((n, "after", "cycles:u")), data.get((n, "after", "instructions:u"))
    if cb and ib and ca and ia:
        print(f"{'':>10} {'':>7} {'IPC':34} {st.median(ib)/st.median(cb):12.2f} {st.median(ia)/st.median(ca):12.2f}")
    print()