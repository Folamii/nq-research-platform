"""
Tests two ICT setups on NQ, 2010 to October 2026. Rules and pass marks: ict_plan.md, written before this was run.
    python ict_test.py
"""
import sys

import numpy as np
import pandas as pd

import levels_test as L
from levels_test import COST, TICK

OPEN, END, BAR = 930, 1315, .992                      # minute 0 is 6:00 pm; 930 is 9:30 am; 1315 is 3:55 pm


def nights(t):
    """6:00 pm to 4:00 pm sessions with a nearly full day part."""
    ts = t["timestamp"] - pd.Timedelta(hours=18)
    day, minute = ts.dt.normalize(), (ts.dt.hour * 60 + ts.dt.minute).to_numpy()
    k = minute < 1320
    t, day, minute = t[k], day[k], minute[k]
    names, row = np.unique(day.to_numpy(), return_inverse=True)
    cube = np.full((len(names), 1320, 4), np.nan)
    cube[row, minute] = t[["open", "high", "low", "close"]].to_numpy(float)
    one = pd.Series(t["contract"].to_numpy()).groupby(row).nunique().to_numpy() == 1
    seen = np.isfinite(cube[:, :, 3])
    good = one & (seen[:, OPEN:].mean(1) > .9) & seen[:, END - 30:].any(1) & (seen[:, :OPEN].sum(1) > 200)
    cube, names = cube[good], names[good]
    close = pd.DataFrame(cube[:, :, 3].T).ffill().bfill().to_numpy().T
    for i in range(3):
        cube[:, :, i] = np.where(np.isfinite(cube[:, :, i]), cube[:, :, i], close)
    cube[:, :, 3] = close
    return pd.DatetimeIndex(names) + pd.Timedelta(days=1), cube


def fill(b, start, last, side, price):
    """First minute from `start`, before `last`, that trades one tick past the waiting order."""
    x = b[start:last, 2] <= price - TICK if side > 0 else b[start:last, 1] >= price + TICK
    return start + int(np.argmax(x)) if x.any() else None


def silver_bullet(b):
    for i in range(OPEN + 32, OPEN + 90):              # third candle of the gap; the first is at 10:00 or later
        need = .0002 * b[i, 3]
        for side, near, far in ((1, b[i, 2], b[i - 2, 1]), (-1, b[i, 1], b[i - 2, 2])):
            if side * (near - far) >= need:
                stop = b[i - 2, 2] - TICK if side > 0 else b[i - 2, 1] + TICK
                at = fill(b, i + 1, OPEN + 90, side, near)
                return None if at is None else (at, side, near, stop)
    return None


def model_2022(b):
    top, bottom = b[:OPEN, 1].max(), b[:OPEN, 2].min()
    c = b[OPEN - 30:OPEN + 210].reshape(-1, 5, 4)      # 5-minute candles from 9:00
    h, l, close = c[:, :, 1].max(1), c[:, :, 2].min(1), c[:, -1, 3]
    best = None
    for side, extreme, passed in ((-1, h, h > top), (1, -l, -l > -bottom)):
        far, at_far = None, None                       # the top (or bottom) since the overnight level was passed
        for i in range(6, len(c)):
            if passed[i] and i < 24 and (far is None or extreme[i] > far):
                far, at_far = extreme[i], i
            elif far is not None and extreme[i] > far:
                if i >= 24:
                    break
                far, at_far = extreme[i], i
            if far is None or i - at_far > 12 or i - at_far < 1:
                continue
            need = .0002 * close[i]
            gap = l[i - 2] - h[i] if side < 0 else l[i] - h[i - 2]
            before = l[at_far - 3:at_far].min() if side < 0 else h[at_far - 3:at_far].max()
            if gap >= need and side * (close[i] - before) > 0:
                near = h[i] if side < 0 else l[i]
                stop = far + TICK if side < 0 else -far - TICK
                made = OPEN - 30 + (i + 1) * 5
                at = fill(b, made, OPEN + 210, side, near)
                if at is not None and not (b[made:at, 1].max(initial=-1e9) >= stop if side < 0 else b[made:at, 2].min(initial=1e9) <= stop):
                    if best is None or at < best[0]:
                        best = (at, side, near, stop)
                break
    return best


def result(b, at, side, entry, stop, target):
    """The filling minute can only stop it out, never reach the target."""
    if (b[at, 2] <= stop) if side > 0 else (b[at, 1] >= stop):
        return stop
    rest = np.vstack([np.full(4, b[at, 3]), b[at + 1:END]])
    return L.play(rest, 1, side, stop, target, len(rest))


def run(days, cube, setup, first, last, seed=1):
    rng, rows, luck = np.random.default_rng(seed), [], []
    for day, b in zip(days, cube):
        t = setup(b)
        if t is None:
            continue
        at, side, entry, stop = t
        risk = side * (entry - stop)
        points = side * (result(b, at, side, entry, stop, entry + side * 2 * risk) - entry)
        rows.append((day, side, risk, 2.0, points))
        starts = rng.integers(first, last, L.DRAWS)
        cache = {s: side * (L.play(b, s, side, b[s, 0] - side * risk, b[s, 0] + side * 2 * risk, END) - b[s, 0]) for s in np.unique(starts)}
        luck.append([(cache[s] - COST) / risk for s in starts])
    return pd.DataFrame(rows, columns=["day", "side", "risk", "ratio", "points"]), np.array(luck)


def main(folder="."):
    days, cube = nights(L.load(folder))
    print(f"{len(days)} sessions, {days[0]:%b %Y} to {days[-1]:%b %Y}")
    for name, setup, first, last in (("Silver Bullet", silver_bullet, OPEN + 33, OPEN + 90), ("2022 model", model_2022, OPEN + 15, OPEN + 210)):
        k, luck = run(days, cube, setup, first, last)
        s = L.judge(k, luck)
        s["marks"][2] = s["beats"] >= BAR
        print(f"\n{name}: {'PASSED' if all(s['marks']) else 'DID NOT PASS'} ({sum(s['marks'])} of 5)")
        print(f"  {s['trades']} trades, {s['a_year']:.0f} a year. Wins {s['wins']:.1%}. Usual stop {k['risk'].median():.0f} points.")
        print(f"  Average: {s['gross']:+.3f} R before costs, {s['net']:+.3f} R after, {s['double']:+.3f} R with double costs. Random entries {s['random']:+.3f} R.")
        print(f"  Score {s['score']:.2f}. Beats {s['beats']:.1%} of random entries. Worst stretch {s['worst']:.0f} R.")
        print("  " + ", ".join(f"{a}-{b}: {e:+.3f} R" for (a, b), e in zip(L.ERAS, s["eras"])))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
