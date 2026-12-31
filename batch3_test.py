"""
Tests setups 11 to 15 from the videos on NQ, 2010 to October 2026. Rules and pass marks: batch3_plan.md, written first.
    python batch3_test.py
"""
import sys

import numpy as np
import pandas as pd

import levels_test as L

TICK, COST, DAYS5, BAR, DRAWS = .25, 1.0, 5 * 1380, .997, 1000


def joined(t):
    """All minutes in one line, with the jump at each contract change taken out."""
    t = t.reset_index(drop=True)
    new = t["contract"].ne(t["contract"].shift()) & (t.index > 0)
    jump = np.where(new, t["open"] - t["close"].shift(), 0.0)
    shift = np.nancumsum(jump[::-1])[::-1] - jump                  # later prices are the true ones; earlier ones move
    p = t[["open", "high", "low", "close"]].to_numpy(float) + shift[:, None]
    return pd.DatetimeIndex(t["timestamp"]), p


def candles(ts, p, minutes):
    """Candles of any length: open, high, low, close, and the first minute AFTER each candle."""
    key = ts.as_unit("ns").asi8 // (minutes * 60 * 10 ** 9)
    start = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    stop = np.r_[start[1:], len(p)]
    return np.column_stack([p[start, 0], np.maximum.reduceat(p[:, 1], start), np.minimum.reduceat(p[:, 2], start), p[stop - 1, 3]]), stop


def highs(x, k):
    """Turning points of x (highest of k on each side; the first of equals)."""
    s = pd.Series(x)
    return np.flatnonzero((s == s.rolling(2 * k + 1, center=True).max()) & (s > s.shift().rolling(k).max()))


def size(c):
    return pd.Series(c[:, 1] - c[:, 2]).rolling(14).mean().to_numpy()


def last_two(points, i, k):
    """The last two turning points already known at the close of candle i."""
    j = np.searchsorted(points, i - k, "right")
    return (points[j - 2], points[j - 1]) if j >= 2 else None


# Every setup below is written for buys and gets mirrored prices for sales. Each returns (minute, entry, stop, reward, last minute).

