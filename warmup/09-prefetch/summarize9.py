import glob, re, statistics as st
from collections import defaultdict

REPEATS = 20
pat = re.compile(r"^(before|after)-n(\d+)-t(\d+)-(region|effect|stall)\.csv$")
data = defaultdict(list)     # (n, variant, event) -> list of per-trial values
running = defaultdict(list)  # (n, variant, event) -> percent running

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
            continue          # e.g. "<not counted>"
        ev = parts[2]
        data[(n, v, ev)].append(val)
        running[(n, v, ev)].append(float(parts[4]))

def stats(xs):
    med = st.median(xs)
    cv = st.stdev(xs) / st.mean(xs) * 100 if len(xs) > 1 and st.mean(xs) else 0
    return med, cv

events = ["cycles:u", "instructions:u", "cache-references:u", "cache-misses:u", "cycle_activity.stalls_l2_miss:u", "cycle_activity.stalls_l3_miss:u"]
sizes = sorted({k[0] for k in data})
print(f"{'n':>10} {'bytes':>9} {'event':20} {'before/elem':>12} {'after/elem':>12} {'change':>8} {'cv(b)':>7} {'cv(a)':>7} {'run%':>6}")
for n in sizes:
    elems = n * REPEATS
    for ev in events:
        b, a = data.get((n, "before", ev)), data.get((n, "after", ev))
        if not b or not a:
            continue
        mb, cvb = stats(b)
        ma, cva = stats(a)
        chg = (ma - mb) / mb * 100 if mb else float("nan")
        run = min(running[(n, "before", ev)] + running[(n, "after", ev)])
        size = f"{n*8/1024:.0f}K" if n*8 < 1024**2 else f"{n*8/1024**2:.0f}M"
        print(f"{n:>10} {size:>9} {ev:20} {mb/elems:12.4f} {ma/elems:12.4f} {chg:7.1f}% {cvb:6.2f}% {cva:6.2f}% {run:6.1f}")
    cb, ib = data.get((n, "before", "cycles:u")), data.get((n, "before", "instructions:u"))
    ca, ia = data.get((n, "after", "cycles:u")), data.get((n, "after", "instructions:u"))
    if cb and ib and ca and ia:
        print(f"{'':>10} {'':>9} {'IPC':20} {st.median(ib)/st.median(cb):12.2f} {st.median(ia)/st.median(ca):12.2f}")
    print()