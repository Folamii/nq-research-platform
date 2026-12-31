"""
Tests Jason Jets' double Bollinger entry and zone recovery exit. Rules and pass marks: jets_plan.md, written first.
    python jets_test.py path/to/long_daily.csv
"""
import sys

import numpy as np
import pandas as pd

FUNDS = ["QQQ", "SPY", "IWM", "DIA"]


def held(c):
    """1 on days whose close leaves us holding: close above the +1 band. Known at that close, earns the NEXT day."""
    return (c > c.rolling(20).mean() + c.rolling(20).std(ddof=0)).astype(int)


def run(c, cost):
    h = held(c).shift(1).fillna(0)          # decided yesterday, earns today
    buys = (h.diff() == 1).astype(int)
    return h, h * c.pct_change().fillna(0) - buys * cost, buys


def stats(r):
    eq = (1 + r).cumprod()
    return eq.iloc[-1], eq.iloc[-1] ** (252 / len(r)) - 1, (1 - eq / eq.cummax()).max()


def recovery(p):
    """Zone recovery on closing prices. Returns one row per finished trade."""
    c, on = p["Close"], held(p["Close"])
    rng = pd.concat([p["High"], c.shift()], axis=1).max(axis=1) - pd.concat([p["Low"], c.shift()], axis=1).min(axis=1)
    zone = rng.rolling(20).mean()
    out, pos = [], None
    for i in range(21, len(c)):
        x = c.iloc[i]
        if pos is None:
            if on.iloc[i] and not on.iloc[i - 1]:
                z = zone.iloc[i]
                pos = dict(z=z, top=x, low=x - z, side=1, legs=[(x, 1.0)], start=i, worst=0.0)
            continue
        z = pos["z"]
        net = sum(s * (x - e) for e, s in pos["legs"])
        pos["worst"] = min(pos["worst"], net)
        up, down = pos["top"] + 2 * z, pos["low"] - 2 * z
        if (pos["side"] == 1 and x >= up) or (pos["side"] == -1 and x <= down):
            out.append(dict(net=net / z, flips=len(pos["legs"]) - 1, big=max(abs(s) for _, s in pos["legs"]),
                            cost=pos["top"], worst=-pos["worst"], days=i - pos["start"]))
            pos = None
        elif (pos["side"] == 1 and x <= pos["low"]) or (pos["side"] == -1 and x >= pos["top"]):
            pos["side"] *= -1
            goal = up if pos["side"] == 1 else down
            now = sum(s * (goal - e) for e, s in pos["legs"])
            pos["legs"].append((x, (2 * z - now) / (goal - x)))
    return pd.DataFrame(out), pos


def main(path):
    d = pd.read_csv(path, parse_dates=["Date"]).set_index("Date")
    P = {f: d[d.Fund == f].sort_index() for f in FUNDS}
    rows, ex, good, tough = [], [], 0, 0
    print("TEST A, the entry")
    port, hold = {}, {}
    for f, p in P.items():
        c = p["Close"]
        h, r, b = run(c, .0005)
        r2 = run(c, .002)[1]
        ret = c.pct_change().fillna(0)
        a, s = stats(r), stats(ret)
        good += a[0] > 1
        tough += stats(r2)[0] > 1
        port[f], hold[f] = r, ret
        ex.append((ret - ret[h == 0].mean())[h == 1])
        print(f"{f} from {c.index[0].date()} to {c.index[-1].date()}: {b.sum()} trades, holding {h.mean():.0%} of days | $1,000 -> ${1000*a[0]:,.0f}, "
              f"{a[1]:.1%}/yr, drop {a[2]:.0%} | just holding ${1000*s[0]:,.0f}, {s[1]:.1%}/yr, drop {s[2]:.0%} | "
              f"day held {ret[h==1].mean():+.3%}, other day {ret[h==0].mean():+.3%} | at 0.2% cost ${1000*stats(r2)[0]:,.0f}")
    day = pd.concat(ex, axis=1).mean(axis=1).sort_index()
    t = day.mean() / day.std() * len(day) ** .5
    mid = day.index[0] + (max(p.index[-1] for p in P.values()) - day.index[0]) / 2
    h1, h2 = day[:mid].mean(), day[mid:].mean()
    A = stats(pd.DataFrame(port).dropna().mean(axis=1))
    H = stats(pd.DataFrame(hold).dropna().mean(axis=1))
    print(f"Four together: {A[1]:.1%}/yr, drop {A[2]:.0%}; holding {H[1]:.1%}/yr, drop {H[2]:.0%}")
    print(f"Lead per day held {day.mean():+.3%}, t {t:.2f}; first half {h1:+.3%}, second half {h2:+.3%} (split {mid.date()})")
    marks = [good >= 3, t > 2, h1 > 0 and h2 > 0, A[1] / A[2] > H[1] / H[2], tough >= 3]
    for n, m in enumerate(marks, 1):
        print("mark", n, "PASS" if m else "FAIL")
    print("RESULT:", "PASSED" if all(marks) else f"FAILED, {sum(marks)} of 5")
    print("\nTEST B, zone recovery (closing prices, no costs)")
    for f, p in P.items():
        o, left = recovery(p)
        w = o.loc[o.worst.idxmax()]
        print(f"{f}: {len(o)} trades, {(o.net > 0).mean():.0%} winners, most flips {o.flips.max()}, biggest position {o.big.max():.0f}x the first, "
              f"over 10x in {(o.big > 10).sum()} trades; deepest loss while waiting = {(o.worst/o.cost).max():.0%} of the first position's value, "
              f"typical win {(o.net * 0 + o.net).median():.1f} zones; longest {o.days.max()} days; open at end: {left is not None}")


if __name__ == "__main__":
    main(sys.argv[1])
