"""
Tests break-and-retest and the "Little Rizzy". Rules and pass marks: retest_plan.md, written before this was run.
    python retest_test.py [nq-research folder] [qqq-trading folder]
"""
import os
import sys

import numpy as np
import pandas as pd

import ict_test as I
import levels_test as L
from levels_test import TICK

O, LAST, BAR = I.OPEN, I.OPEN + 330, .995


def retest(b, high, low, first):
    """The day's first break-and-retest as (minute, side, entry, stop), or None. `first`: the first candle that may break."""
    c = b[O - 75:LAST].reshape(-1, 5, 4)                          # 15 candles before the open, for the average size
    o, h, l, k = c[:, 0, 0], c[:, :, 1].max(1), c[:, :, 2].min(1), c[:, -1, 3]
    size = pd.Series(h - l).rolling(14).mean().to_numpy()
    far = {1: None, -1: None}
    for i in range(first, len(c)):
        for side, level in ((1, high), (-1, low)):
            beyond, body = side * (k[i] - level) > 0, side * (k[i] - o[i]) > 0
            edge = l[i] if side > 0 else h[i]
            if far[side] is None:
                if beyond and body and h[i] - l[i] >= size[i] and side * (k[i - 1] - level) <= 0:
                    far[side] = edge if side * (edge - level) > 0 else level
                continue
            if not beyond:
                far[side] = None
                continue
            far[side] = min(far[side], edge) if side > 0 else max(far[side], edge)
            if side * (edge - level) <= 0 and body:
                at = O - 75 + (i + 1) * 5
                entry, stop = b[at, 0], far[side] - side * TICK
                if side * (entry - stop) > 0:
                    return at, side, entry, stop
    return None


def nq(folder):
    t = L.load(folder)
    r = t[(t["timestamp"].dt.hour >= 10) & (t["timestamp"].dt.hour < 16)]
    contract = r.groupby(r["timestamp"].dt.normalize())["contract"].last()
    days, cube = I.nights(t)
    yesterday = {}
    for i in range(1, len(days)):
        if (days[i] - days[i - 1]).days <= 4 and contract.get(days[i]) == contract.get(days[i - 1]):
            yesterday[i] = (cube[i - 1, O:, 1].max(), cube[i - 1, O:, 2].min())
    return days, cube, yesterday


def intraday(days, cube, setup, seed=1):
    rng, rows, luck = np.random.default_rng(seed), [], []
    for i, (day, b) in enumerate(zip(days, cube)):
        t = setup(i, b)
        if t is None:
            continue
        at, side, entry, stop = t
        risk = side * (entry - stop)
        rows.append((day, side, risk, 2.0, side * (L.play(b, at, side, stop, entry + side * 2 * risk, I.END) - entry)))
        starts = rng.integers(O + 10, LAST + 1, L.DRAWS)
        cache = {s: side * (L.play(b, s, side, b[s, 0] - side * risk, b[s, 0] + side * 2 * risk, I.END) - b[s, 0]) for s in np.unique(starts)}
        luck.append([(cache[s] - L.COST) / risk for s in starts])
    return pd.DataFrame(rows, columns=["day", "side", "risk", "ratio", "points"]), np.array(luck)


