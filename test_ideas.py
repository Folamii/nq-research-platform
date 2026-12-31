"""Checks ideas.py with made-up prices. Run: python test_ideas.py"""
import os, tempfile
import numpy as np
import pandas as pd
import ideas as i

HERE = os.path.dirname(os.path.abspath(__file__))
def check(name, ok): print("PASS" if ok else "FAIL", name); assert ok, name

def day(points, base=1000.0):         # {minute: price}, joined by steps
    p, now = np.zeros(390), base
    for m in range(390): now = points.get(m, now); p[m] = now
    o = np.r_[p[0], p[:-1]]
    return np.c_[o, np.maximum(o, p), np.minimum(o, p), p]

b = day({10: 1005, 370: 1008})
check("last half hour: up morning buys, +3 minus cost", i.last_half_hour(b, 1000, []) == [2.0])
check("last half hour: down morning shorts", i.last_half_hour(day({10: 995, 370: 998}), 1000, []) == [-4.0])
check("last half hour: emergency stop", abs(i.last_half_hour(day({10: 1005, 365: 980}), 1000, [])[0] + 11.05) < 1e-6)
b = day({0: 1010, 50: 1020}); b[0] = 1010
check("gap up is followed to 11:00", i.follow_the_gap(b, 1000, []) == [9.0])
b = day({0: 1010, 50: 1004}); b[0] = 1010
check("gap stop is halfway back", i.follow_the_gap(b, 1000, []) == [-6.0])
check("a small gap is ignored", i.follow_the_gap(day({}), 998, []) == [])
rng = {0: 1000, 5: 1010, 10: 990, 15: 1000}
check("failed break up trades down to the other side", i.failed_breakout(day({**rng, 35: 1012, 38: 1005, 60: 985}), 1000, []) == [14.0])
check("failed break: stop at the furthest point", i.failed_breakout(day({**rng, 35: 1012, 38: 1005, 60: 1015}), 1000, []) == [-8.0])
check("a break that keeps going is left alone", i.failed_breakout(day({**rng, 35: 1012, 50: 1030}), 1000, []) == [])
past = [np.full(390, .002)] * 14
check("unusual move: joins, then holds to 16:00", i.unusual_move(day({20: 1005, 200: 1009}), 1000, past) == [3.0])
check("unusual move: leaves when it fades", i.unusual_move(day({20: 1003, 119: 1001.5}), 1000, past) == [-2.5])
check("unusual move: stop at 0.25%", abs(i.unusual_move(day({20: 1005, 100: 1001}), 1000, past)[0] + 3.5125) < 1e-9)
check("unusual move: waits for 14 days of history", i.unusual_move(day({20: 1005}), 1000, past[:5]) == [])

def world(edge, seed=5):
    r, folder, last = np.random.default_rng(seed), tempfile.mkdtemp(), 5000.0
    for y in range(2008, 2021):
        out = []
        for d in pd.bdate_range(f"{y}-01-01", f"{y}-12-31"):
            step = r.normal(0, 1.2, 390); step[0] += r.normal(0, 25)
            if edge: step[360:] += np.sign(step[:30].sum()) * .35      # plant idea 1
            p = last + np.cumsum(step); o = np.r_[p[0], p[:-1]]; last = p[-1]
            if last < 2500: last = 5000.0
            out.append(pd.DataFrame({"timestamp": pd.date_range(d + pd.Timedelta(minutes=570), periods=390, freq="min"),
                "open": o, "high": np.maximum(o, p) + .5, "low": np.minimum(o, p) - .5, "close": p, "volume": 1}))
        pd.concat(out).to_parquet(f"{folder}/nq_{y}.parquet")
    return folder
i.print = lambda *x, **k: None
out = os.path.join(tempfile.mkdtemp(), "r.csv")
f = world(False); days = i.full_days(f)
check("never reads 2020 or later", max(d for d, _, _ in days).year == 2019)
check("random prices: nothing passes", not any(r["pass"] for r in i.main(f, out)))
r = i.main(world(True), out)
# idea 2 also holds into the last half hour, so it can fairly pick up the same pattern
check("a planted pattern is found", r[0]["pass"] and not r[2]["pass"] and not r[3]["pass"])

from backtest import load_bars
bars = load_bars(os.path.join(HERE, "nq_1m.csv")).between_time("09:30", "15:59")
n = 0
for d, g in bars.groupby(bars.index.date):
    if len(g) == 390:
        b = g[["Open", "High", "Low", "Close"]].to_numpy(float); n += 1
        for rule in i.IDEAS.values(): assert all(np.isfinite(rule(b, b[0, 0] * .99, past)))
check(f"runs on your own real data ({n} full days)", n > 15)
print("\nALL IDEA TESTS PASSED")
