"""
Tests the four "levels" setups from the Fit Mom Trader video on NQ, 2010 to October 2026.
The rules and pass marks are in video_plan.md, written before this was run.   python levels_test.py
"""
import os
import sys

import numpy as np
import pandas as pd

COST, TICK, DRAWS = 1.0, .25, 1000
SETUPS = ("Failed breakout, New York", "Trend continuation, New York", "Failed breakout, Tokyo", "Trend continuation, Tokyo")
ERAS = ((2010, 2015), (2016, 2020), (2021, 2026))


def load(folder="."):
    parts = [pd.read_parquet(os.path.join(folder, d, f"nq_{y}.parquet")) for y in range(2010, 2027)
             for d in (("free_archive",) if y < 2020 else ("exam_prices",))]
    t = pd.concat(parts, ignore_index=True)
    return t.sort_values("timestamp", kind="stable").drop_duplicates("timestamp")


def sessions(t, start, minutes):
    """One row of minutes for each session. Quiet minutes keep the last price. Mostly empty sessions are left out."""
    ts = t["timestamp"] - pd.Timedelta(minutes=start)
    day, minute = ts.dt.normalize(), (ts.dt.hour * 60 + ts.dt.minute).to_numpy()
    k = minute < minutes
    t, day, minute = t[k], day[k], minute[k]
    names, row = np.unique(day.to_numpy(), return_inverse=True)
    cube = np.full((len(names), minutes, 5), np.nan)
    cube[row, minute] = t[["open", "high", "low", "close", "volume"]].to_numpy(float)
    contracts = pd.Series(t["contract"].to_numpy()).groupby(row).nunique().to_numpy()
    seen = np.isfinite(cube[:, :, 3])
    good = seen[:, 0] & (seen.mean(1) > .8) & seen[:, -30:].any(1) & (contracts == 1)
    cube, names = cube[good], names[good]
    close = pd.DataFrame(cube[:, :, 3].T).ffill().to_numpy().T
    for i in range(3):
        cube[:, :, i] = np.where(np.isfinite(cube[:, :, i]), cube[:, :, i], close)
    cube[:, :, 3], cube[:, :, 4] = close, np.nan_to_num(cube[:, :, 4])
    return pd.DatetimeIndex(names), cube


def play(bars, at, side, stop, target, end):
    """Enter at the open of minute `at`. Returns the exit price. Stop first if a minute touches both."""
    for i in range(at, end):
        o, h, l = bars[i, 0], bars[i, 1], bars[i, 2]
        if side > 0:
            if l <= stop:
                return min(o, stop) if i > at else stop
            if h >= target:
                return target
        else:
            if h >= stop:
                return max(o, stop) if i > at else stop
            if l <= target:
                return target
    return bars[end - 1, 3]


def find(bars, hour, last, kind):
    """The session's one trade as (entry minute, side, stop, target), or None. Only finished candles are used."""
    top, bottom = bars[:hour, 1].max(), bars[:hour, 2].min()
    mid, size = (top + bottom) / 2, top - bottom
    if size <= 0:
        return None
    first, end = bars[0, 0], bars[hour - 1, 3]
    trend = 1 if end > first and end > mid else -1 if end < first and end < mid else 0
    value = np.cumsum(bars[:, :3].mean(1) * 0 + (bars[:, 1] + bars[:, 2] + bars[:, 3]) / 3 * bars[:, 4])
    volume = np.maximum(np.cumsum(bars[:, 4]), 1)
    out = {1: None, -1: None}                                   # 1: below the range (a buy), -1: above it (a sale)
    for a in range(hour, last, 5):
        b = a + 5
        h, l, c = bars[a:b, 1].max(), bars[a:b, 2].min(), bars[b - 1, 3]
        if kind == "failed":
            for side, beyond, inside in ((1, l < bottom, c > bottom), (-1, h > top, c < top)):
                if beyond and out[side] is None:
                    out[side] = [a, l if side > 0 else h]
                if out[side]:
                    out[side][1] = min(out[side][1], l) if side > 0 else max(out[side][1], h)
                    if inside:
                        start, far = out[side]
                        out[side] = None
                        entry, stop = bars[b, 0], far - side * TICK
                        if b - start <= 30 and side * (mid - entry) > 0 and side * (entry - stop) > 0:
                            return b, side, stop, mid
        elif trend:
            near = abs(value[b - 1] / volume[b - 1] - mid) <= .15 * size
            if near and l <= mid <= h and trend * (c - mid) > 0:
                k = max(a - 10, 0)
                stop = bars[k:b, 2].min() - TICK if trend > 0 else bars[k:b, 1].max() + TICK
                target, entry = (top if trend > 0 else bottom), bars[b, 0]
                if trend * (target - entry) > 0 and trend * (entry - stop) > 0:
                    return b, trend, stop, target
    return None