def rizzy(p, cost=.0005, draws=1000, seed=1):
    """p: daily Open, High, Low, Close of one fund. One row per trade: day, side, percent before costs, R before costs, risk, random percents."""
    o, h, l, c = (p[x].to_numpy(float) for x in ("Open", "High", "Low", "Close"))
    n, mean, rows, free = len(c), p["Close"].rolling(20).mean().to_numpy(), [], 0
    rng = np.random.default_rng(seed)
    for side in (-1, 1):
        a, z = (h, l) if side < 0 else (-l, -h)                    # seen from the short side; buys are mirrored
        O_, C_, M_ = (o, c, mean) if side < 0 else (-o, -c, -mean)
        turn = [i for i in range(3, n - 3) if a[i] == a[i - 3:i + 4].max() and (a[i] > a[i - 3:i]).all()]
        free = 0
        for x, y in zip(turn, turn[1:]):
            e = y + 4                                             # known after the close of y + 3, traded at the next open
            if e >= n or e < free or not a[y] < a[x] or not C_[x] > M_[x] and not a[x] > M_[x] or y - x < 2:
                continue
            line = lambda i: a[x] + (a[y] - a[x]) / (y - x) * (i - x)
            low = x + 1 + int(np.argmin(z[x + 1:y])) if y - x > 1 else x
            target, entry = z[low] - (line(low) - z[low]), O_[e]
            if not C_[y + 3] < line(y + 3) or not target < entry < line(e):
                continue
            out, stop_at = C_[min(e + 59, n - 1)], min(e + 59, n - 1)
            for i in range(e, min(e + 60, n)):
                if z[i] <= target:
                    out, stop_at = (min(target, O_[i]) if i > e else target), i
                    break
                if C_[i] > line(i) and i + 1 < n:
                    out, stop_at = O_[i + 1], i + 1
                    break
            base = abs(entry)
            risk, reach, held = line(e) - entry, entry - target, stop_at - e
            free = stop_at + 1
            s = rng.integers(max(20, e - 250), min(n - 61, e + 250), draws)
            pct = []
            for q in s:                                           # random days: same side, same distances in percent, up to 60 days
                w = abs(O_[q])
                up, down = O_[q] + risk / base * w, O_[q] - reach / base * w
                win = np.argmax(z[q:q + 60] <= down) if (z[q:q + 60] <= down).any() else 99
                lose = np.argmax(C_[q:q + 60] > up) if (C_[q:q + 60] > up).any() else 99
                end = down if win <= lose and win < 99 else O_[q + lose + 1] if lose < 99 else C_[q + 59]
                pct.append((O_[q] - end) / w)
            rows.append((p.index[e], side, (entry - out) / base, risk / base, held, pct))
    return rows


def report(name, ok, s):
    print(f"\n{name}: {'PASSED' if all(ok) else 'DID NOT PASS'} ({sum(map(bool, ok))} of 5)\n{s}")


def main(nq_folder=".", qqq_folder=os.path.join("..", "qqq-trading")):
    days, cube, yesterday = nq(nq_folder)
    first = lambda b: (b[O:O + 5, 1].max(), b[O:O + 5, 2].min())
    for name, setup in (("8. Yesterday's high or low, break and retest", lambda i, b: retest(b, *yesterday[i], 15) if i in yesterday else None),
                        ("9. Opening range, break and retest", lambda i, b: retest(b, *first(b), 16))):
        k, luck = intraday(days, cube, setup)
        s = L.judge(k, luck)
        s["marks"][2] = s["beats"] >= BAR
        report(name, s["marks"], f"  {s['trades']} trades, wins {s['wins']:.1%}, usual stop {k['risk'].median():.0f} points. {s['gross']:+.3f} R before costs, {s['net']:+.3f} R after, {s['double']:+.3f} R double.\n"
               f"  Score {s['score']:.2f}, beats {s['beats']:.1%} of random (their average {s['random']:+.3f} R). " + ", ".join(f"{a}-{b}: {e:+.3f}" for (a, b), e in zip(L.ERAS, s["eras"])))
    q = pd.read_csv(os.path.join(qqq_folder, "qqq_daily.csv"), parse_dates=["Date"]).set_index("Date")
    f = pd.read_csv(os.path.join(qqq_folder, "funds_daily.csv"), parse_dates=["Date"])
    rows = [(n, *r) for n, p in {"QQQ": q, **{x: f[f["Fund"] == x].set_index("Date") for x in ("SPY", "IWM", "DIA")}}.items() for r in rizzy(p.dropna())]
    k = pd.DataFrame(rows, columns=["fund", "day", "side", "gross", "risk", "held", "luck"])
    cost, luck = .0005, np.array(k["luck"].tolist()).mean(0)
    net = k["gross"] - cost
    month = net.groupby(k["day"].dt.to_period("M")).mean()
    era = net[k["day"].dt.year < 2011].mean(), net[k["day"].dt.year >= 2011].mean()
    score, beats = month.mean() / month.std() * len(month) ** .5, (k["gross"].mean() > luck).mean()
    report('10. The "Little Rizzy"', [net.mean() > 0, score >= 2.5, beats >= BAR, min(era) > 0, (net - cost).mean() > 0],
           f"  {len(k)} trades, wins {(net > 0).mean():.1%}, held {k['held'].median():.0f} days. Average {net.mean():+.2%} after costs. Score {score:.2f}, beats {beats:.1%} of random (their average {luck.mean():+.2%}).\n"
           f"  Before 2011 {era[0]:+.2%}, after {era[1]:+.2%}. Buys {net[k['side'] > 0].mean():+.2%} ({(k['side'] > 0).sum()}), sales {net[k['side'] < 0].mean():+.2%} ({(k['side'] < 0).sum()}).")


if __name__ == "__main__":
    main(*sys.argv[1:])
