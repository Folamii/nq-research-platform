"""Checks nq_prices.py with made-up prices. Run: python test_nq_prices.py"""
import os
import tempfile

import pandas as pd

import nq_prices as N

os.chdir(tempfile.mkdtemp())
T = lambda s: pd.Timestamp(s, tz=N.EASTERN)


def bars(day, price, start="09:30", n=390):
    i = pd.date_range(f"{day} {start}", periods=n, freq="min", tz=N.EASTERN)
    c = [price * (1 + k / 1e5) for k in range(n)]
    return pd.DataFrame({"Open": c, "High": c, "Low": c, "Close": c}, i)


def ok(name, good):
    assert good, name
    print("PASS", name)


none, now = bars("2026-12-29", 1)[:0], T("2026-12-30 12:00")
bars("2026-12-29", 28000).tz_convert("UTC").to_csv("nq_1m.csv")
q = pd.concat([bars("2026-12-29", 700), bars("2026-12-30", 693, n=150)])
world = lambda real: lambda s, d: real if s == "NQ=F" else q
live = bars("2026-12-30", 27000, n=140)
ok("real futures prices are used when they arrive", N.fetch("1d", "x", now, world(live)) is live and not N.note and not os.path.exists(N.DAYS))
b = N.fetch("1d", "x", now, world(none))
ok("QQQ stands in, at the futures' size", abs(b["Close"].iloc[-150] - 27720) <= .25 and "QQQ" in N.note)
ok("the day is written down once", N.fetch("1d", "x", now, world(none)) is not None and open(N.DAYS).read() == "date,bot\n2026-12-30,x\n")
ok("futures prices stuck for an hour count as missing", len(N.fetch("1d", "x", now, world(bars("2026-12-30", 27000, n=30)))) == len(q))
q = q * 2
ok("the size is measured once and kept", abs(N.fetch("1d", "x", now, world(none))["Close"].iloc[-150] - 55440) <= .5)
ok("it doesn't ask for futures prices again right away", "QQQ" in N.note and N.fetch("1d", "x", now + pd.Timedelta(minutes=5), world(live)) is not live)
later = now + pd.Timedelta(minutes=11)
ok("real prices take over again", N.fetch("1d", "x", later, world(live)) is live and not N.note)
os.remove(N.RATIO)
q = pd.concat([bars("2026-12-29", 700), bars("2026-12-30", 693)]); q.iloc[:200] *= 1.02
try:
    N.fetch("1d", "x", now, world(none)); bad = False
except ValueError:
    bad = True
ok("QQQ is refused if it didn't move with the futures", bad)
print("\nALL PRICE TESTS PASSED")
