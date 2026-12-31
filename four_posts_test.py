"""
Tests strategies from four X posts. Rules and pass marks: four_posts_plan.md, written before this was run.
    python four_posts_test.py [folder with free_archive and exam_prices] [long_daily.csv]
"""
import os
import sys

import numpy as np
import pandas as pd

import levels_test as L

DRAWS = 1000


def wilder(x, n):
    return x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def true_range(p):
    c = p["Close"].shift()
    return pd.concat([p["High"] - p["Low"], (p["High"] - c).abs(), (p["Low"] - c).abs()], axis=1).max(axis=1)


def atr(p, n=14):
    return wilder(true_range(p), n)


def rsi(c, n=14):
    d = c.diff()
    up, down = wilder(d.clip(lower=0), n), wilder(-d.clip(upper=0), n)
    return 100 * up / (up + down)


def adx(p, n=14):
    up, down = p["High"].diff(), -p["Low"].diff()
    a = atr(p, n)
    plus, minus = 100 * wilder(up.where((up > down) & (up > 0), 0.), n) / a, 100 * wilder(down.where((down > up) & (down > 0), 0.), n) / a
    return wilder(100 * (plus - minus).abs() / (plus + minus), n)


def mcginley(c, n=14):
    c = c.to_numpy()
    m = np.empty(len(c))
    m[0] = c[0]
    for i in range(1, len(c)):
        m[i] = m[i - 1] + (c[i] - m[i - 1]) / (.6 * n * (c[i] / m[i - 1]) ** 4)
    return m


def supertrend(p, n=10, k=3):
    """1 when the price is above the line, -1 below."""
    mid, a, c = ((p["High"] + p["Low"]) / 2).to_numpy(), atr(p, n).to_numpy(), p["Close"].to_numpy()
    side, up, down = np.zeros(len(c)), np.nan, np.nan
    for i in range(len(c)):
        if np.isnan(a[i]):
            continue
        top, low = mid[i] + k * a[i], mid[i] - k * a[i]
        if np.isnan(up):
            up, down, side[i] = low, top, 1
            continue
        new_up = max(low, up) if c[i - 1] > up else low
        new_down = min(top, down) if c[i - 1] < down else top
        side[i] = (-1 if c[i] < new_up else 1) if side[i - 1] > 0 else (1 if c[i] > new_down else -1)
        up, down = new_up, new_down
    return side


def stack(p):
    """Davidd's stack: 1 buy, -1 sell, 0 nothing. Also the two exit signals and the stop distance."""
    c = p["Close"]
    m = mcginley(c)
    slope = np.r_[0, np.diff(m)]
    wide = 4 * c.rolling(20).std(ddof=0) / c.rolling(20).mean()
    on = ((adx(p) > 25) & (wide > wide.rolling(20).mean())).to_numpy()
    r, s, k = rsi(c).to_numpy(), supertrend(p), c.to_numpy()
    side = np.where(on & (k > m) & (slope > 0) & (s > 0) & (r > 50), 1, np.where(on & (k < m) & (slope < 0) & (s < 0) & (r < 50), -1, 0))
    return side, (c < p["Low"].rolling(20).min().shift()).to_numpy(), (c > p["High"].rolling(20).max().shift()).to_numpy(), 1.5 * atr(p).to_numpy()


def quant(p):
    c = p["Close"]
    gap = c.ewm(span=20, adjust=False).mean() - c.ewm(span=50, adjust=False).mean()
    cross = (gap > 0) & (gap.shift() <= 0) & (p["Volume"] > 1.5 * p["Volume"].rolling(20).mean().shift())
    return cross.astype(int).to_numpy(), (gap < 0).to_numpy(), np.zeros(len(c), bool), 2 * atr(p).to_numpy()


def breakout(p):
    c = p["Close"]
    v = c.pct_change().rolling(5).std()
    quiet = (v.rolling(30).rank(pct=True) <= .15).shift(fill_value=False)
    go = quiet & (c > p["High"].rolling(5).max().shift()) & (p["Volume"] > p["Volume"].rolling(20).mean())
    return go.astype(int).to_numpy(), np.zeros(len(c), bool), np.zeros(len(c), bool), np.full(len(c), np.nan)


