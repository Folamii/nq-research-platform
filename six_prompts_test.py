"""
Tests the four strategies in the "6 prompts" post, and turns its Strategy Killer on our own rule.
Rules and pass marks: six_prompts_plan.md, written before this was run.
    python six_prompts_test.py [folder with free_archive and exam_prices] [long_daily.csv]
"""
import os
import sys

import numpy as np
import pandas as pd

import levels_test as L

COST, DRAWS = .0005, 1000


def rsi(c, n=2):
    d = c.diff()
    up, down = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 * up / (up + down)


def dip(p):
    """For each day: may buy, must sell, and the days a random entry may use."""
    c = p["Close"]
    calm = c > c.rolling(200).mean()
    return (rsi(c) < 10) & calm, c > c.rolling(5).mean(), calm


def squeeze(p):
    c = p["Close"]
    mid, wide = c.rolling(20).mean(), c.rolling(20).std(ddof=0)
    width = 4 * wide / mid
    tight = width <= width.rolling(126).min()
    recent = tight.shift().rolling(20).max() == 1
    return recent & (c > mid + 2 * wide) & (c.shift() <= (mid + 2 * wide).shift()), c < mid, c.notna()


def trades(p, rule, first):
    """(buy day, sell day) positions. Buys at the close of the signal, sells at the close of the exit signal."""
    buy, sell, _ = (x.to_numpy() for x in rule(p))
    out, i, n = [], int(np.searchsorted(p.index, pd.Timestamp(first))), len(p)
    while i < n - 1:
        if buy[i]:
            j = i + 1
            while j < n - 1 and not sell[j]:
                j += 1
            out.append((i, j))
            i = j
            if buy[j] and not sell[j]:
                continue
        i += 1
    return out


def fund_test(prices, funds, rule, name, first="2009-01-01", seed=1):
    rng, rows, luck = np.random.default_rng(seed), [], []
    for f in funds:
        p = prices[f]
        c, fine = p["Close"].to_numpy(), np.flatnonzero(rule(p)[2].to_numpy() & (p.index >= first))
        for i, j in trades(p, rule, first):
            rows.append((p.index[i], f, c[j] / c[i] - 1, j - i))
            s = rng.choice(fine[fine < len(c) - (j - i)], DRAWS)
            luck.append(c[s + j - i] / c[s] - 1)
    k = pd.DataFrame(rows, columns=["day", "fund", "gross", "held"])
    net, luck = k["gross"] - COST, np.array(luck).mean(0)
    month = net.groupby(k["day"].dt.to_period("M")).mean()
    early, late = net[k["day"] < "2018-01-01"].mean(), net[k["day"] >= "2018-01-01"].mean()
    score, beats = month.mean() / month.std() * len(month) ** .5, (k["gross"].mean() > luck).mean()
    marks = [net.mean() > 0, score >= 2.5, beats >= .997, early > 0 and late > 0, (net - COST).mean() > 0]
    print(f"\n{name}: {'PASSED' if all(marks) else 'DID NOT PASS'} ({sum(map(bool, marks))} of 5: {' '.join('yes' if m else 'NO' for m in marks)})")
    print(f"  {len(k)} trades, wins {(net > 0).mean():.0%}, held {k['held'].mean():.1f} days. Average {net.mean():+.3%} after costs. Score {score:.2f}. Beats {beats:.1%} of random (their average {luck.mean() - COST:+.3%}).")
    print(f"  2009-2017 {early:+.3%}, 2018-2026 {late:+.3%}. Worst trade {net.min():.1%}.")
    for f in funds:
        c = prices[f]["Close"][prices[f].index >= first]
        x = net[k["fund"] == f]
        path = (1 + x).cumprod()
        years = (c.index[-1] - c.index[0]).days / 365.25
        print(f"    {f}: {len(x)} trades, {path.iloc[-1] ** (1 / years) - 1:+.1%} a year in the market {k.loc[k['fund'] == f, 'held'].sum() / len(c):.0%} of the time; holding {(c.iloc[-1] / c.iloc[0]) ** (1 / years) - 1:+.1%} a year")
    return k, marks


