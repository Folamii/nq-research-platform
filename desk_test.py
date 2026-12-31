"""
Tests the two trading ideas in the "trading desk" post on NQ. Rules and marks: desk_plan.md, written first.
    python desk_test.py
"""
import os
import sys

import numpy as np
import pandas as pd

import batch3_test as B
import final_exam
import levels_test as L
import weak_close_test as base


def scanner(minutes, volume):
    def find(ts, p):
        c, e = B.candles(ts, p, minutes)
        start = np.r_[0, e[:-1]]
        v = np.add.reduceat(volume, start)
        o, h, l, k = c.T
        before = np.r_[k[0], k[:-1]]
        atr = pd.Series(np.maximum(h, before) - np.minimum(l, before)).rolling(14).mean().to_numpy()
        mean = pd.Series(k).rolling(20).mean().to_numpy()
        usual = pd.Series(v).rolling(20).mean().shift(3).to_numpy()
        up = pd.Series((k > o).astype(int)).rolling(3).sum().to_numpy() == 3
        under = np.r_[[False] * 3, k[:-3] <= mean[:-3]]
        busy = pd.Series(v).rolling(3).max().to_numpy() > 2 * usual
        return [(e[i], p[e[i], 0], p[e[i], 0] - 2 * atr[i], 2, e[i] + B.DAYS5) for i in np.flatnonzero(up & under & (k > mean) & busy) if e[i] < len(p)]
    return find


def with_stop(days, contract, minutes, stop=2.0):
    """The weak-close rule with and without the stop. One row per night held: percent without, percent with."""
    t = base.nights(days, contract)
    size, last, rows = [], None, []
    for d, b, _ in days:
        seen = b[:base.CHECK]
        top, low = seen[:, 1].max(), seen[:, 2].min()
        size.append(max(top, last) - min(low, last) if last else top - low)
        last = b[-1, 3]
    atr = dict(zip([x[0] for x in days], pd.Series(size).rolling(14).mean()))
    ts, p = minutes
    t = t[t["ok"]]
    h = t[t["place"] < base.LIMIT]
    line, end, out = None, None, False
    for r in h.itertuples():
        if r.date != end:                                       # a new buy
            line, out, cost = r.price - stop * atr[r.date], False, base.COST
        elif out:                                               # stopped earlier in this hold; the check says weak, so it buys again
            line, out, cost = r.price - stop * atr[r.date], False, base.COST
        else:
            cost = 0
        end = r.until
        a = np.searchsorted(ts, np.datetime64(pd.Timestamp(r.date) + pd.Timedelta(minutes=570 + base.CHECK + 1)))
        z = np.searchsorted(ts, np.datetime64(pd.Timestamp(r.until) + pd.Timedelta(minutes=570 + base.CHECK + 1)))
        x, points = p[a:z], r.points
        hit = x[:, 2] <= line if np.isfinite(line) else np.zeros(len(x), bool)
        if hit.any():
            i = int(np.argmax(hit))
            points, out = min(line, x[i, 0]) - r.price, True
        rows.append((r.date, 0.0, (points - cost) / r.price * 100, out))
    k = pd.DataFrame(rows, columns=["date", "plain", "stopped", "hit"])
    k["plain"] = base.held(base.nights(days, contract))[1]["percent"].to_numpy()
    return k


def worst(x):
    path = np.r_[0, np.cumsum(x)]
    return (np.maximum.accumulate(path) - path).max()


def main(folder="."):
    t = L.load(folder)
    ts, p = B.joined(t)
    volume = t["volume"].to_numpy(float)
    for n, minutes in ((16, 15), (17, 60)):
        k, luck = B.run(ts, p, scanner(minutes, volume), 3000, False, True, draws=400)
        s = L.judge(k, luck)
        s["marks"][2] = s["beats"] >= B.BAR
        print(f"\n{n}. Scanner signal, {minutes}-minute candles: {'PASSED' if all(s['marks']) else 'DID NOT PASS'} ({sum(map(bool, s['marks']))} of 5)")
        print(f"  {s['trades']} trades, wins {s['wins']:.1%}. {s['gross']:+.3f} R before costs, {s['net']:+.3f} R after, {s['double']:+.3f} R double. Score {s['score']:.2f}, beats {s['beats']:.1%} of random ({s['random']:+.3f} R).")
        print("  " + ", ".join(f"{a}-{b}: {x:+.3f}" for (a, b), x in zip(L.ERAS, s["eras"])))
    raw = (t["timestamp"].to_numpy(), t[["open", "high", "low", "close"]].to_numpy(float))
    os.chdir(folder)
    early, late = base.load(), final_exam.load()
    print("\nThe weak-close rule with a 2-ATR stop")
    for name, data in (("2010-2019", early), ("2020-Oct 2026", late)):
        k = with_stop(*data, raw)
        a, b, x, y = k["plain"].sum(), k["stopped"].sum(), worst(k["plain"]), worst(k["stopped"])
        print(f"  {name}: {len(k)} nights, stopped {k['hit'].sum()} times. Total {b:+.1f}% against {a:+.1f}%. Worst stretch {y:.1f}% against {x:.1f}%. "
              f"Worst night {k['stopped'].min():.1f}% against {k['plain'].min():.1f}%. {'meets both' if b >= .9 * a and y <= .8 * x else 'does not meet both'}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