def sweep(ts, p):
    c4, e4 = candles(ts, p, 240)
    mean = pd.Series(c4[:, 3]).rolling(30).mean().to_numpy()
    minute, day = ts.hour * 60 + ts.minute, ts.normalize().asi8
    out = []
    for a in np.flatnonzero((minute >= 420) & np.r_[True, (minute[:-1] < 420) | (day[1:] != day[:-1])] & (minute < 480)):
        j = np.searchsorted(e4, a, "right") - 1
        if j < 30 or not p[a, 0] > mean[j]:
            continue
        b = a + int(np.argmax((minute[a:a + 400] >= 480) | (day[a:a + 400] != day[a])))
        z = a + int(np.argmax((minute[a:a + 600] >= 720) | (day[a:a + 600] != day[a])))
        past = np.arange(max(0, a - 800), a)
        gone = (ts[a] - ts[past]).total_seconds() / 60 - (minute[a] - 420)
        asia, london = past[(gone > 300) & (gone <= 780)], past[gone <= 300]
        if len(asia) < 100 or len(london) < 100 or b - a < 30 or z <= b:
            continue
        level = max(p[asia, 2].min(), p[london, 2].min())
        for q in range(4):
            m = np.flatnonzero((minute[a:b] - 420) // 15 == q) + a
            if len(m) and p[a:m[-1] + 1, 2].min() < level and p[m[-1], 3] > p[m[0], 0] and m[-1] + 1 < z:
                out.append((m[-1] + 1, p[m[-1] + 1, 0], p[a:m[-1] + 1, 2].min() - TICK, 2, z))
                break
    return out


def pullback(ts, p):
    c, e = candles(ts, p, 60)
    f, g = candles(ts, p, 5)
    line, wide = pd.Series(c[:, 3]).ewm(span=50, adjust=False).mean().to_numpy(), size(c)
    tops, lows, small = highs(c[:, 1], 3), highs(-c[:, 2], 3), highs(-f[:, 2], 2)
    out, used = [], set()
    for x, y in zip(small, small[1:]):
        now = y + 2
        i = np.searchsorted(e, g[now], "right") - 1                 # the last finished hourly candle
        if i < 60:
            continue
        hi, lo = last_two(tops, i, 3), last_two(lows, i, 3)
        if not hi or not lo or hi[0] in used or not (c[hi[1], 1] > c[hi[0], 1] and c[lo[1], 2] > c[lo[0], 2] and c[i, 3] > line[i]):
            continue
        zone_top, zone_low = c[hi[0], 1], max(c[hi[0], 0], c[hi[0], 3])
        if max(f[x, 2], f[y, 2]) > zone_top or min(f[x, 2], f[y, 2]) < zone_low - wide[i] or abs(f[x, 2] - f[y, 2]) > .25 * wide[i] or g[x] <= e[hi[1]]:
            continue
        neck = f[x:y + 1, 1].max()
        for k in range(now, min(y + 25, len(f) - 1)):
            if f[k, 2] < min(zone_low, f[x, 2], f[y, 2]) - TICK:
                break
            if f[k, 3] > neck:
                out.append((g[k], p[g[k], 0], min(zone_low, f[x, 2], f[y, 2]) - TICK, 2, g[k] + DAYS5))
                used.add(hi[0])
                break
    return out


def open_gap(ts, p):
    c, e = candles(ts, p, 15)
    mean = pd.Series(c[:, 3]).rolling(20).mean().to_numpy()
    minute, day = ts.hour * 60 + ts.minute, ts.normalize().asi8
    out = []
    for a in np.flatnonzero(minute == 570):
        j = np.searchsorted(e, a, "right") - 1
        b, z = np.searchsorted(ts, ts[a] + pd.Timedelta(minutes=90)), np.searchsorted(ts, ts[a] + pd.Timedelta(minutes=385))
        if j < 20 or not p[a, 0] > mean[j] or b - a < 80 or z - a < 300:
            continue
        x, top, turned = p[a:b], None, None
        for i in range(4, b - a):
            if x[i - 2, 1] > max(x[i - 4, 1], x[i - 3, 1]) and x[i - 2, 1] >= max(x[i - 1, 1], x[i, 1]):
                top = x[i - 2, 1]
            if turned is None and top is not None and x[i, 3] > top:
                turned = i
            if turned is not None and i >= turned and x[i, 2] - x[i - 2, 1] >= .0002 * abs(x[i, 3]):
                want, stop = (x[i, 2] + x[i - 2, 1]) / 2, x[i - 1, 2] - TICK
                hit = np.flatnonzero(x[i + 1:, 2] <= want - TICK)
                if len(hit) and want > stop:
                    out.append((a + i + 1 + hit[0], want, stop, 3, z))
                break
    return out


def bounce(ts, p):
    c, e = candles(ts, p, 15)
    lows, wide = highs(-c[:, 2], 3), size(c)
    s = pd.DataFrame(c)
    lo, hi = s[2].rolling(14).min(), s[1].rolling(14).max()
    k = (100 * (s[3] - lo) / (hi - lo).where(hi > lo)).rolling(3).mean().to_numpy()
    out = []
    for i in np.flatnonzero((k[1:] > 20) & (k[:-1] <= 20)) + 1:
        two = last_two(lows, i, 3)
        if not two or e[i] >= len(p) or not c[two[1], 2] > c[two[0], 2]:
            continue
        at = np.arange(two[0], i + 1)
        line = c[two[0], 2] + (c[two[1], 2] - c[two[0], 2]) / (two[1] - two[0]) * (at - two[0])
        if (c[at, 3] < line).any() or c[max(i - 4, 0):i + 1, 2].min() - line[-1] > .25 * wide[i]:
            continue
        out.append((e[i], p[e[i], 0], c[i - 4:i + 1, 2].min() - TICK, 2, e[i] + DAYS5))
    return out


def broken(ts, p):
    c, e = candles(ts, p, 60)
    tops, lows, wide = highs(c[:, 1], 3), highs(-c[:, 2], 3), size(c)
    out, used = [], set()
    for i in range(30, len(c) - 1):
        hi, lo = last_two(tops, i, 3), last_two(lows, i, 3)
        if not hi or not lo or hi in used or not (c[hi[1], 1] < c[hi[0], 1] and c[lo[1], 2] > c[lo[0], 2]):
            continue
        line = c[hi[0], 1] + (c[hi[1], 1] - c[hi[0], 1]) / (hi[1] - hi[0]) * (i - hi[0])
        if c[i, 3] >= line + .25 * wide[i]:
            used.add(hi)
            out.append((e[i], p[e[i], 0], line - .25 * wide[i], 2, e[i] + DAYS5))
    return out


def outcome(p, at, entry, stop, target, end, waiting):
    """Exit price of a buy. `waiting`: a waiting order filled inside minute `at`, which can then only be stopped, not reach the target."""
    x = p[at:min(end, len(p))]
    lose, win = x[:, 2] <= stop, x[:, 1] >= target
    if waiting:
        win[0] = False
    a, b = (int(np.argmax(v)) if v.any() else len(x) for v in (lose, win))
    if a == b == len(x):
        return x[-1, 3]
    return (min(stop, x[a, 0]) if a > 0 else stop) if a <= b else target


def flip(p):
    return -p[:, [0, 2, 1, 3]]


def run(ts, p, setup, spread, waiting=False, one=False, draws=DRAWS, seed=1):
    rng, rows, luck = np.random.default_rng(seed), [], []
    sides = {1: p, -1: flip(p)}
    found = sorted([(*t, s) for s, q in sides.items() for t in setup(ts, q)])
    free = 0
    for at, entry, stop, reward, end, side in found:
        q, risk = sides[side], entry - stop
        if risk <= 0 or at >= len(q) - 2 or (one and at < free):
            continue
        leave = outcome(q, at, entry, stop, entry + reward * risk, end, waiting)
        x = q[at:min(end, len(q))]
        over = (x[:, 2] <= stop) | (x[:, 1] >= entry + reward * risk)
        free = at + (int(np.argmax(over)) if over.any() else len(x)) + 1
        rows.append((ts[at], side, risk, reward, leave - entry))
        s = rng.integers(max(0, at - spread), min(len(q) - 2, at + spread), draws)
        w = end - at
        luck.append([(outcome(q, i, q[i, 0], q[i, 0] - risk, q[i, 0] + reward * risk, i + w, False) - q[i, 0] - COST) / risk for i in s])
    return pd.DataFrame(rows, columns=["day", "side", "risk", "ratio", "points"]), np.array(luck)


SETUPS = (("11. Session sweep", sweep, 60, False, False), ("12. Pullback to broken resistance", pullback, 3000, False, True), ("13. Open, change of character, gap", open_gap, 60, True, False),
          ("14. Trend line bounce with stochastic", bounce, 3000, False, True), ("15. Trend line break", broken, 3000, False, True))


def main(folder="."):
    ts, p = joined(L.load(folder))
    for name, setup, spread, waiting, one in SETUPS:
        k, luck = run(ts, p, setup, spread, waiting, one, draws=400)
        s = L.judge(k, luck)
        s["marks"][2] = s["beats"] >= BAR
        print(f"\n{name}: {'PASSED' if all(s['marks']) else 'DID NOT PASS'} ({sum(map(bool, s['marks']))} of 5)")
        print(f"  {s['trades']} trades, wins {s['wins']:.1%}, usual stop {k['risk'].median():.0f} points. {s['gross']:+.3f} R before costs, {s['net']:+.3f} R after, {s['double']:+.3f} R double.")
        print(f"  Score {s['score']:.2f}, beats {s['beats']:.1%} of random (their average {s['random']:+.3f} R). " + ", ".join(f"{a}-{b}: {e:+.3f}" for (a, b), e in zip(L.ERAS, s["eras"])), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