def range_breaker(folder):
    ny, cube = L.sessions(L.load(folder), 570, 386)
    rng, rows, luck = np.random.default_rng(1), [], []
    for day, b in zip(ny, cube):
        top, low = b[:30, 1].max(), b[:30, 2].min()
        up, down = b[30:385, 1] > top, b[30:385, 2] < low
        i, j = (30 + int(np.argmax(x)) if x.any() else 999 for x in (up, down))
        if i == j or top <= low:                                  # no break, or both sides in the same minute (can't tell which was first)
            continue
        side, at = (1, i) if i < j else (-1, j)
        entry = max(top, b[at, 0]) if side > 0 else min(low, b[at, 0])
        stop = low if side > 0 else top
        risk = side * (entry - stop)
        far = side * 1e9
        rows.append((day, side, risk, 9., side * (L.play(b, at + 1, side, stop, far, 385) - entry) if at < 384 else side * (b[at, 3] - entry)))
        s = rng.integers(30, 330, DRAWS)
        cache = {q: side * (L.play(b, q, side, b[q, 0] - side * risk, far, 385) - b[q, 0]) for q in np.unique(s)}
        luck.append([(cache[q] - L.COST) / risk for q in s])
    k = pd.DataFrame(rows, columns=["day", "side", "risk", "ratio", "points"])
    s = L.judge(k, np.array(luck))
    s["marks"][2] = s["beats"] >= .997
    print(f"\n19. Range Breaker: {'PASSED' if all(s['marks']) else 'DID NOT PASS'} ({sum(map(bool, s['marks']))} of 5)")
    print(f"  {s['trades']} trades, wins {s['wins']:.1%}. {s['gross']:+.3f} R before costs, {s['net']:+.3f} R after, {s['double']:+.3f} R double. Score {s['score']:.2f}, beats {s['beats']:.1%} of random ({s['random']:+.3f} R).")
    print("  " + ", ".join(f"{a}-{b}: {x:+.3f}" for (a, b), x in zip(L.ERAS, s["eras"])))


def drop(r):
    path = np.r_[1, (1 + np.asarray(r)).cumprod()]
    return (1 - path / np.maximum.accumulate(path)).max()


def sharpe(r):
    return np.mean(r) / np.std(r, ddof=1) * 12 ** .5


def switch(prices, us="SPY", world="EFA", cost=COST):
    """Monthly results: the switcher, holding the US fund, and which fund was held (0 US, 1 world, 2 bonds)."""
    m = pd.DataFrame({f: prices[f]["Close"] for f in (us, world, "BIL", "AGG")}).dropna()
    m = m.groupby(m.index.to_period("M")).last()
    year, r = m / m.shift(12) - 1, m.pct_change().shift(-1)
    k = year.dropna().index.intersection(r.dropna().index)
    year, r = year.loc[k], r.loc[k]
    best = np.where(year[us] >= year[world], 0, 1)
    pick = np.where(np.where(best == 0, year[us], year[world]) > year["BIL"], best, 2)
    x = r[[us, world, "AGG"]].to_numpy()
    change = np.r_[1, pick[1:] != pick[:-1]]
    cash = r["BIL"].to_numpy()
    return k, x[np.arange(len(k)), pick] - change * cost, x[:, 0], pick, x, cash


def momentum(prices):
    k, got, hold, pick, x, cash = switch(prices)
    half = len(k) // 2
    sh = lambda r, a=0, b=None: sharpe((r - cash)[a:b])
    rng, luck = np.random.default_rng(1), []
    runs = np.flatnonzero(np.r_[True, pick[1:] != pick[:-1]])
    blocks = np.split(pick, runs[1:])
    for _ in range(DRAWS):                                        # the same stretches in a random order
        q = np.concatenate([blocks[i] for i in rng.permutation(len(blocks))])
        luck.append(sh(x[np.arange(len(k)), q] - np.r_[1, q[1:] != q[:-1]] * COST))
    k2, g2, h2, _, _, c2 = switch(prices, "QQQ", "EEM")
    beats = (sh(got) > np.array(luck)).mean()
    marks = [sh(got) > sh(hold), sh(got, 0, half) > sh(hold, 0, half) and sh(got, half) > sh(hold, half), drop(got) <= 2 / 3 * drop(hold), sharpe(g2 - c2) > sharpe(h2 - c2), beats >= .95]
    yr = lambda r: (1 + r).prod() ** (12 / len(r)) - 1
    print(f"\n21. Momentum Switch: {'PASSED' if all(marks) else 'DID NOT PASS'} ({sum(map(bool, marks))} of 5: {' '.join('yes' if m else 'NO' for m in marks)})")
    print(f"  {k[0]} to {k[-1]}, {int((pick[1:] != pick[:-1]).sum())} switches. {yr(got):+.1%} a year against {yr(hold):+.1%} for SPY. Worst drop {drop(got):.0%} against {drop(hold):.0%}.")
    print(f"  Return for its bumpiness {sh(got):.2f} against {sh(hold):.2f}. First half {sh(got, 0, half):.2f} against {sh(hold, 0, half):.2f}, second {sh(got, half):.2f} against {sh(hold, half):.2f}. Beats {beats:.0%} of random switchers.")
    print(f"  With QQQ and EEM: {yr(g2):+.1%} against {yr(h2):+.1%}, {sharpe(g2 - c2):.2f} against {sharpe(h2 - c2):.2f}, worst drop {drop(g2):.0%} against {drop(h2):.0%}.")


