"""
Tests the 9 and 15 EMA scalp on NQ, 2010 to October 2026. Rules and pass marks: ema_plan.md, written first.
    python ema_test.py
"""
import sys

import numpy as np
import pandas as pd

import ict_test as I
import levels_test as L
from levels_test import COST, TICK

FIRST, LAST, BAR = I.OPEN + 15, I.OPEN + 330, .993


def average(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def signals(b):
    """(minute to trade, side, stop) from finished 5-minute candles."""
    c = b.reshape(-1, 5, 4)
    o, h, l, k = c[:, 0, 0], c[:, :, 1].max(1), c[:, :, 2].min(1), c[:, -1, 3]
    fast, slow = average(k, 9), average(k, 15)
    before = np.r_[k[0], k[:-1]]
    size = pd.Series(np.maximum(h, before) - np.minimum(l, before)).rolling(14).mean().to_numpy()
    out = []
    for i in range((FIRST - 5) // 5, LAST // 5):
        body, span, part = k[i] - o[i], h[i] - l[i], None
        for side in (1, -1):
            if side * (fast[i] - slow[i]) <= 0 or side * (slow[i] - slow[i - 5]) < .58 * size[i]:
                continue
            touch = l[i] <= fast[i] if side > 0 else h[i] >= fast[i]
            if not touch or side * (k[i] - fast[i]) <= 0 or side * (k[i] - slow[i]) <= 0 or span <= 0:
                continue
            tail = min(o[i], k[i]) - l[i] if side > 0 else h[i] - max(o[i], k[i])
            place = (k[i] - l[i]) / span if side > 0 else (h[i] - k[i]) / span
            pin = tail >= 2 * abs(body) and place >= 2 / 3
            cover = side * body > 0 and side * (k[i - 1] - o[i - 1]) < 0 and side * (k[i] - o[i - 1]) >= 0 and side * (o[i] - k[i - 1]) <= 0
            big = side * body >= .6 * span and span >= size[i]
            if pin or cover or big:
                out.append(((i + 1) * 5, side, l[i] - TICK if side > 0 else h[i] + TICK))
    return out


def run(days, cube, seed=1):
    rng, rows, luck = np.random.default_rng(seed), [], []
    for day, b in zip(days, cube):
        free = 0
        for at, side, stop in signals(b):
            entry = b[at, 0]
            risk = side * (entry - stop)
            if at < free or risk <= 0:
                continue
            target = entry + side * 2 * risk
            leave = L.play(b, at, side, stop, target, I.END)
            hit = (b[at:I.END, 2] <= stop) | (b[at:I.END, 1] >= target) if side > 0 else (b[at:I.END, 1] >= stop) | (b[at:I.END, 2] <= target)
            free = at + int(np.argmax(hit)) + 1 if hit.any() else I.END
            rows.append((day, side, risk, 2.0, side * (leave - entry)))
            starts, cache = rng.integers(FIRST, LAST + 1, L.DRAWS), {}
            for s in np.unique(starts):
                p = b[s, 0]
                cache[s] = side * (L.play(b, s, side, p - side * risk, p + side * 2 * risk, I.END) - p)
            luck.append(np.array([cache[s] for s in starts], dtype=np.float32))
    k = pd.DataFrame(rows, columns=["day", "side", "risk", "ratio", "points"])
    return k, (np.array(luck) - COST) / k["risk"].to_numpy()[:, None]


def main(folder="."):
    days, cube = I.nights(L.load(folder))
    L.DRAWS = 1000
    k, luck = run(days, cube)
    s = L.judge(k, luck)
    s["marks"][2] = s["beats"] >= BAR
    print(f"{len(days)} sessions\n9 and 15 EMA scalp: {'PASSED' if all(s['marks']) else 'DID NOT PASS'} ({sum(s['marks'])} of 5)")
    print(f"  {s['trades']} trades, {s['a_year']:.0f} a year. Wins {s['wins']:.1%}. Usual stop {k['risk'].median():.0f} points.")
    print(f"  Average: {s['gross']:+.3f} R before costs, {s['net']:+.3f} R after, {s['double']:+.3f} R with double costs. Random entries {s['random']:+.3f} R.")
    print(f"  Score {s['score']:.2f}. Beats {s['beats']:.1%} of random entries. Worst stretch {s['worst']:.0f} R.")
    print("  " + ", ".join(f"{a}-{b}: {e:+.3f} R" for (a, b), e in zip(L.ERAS, s["eras"])))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