def play(p, signal, first=0, long_only=True, reward=None, days=None, last_ok=None):
    """Trades as (entry candle, exit candle, side, entry, exit). Entries and signal exits fill at the next open."""
    side, out_long, out_short, dist = signal
    o, h, l, c = (p[x].to_numpy() for x in ("Open", "High", "Low", "Close"))
    ends = np.zeros(len(c), bool) if last_ok is None else last_ok       # last candle of a contract: be out at its close
    rows, i, n = [], first, len(c)
    while i < n - 1:
        s = side[i]
        if s == 0 or (long_only and s < 0) or ends[i]:
            i += 1
            continue
        at, entry = i + 1, o[i + 1]
        stop = entry - s * dist[i] if np.isfinite(dist[i]) else -s * np.inf
        goal = entry + s * reward * dist[i] if reward else s * np.inf
        j, leave = at, None
        while leave is None:
            if j > at and ((out_long if s > 0 else out_short)[j - 1] or (days and j - at >= days)):
                leave = o[j]
            elif s * (o[j] - stop) <= 0 and j > at:
                leave = o[j]
            elif (l[j] <= stop) if s > 0 else (h[j] >= stop):
                leave = stop
            elif (h[j] >= goal) if s > 0 else (l[j] <= goal):
                leave = max(goal, o[j]) if s > 0 else min(goal, o[j])
            elif ends[j] or j == n - 1:
                leave = c[j]
            else:
                j += 1
        rows.append((at, j, s, entry, leave))
        i = j if j > i else j + 1                                # the exit candle's own close may give the next signal
    return rows


def verdict(name, k, luck, by_month=True):
    """k: day, group, gross, cost, held."""
    net, day = k["gross"] - k["cost"], pd.DatetimeIndex(k["day"])
    x = net.groupby(day.to_period("M")).mean() if by_month else net
    score, t = x.mean() / x.std() * len(x) ** .5, net.mean() / net.std() * len(net) ** .5
    early, late, double = net[day.year < 2018].mean(), net[day.year >= 2018].mean(), (net - k["cost"]).mean()
    beats = (net.mean() > luck).mean()
    marks = [net.mean() > 0, score >= 2.5, beats >= .997, early > 0 and late > 0, double > 0]
    print(f"\n{name}: {'PASSED' if all(marks) else 'DID NOT PASS'} ({sum(map(bool, marks))} of 5: {' '.join('yes' if m else 'NO' for m in marks)})")
    print(f"  {len(k)} trades, wins {(net > 0).mean():.0%}, held {k['held'].mean():.1f} candles. Average {k['gross'].mean():+.3%} before costs, {net.mean():+.3%} after, {double:+.3%} double. Score {score:.2f}. Beats {beats:.1%} of random ({luck.mean():+.3%}).")
    print(f"  To 2017 {early:+.3%}, from 2018 {late:+.3%}. Worst trade {net.min():.1%}.")
    path = np.r_[1, (1 + net.groupby(day.normalize()).sum() / k["group"].nunique()).cumprod()]
    drop = (1 - path / np.maximum.accumulate(path)).max()
    pf = net[net > 0].sum() / -net[net < 0].sum()
    print(f"  The posts' gates: {len(k)} trades, profit factor {pf:.2f}, worst drop {drop:.0%}, t {t:.2f}: {'all met' if len(k) >= 100 and pf > 1.1 and drop < .2 and t > 3 else 'not met'}")
    for g, y in net.groupby(k["group"]):
        print(f"    {g}: {len(y)} trades, {y.mean():+.3%}")
    return marks