def run(days, cube, hour, last, end, kind, seed=1):
    rng, rows, luck = np.random.default_rng(seed), [], []
    for day, bars in zip(days, cube):
        t = find(bars, hour, last, kind)
        if t is None:
            continue
        at, side, stop, target = t
        entry = bars[at, 0]
        risk, reward = abs(entry - stop), abs(target - entry)
        points = side * (play(bars, at, side, stop, target, end) - entry)
        rows.append((day, side, risk, reward / risk, points))
        starts = rng.integers(hour + 5, last + 1, DRAWS)
        cache = {s: side * (play(bars, s, side, bars[s, 0] - side * risk, bars[s, 0] + side * reward, end) - bars[s, 0]) for s in np.unique(starts)}
        luck.append([(cache[s] - COST) / risk for s in starts])
    k = pd.DataFrame(rows, columns=["day", "side", "risk", "ratio", "points"])
    return k, np.array(luck)


def judge(k, luck):
    r, r2 = (k["points"] - COST) / k["risk"], (k["points"] - 2 * COST) / k["risk"]
    year = pd.DatetimeIndex(k["day"]).year
    era = [r[(year >= a) & (year <= b)].mean() for a, b in ERAS]
    score = r.mean() / r.std() * np.sqrt(len(r))
    beats = (r.mean() > luck.mean(0)).mean()
    marks = [r.mean() > 0, score >= 2.5, beats >= .9875, era[2] > 0 and sum(e > 0 for e in era) >= 2, r2.mean() > 0]
    return dict(trades=len(r), a_year=len(r) / 16.4, wins=(r > 0).mean(), gross=(k["points"] / k["risk"]).mean(), net=r.mean(), score=score, beats=beats,
                eras=era, double=r2.mean(), ratio=k["ratio"].median(), random=luck.mean(), worst=(r.cumsum() - r.cumsum().cummax()).min(), marks=marks)


def main(folder="."):
    t = load(folder)
    ny, tokyo = sessions(t, 570, 386), sessions(t, 1080, 481)
    print(f"{len(ny[0])} New York sessions, {len(tokyo[0])} Tokyo sessions, {t['timestamp'].iloc[0]:%b %Y} to {t['timestamp'].iloc[-1]:%b %Y}")
    keep = {}
    for i, name in enumerate(SETUPS):
        (days, cube), hour, last, end = (ny, 60, 330, 385) if i < 2 else (tokyo, 120, 360, 480)
        k, luck = run(days, cube, hour, last, end, "failed" if i % 2 == 0 else "trend")
        s = keep[name] = judge(k, luck)
        print(f"\n{name}: {'PASSED' if all(s['marks']) else 'DID NOT PASS'} ({sum(s['marks'])} of 5)")
        print(f"  {s['trades']} trades, {s['a_year']:.0f} a year. Wins {s['wins']:.1%}. Usual target {s['ratio']:.2f} times the risk.")
        print(f"  Average: {s['gross']:+.3f} R before costs, {s['net']:+.3f} R after, {s['double']:+.3f} R with double costs. Random entries {s['random']:+.3f} R.")
        print(f"  Score {s['score']:.2f}. Beats {s['beats']:.1%} of random entries. Worst stretch {s['worst']:.0f} R.")
        print("  " + ", ".join(f"{a}-{b}: {e:+.3f} R" for (a, b), e in zip(ERAS, s["eras"])))
    return keep


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