def nights(p, limit=.2, cost=COST):
    """Our rule on daily prices: percent after costs for each night held, and for every night (no costs)."""
    wide = p["High"] - p["Low"]
    place = ((p["Close"] - p["Low"]) / wide.where(wide > 0)).fillna(.5)
    every = (p["Close"].shift(-1) / p["Close"] - 1).iloc[:-1]
    on = (place < limit).iloc[:-1]
    new = on & ~on.shift(fill_value=False)
    return (every - new * cost)[on], every


def killer(prices):
    print("\nSTRATEGY KILLER on our own rule")
    q = prices["QQQ"].loc["2010":]
    results = []

    def one(name, held, every, floor=True):
        ok = held.mean() > 0 and (not floor or held.mean() > every.mean())
        print(f"    {name}: {len(held)} nights, average {held.mean():+.3%} against {every.mean():+.3%} for any night. {'pass' if ok else 'FAIL'}")
        return ok
    held, every = nights(q)
    one("As it is, QQQ 2010-2026", held, every)
    results.append(one("1. Costs doubled", nights(q, cost=2 * COST)[0], every))
    results.append(all([one("2. Limit 16%", nights(q, .16)[0], every), one("   Limit 24%", nights(q, .24)[0], every)]))
    new = {f: nights(prices[f].loc["2021-04-01":]) for f in ("QQQ", "SPY", "IWM", "DIA", "EFA", "EEM")}
    for f in ("QQQ", "SPY", "IWM", "DIA"):
        one(f"   {f}, April 2021 on", *new[f])
    results.append(one("3. Unseen years, four funds together", pd.concat([new[f][0] for f in ("QQQ", "SPY", "IWM", "DIA")]), pd.concat([new[f][1] for f in ("QQQ", "SPY", "IWM", "DIA")])))
    results.append(all([one("4. EFA, unseen years", *new["EFA"]), one("   EEM, unseen years", *new["EEM"])]))
    pos = every.index.get_indexer(held.index)
    group = np.cumsum(np.r_[True, np.diff(pos) != 1])
    t = held.groupby(group).sum().sort_values()
    results.append(one("5. Without its 5 best trades", t.iloc[:-5], every, floor=False))
    print(f"  {5 - sum(results)} fail{'s' if 5 - sum(results) != 1 else ''}. The post's rule: two fails means bin it.")
    path = (1 + nights(prices["QQQ"].loc["2010":])[0]).cumprod()
    off = path[path <= .9 * path.cummax()]
    print(f"  Whole-account growth since 2010: {path.iloc[-1] - 1:+.0%}, worst drop {(1 - path / path.cummax()).max():.0%}; holding QQQ {q['Close'].iloc[-1] / q['Close'].iloc[0] - 1:+.0%}, worst drop {(1 - q['Close'] / q['Close'].cummax()).max():.0%}")
    if len(off):
        d = off.index[0]
        print(f"  The 10% off switch would have turned it off on {d.date()}, at {path[d] - 1:+.0%}. Left on, it went on to {path.iloc[-1] - 1:+.0%}.")
    fresh = pd.concat([new[f][0] for f in ("QQQ", "SPY", "IWM", "DIA")], axis=1).fillna(0).mean(axis=1)
    g = (1 + fresh).cumprod()
    print(f"  Four-fund account, April 2021 on: {g.iloc[-1] - 1:+.1%}, worst drop {(1 - g / g.cummax()).max():.0%}. QQQ alone {(1 + new['QQQ'][0]).prod() - 1:+.1%}.")


def main(folder, daily):
    d = pd.read_csv(daily, parse_dates=["Date"])
    d = d[d["Date"] <= "2026-12-23"]
    prices = {f: x.set_index("Date").sort_index().drop(columns="Fund") for f, x in d.groupby("Fund")}
    print(", ".join(f"{f} {x.index[0]:%Y-%m} to {x.index[-1]:%Y-%m-%d}" for f, x in prices.items()))
    fund_test(prices, ("QQQ", "SPY", "IWM", "DIA"), dip, "18. Dip Buyer")
    range_breaker(folder)
    fund_test(prices, ("QQQ", "SPY", "IWM", "DIA", "EFA", "EEM", "TLT", "GLD"), squeeze, "20. Squeeze Hunter")
    momentum(prices)
    killer(prices)


if __name__ == "__main__":
    main(*(sys.argv[1:] or (".", os.path.join("..", "qqq-trading", "long_daily.csv"))))