def market(name, prices, rule, cost, seed=1, **how):
    rng, rows, luck = np.random.default_rng(seed), [], []
    for g, p in prices.items():
        first = max(int(np.searchsorted(p.index, pd.Timestamp("2009-01-01"))), 100)
        o, n, price = p["Open"].to_numpy(), len(p), p["Real"].to_numpy() if "Real" in p else None
        ends = p["End"].to_numpy() if "End" in p else None
        for a, b, s, x, y in play(p, rule(p), first, last_ok=ends, **how):
            fee = cost if price is None else cost / price[a]
            rows.append((p.index[a], g if price is None else ("long" if s > 0 else "short"), s * (y / x - 1), fee, b - a))
            q = rng.integers(first, n - (b - a) - 1, DRAWS)
            luck.append(s * (o[q + b - a + (b == a)] / o[q] - 1) - fee)
    k = pd.DataFrame(rows, columns=["day", "group", "gross", "cost", "held"])
    return k, verdict(name, k, np.array(luck).mean(0), price is None)


def pairs(prices, cost=.001, days=5, seed=1):
    rng, rows, luck = np.random.default_rng(seed), [], []
    for other in ("QQQ", "IWM", "DIA"):
        a, b = prices["SPY"].align(prices[other], join="inner", axis=0)
        r = np.log(a["Close"] / b["Close"])
        z = ((r - r.rolling(20).mean()) / r.rolling(20).std()).to_numpy()
        x, y, n = a["Open"].to_numpy(), b["Open"].to_numpy(), len(r)
        first = i = int(np.searchsorted(r.index, pd.Timestamp("2009-01-01")))
        while i < n - 2:
            if abs(z[i]) <= 2.2:
                i += 1
                continue
            s, at = -np.sign(z[i]), i + 1
            j = at + 1
            while j < n - 1 and j - at < days and -s * z[j - 1] > 0:
                j += 1
            rows.append((r.index[at], "SPY-" + other, s * ((x[j] / x[at] - 1) - (y[j] / y[at] - 1)), cost, j - at))
            q = rng.integers(first, n - 6, DRAWS)
            luck.append(s * ((x[q + j - at] / x[q] - 1) - (y[q + j - at] / y[q] - 1)) - cost)
            i = j
    k = pd.DataFrame(rows, columns=["day", "group", "gross", "cost", "held"])
    return k, verdict("24. Pairs", k, np.array(luck).mean(0))


def hourly(folder):
    """One-hour NQ candles. Contract changes are smoothed by ratio, so no trade earns the jump between contracts."""
    t = L.load(folder)
    g = t.groupby([t["timestamp"].dt.floor("h"), "contract"], sort=False)
    p = g.agg(Open=("open", "first"), High=("high", "max"), Low=("low", "min"), Close=("close", "last"), Volume=("volume", "sum")).reset_index()
    p = p.sort_values(["timestamp", "Volume"]).drop_duplicates("timestamp", keep="last").set_index("timestamp")
    new = p["contract"] != p["contract"].shift()
    new.iloc[0] = False
    ratio = (p["Close"].shift() / p["Open"]).where(new, 1.).cumprod()
    p["Real"], p["End"] = p["Open"], new.shift(-1, fill_value=False)
    for x in ("Open", "High", "Low", "Close"):
        p[x] = p[x] * ratio
    return p, int(new.sum())


def main(folder, daily):
    d = pd.read_csv(daily, parse_dates=["Date"])
    d = d[d["Date"] <= "2026-12-23"]
    prices = {f: x.set_index("Date").sort_index().drop(columns="Fund") for f, x in d.groupby("Fund")}
    eight = {f: prices[f] for f in ("QQQ", "SPY", "IWM", "DIA", "EFA", "EEM", "TLT", "GLD")}
    nq, rolls = hourly(folder)
    print(f"NQ: {len(nq)} one-hour candles, {nq.index[0]} to {nq.index[-1]}, {rolls} contract changes")
    market("22a. Full stack, daily funds", eight, stack, .0005)
    market("22b. Full stack, NQ one-hour", {"NQ": nq}, stack, 1., long_only=False)
    market("23. Quant example, NQ one-hour", {"NQ": nq}, quant, 1., reward=3)
    pairs(prices)
    market("25. Volatility breakout, daily funds", eight, breakout, .0005, days=5)


if __name__ == "__main__":
    main(*(sys.argv[1:] or (".", os.path.join("..", "qqq-trading", "long_daily.csv"))))
