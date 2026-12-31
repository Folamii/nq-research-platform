"""
Builds, tweaks and examines the master strategy. Rules: master_plan.md, written first.
    python master_test.py tweak     practice years only; writes master_winner.json
    python master_test.py exam      the one-time exam of the saved winner
"""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.environ.get("MASTER_PRICES", os.path.join("..", "qqq-trading"))
SIDE, LAST = .00025, "2026-12-23"
PRACTICE, EXAM = ("2006-01-01", "2015-12-31"), ("2016-01-01", LAST)
SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLP", "XLY", "XLU", "XLB"]
SWAP = {"SPY": "MDY", "EFA": "EWJ", "IEF": "LQD", "AGG": "LQD", "GLD": "DBC", "VNQ": "XLU", "TLT": "IEF", "QQQ": "XLK", "EEM": "EWH", "IWM": "XLF", "DIA": "XLI"}
SETTINGS = {"Hold": (.6, .7, .8), "Trend": (8, 10, 12), "Five markets": (8, 10, 12), "Dual momentum": (6, 9, 12), "Permanent": (1, 3, 12),
            "Sector leaders": (3, 6, 12), "Turtles": (20, 55, 100), "Steady risk": (.10, .125, .15)}
DIPS = ("none", "weak close", "dip buyer")


def load(until=LAST):
    d = pd.concat([pd.read_csv(os.path.join(HERE, f), parse_dates=["Date"]) for f in ("long_daily.csv", "more_daily.csv")])
    d = d[d["Date"] <= until]
    days = d.loc[d["Fund"] == "SPY", "Date"].sort_values()
    p = {x: d.pivot(index="Date", columns="Fund", values=x).reindex(days) for x in ("High", "Low", "Close")}
    r = p["Close"].pct_change(fill_method=None)
    p["cash"] = r["BIL"].fillna(r["SHY"]).fillna(0)
    return p


class World:
    """Prices, with every fund name optionally replaced."""
    def __init__(self, p, swap=None):
        self.p, self.swap = p, swap or {}
        self.days = p["Close"].index
        m = self.days.to_period("M")
        self.month_end = pd.Series(m != np.r_[m[1:], [m[-1] + 1]], self.days)
        w = self.days.to_period("W")
        self.week_end = pd.Series(w != np.r_[w[1:], [w[-1] + 1]], self.days)
        self.month_end.iloc[-1] = self.week_end.iloc[-1] = False       # the last day may not be a month's or week's end

    def get(self, what, funds):
        real = [self.swap.get(f, f) for f in funds]
        x = self.p[what][real].copy()
        x.columns = funds
        return x

    def close(self, funds):
        return self.get("Close", funds)

    def monthly(self, funds):
        return self.close(funds)[self.month_end]

    def spread(self, w, when):
        """Weights decided on some days, kept as targets until the next decision."""
        return w.where(when.loc[w.index]).reindex(self.days)


def core(W, name, s):
    """Target weights on decision days (NaN on other days: leave the holdings alone)."""
    if name == "Hold":
        return pd.DataFrame({"SPY": np.where(W.month_end, s, np.nan)}, W.days)
    if name == "Trend":
        m = W.monthly(["SPY"])
        return (m > m.rolling(s).mean()).astype(float).where(m.rolling(s).mean().notna(), 0).reindex(W.days)
    if name == "Five markets":
        m = W.monthly(["SPY", "EFA", "IEF", "GLD", "VNQ"])
        return ((m > m.rolling(s).mean()) * .2).reindex(W.days)
    if name == "Dual momentum":
        m = W.monthly(["SPY", "EFA"])
        cash = (1 + W.p["cash"]).cumprod()[W.month_end]
        y, c = m / m.shift(s) - 1, cash / cash.shift(s) - 1
        us = y["SPY"] >= y["EFA"]
        go = y.max(axis=1) > c
        return pd.DataFrame({"SPY": (us & go) * 1., "EFA": (~us & go) * 1., "AGG": (~go) * 1.})[y["SPY"].notna()].reindex(W.days)
    if name == "Permanent":
        k = W.month_end & (W.days.month % s == 0)
        return pd.DataFrame({f: np.where(k, .25, np.nan) for f in ("SPY", "TLT", "GLD")}, W.days)
    if name == "Sector leaders":
        m, spy = W.p["Close"][SECTORS][W.month_end], W.monthly(["SPY"])["SPY"]
        y = m / m.shift(s) - 1
        w = (y.rank(axis=1, ascending=False, method="first") <= 3) / 3.
        return w.mul((spy > spy.rolling(10).mean()) * 1., axis=0).add_prefix("=").reindex(W.days)
    if name == "Turtles":
        c = W.close(["SPY", "QQQ", "EFA", "EEM", "TLT", "IEF", "GLD", "VNQ"])
        out = {20: 10, 55: 20, 100: 50}[s]
        up, down = (c > c.shift().rolling(s).max()).to_numpy(), (c < c.shift().rolling(out).min()).to_numpy()
        on, w = np.zeros(c.shape[1], bool), np.full(c.shape, np.nan)
        for i in range(len(c)):
            new = np.where(on, ~down[i], up[i])
            if (new != on).any():
                w[i] = new / 8
            on = new
        return pd.DataFrame(w, c.index, c.columns)
    if name == "Steady risk":
        v = W.close(["SPY"]).pct_change(fill_method=None).rolling(20).std() * 252 ** .5
        return (s / v).clip(upper=1).where(W.week_end)
    raise KeyError(name)


def dips(W, kind):
    """True where the idle cash wants to be in a fund until the next close."""
    funds = ["QQQ", "SPY", "IWM", "DIA"]
    c, h, l = (W.get(x, funds) for x in ("Close", "High", "Low"))
    if kind == "weak close":
        return ((c - l) / (h - l).where(h > l) < .2)
    d = c.diff()
    up, down = d.clip(lower=0).ewm(alpha=.5, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=.5, adjust=False).mean()
    buy = ((100 * up / (up + down) < 10) & (c > c.rolling(200).mean()) & (c <= c.rolling(5).mean())).to_numpy()
    sell = (c > c.rolling(5).mean()).to_numpy()
    on, out = np.zeros(4, bool), np.zeros(c.shape, bool)
    for i in range(len(c)):
        on = np.where(on, ~sell[i], buy[i])
        out[i] = on
    return pd.DataFrame(out, c.index, funds)


def run(W, target, dip, start, end, side=SIDE):
    """Daily results of one account. Core holdings drift between decisions; idle cash is dealt out again each day."""
    days = W.days[(W.days >= start) & (W.days <= end)]
    names = [c for c in target.columns]
    ret = pd.DataFrame({c: (W.p["Close"][c[1:]] if c.startswith("=") else W.close([c])[c]).pct_change(fill_method=None) for c in names}).fillna(0)
    first = W.days.get_loc(days[0]) - 1                               # decided at the close before
    T, R, cash = target.to_numpy(), ret.to_numpy(), W.p["cash"].to_numpy()
    four = ["QQQ", "SPY", "IWM", "DIA"]
    D = None if dip is None else dip.to_numpy()
    Q = W.close(four).pct_change(fill_method=None).fillna(0).to_numpy()
    seen = target.iloc[:first + 1].dropna(how="all")
    h = np.nan_to_num(seen.iloc[-1].to_numpy(float)) if len(seen) else np.zeros(len(names))
    d, out, used = np.zeros(4), [], []
    for i in range(first, first + len(days)):
        trade = 0.
        if i > first and not np.isnan(T[i]).all():
            new = np.nan_to_num(T[i])
            trade += np.abs(new - h).sum()
            h = new
        idle = max(0., 1 - h.sum())
        want = np.zeros(4)
        if D is not None and D[i].any() and idle > 1e-9:
            want = D[i] * idle / D[i].sum()
        trade += np.abs(want - d).sum()
        r = h @ R[i + 1] + want @ Q[i + 1] + (1 - h.sum() - want.sum()) * cash[i + 1] - trade * side
        out.append(r)
        used.append(h.sum() + want.sum())
        h, d = h * (1 + R[i + 1]) / (1 + r), want * (1 + Q[i + 1]) / (1 + r)
    return pd.Series(out, days), float(np.mean(used))


def growth(r):
    return (1 + r).prod() ** (252 / len(r)) - 1


def drop(r):
    g = np.r_[1, (1 + r).cumprod()]
    return (1 - g / np.maximum.accumulate(g)).max()


def sharpe(r, cash):
    x = r - cash.reindex(r.index)
    return x.mean() / x.std() * 252 ** .5


def middle(core_name):
    return SETTINGS[core_name][1]


def mix(parts):
    """Equal parts, put back to equal at each month's end (its small cost is left out)."""
    x = pd.concat(parts, axis=1)
    m = x.index.to_period("M")
    g = (1 + x).groupby(m).cumprod().mean(axis=1)
    before = g.groupby(m).shift().fillna(1.)
    return g / before - 1


def tweak(say=print):
    p = load(PRACTICE[1])                                            # exam prices are not even loaded
    W, best, kept = World(p), {}, {}
    D = {"none": None, "weak close": dips(W, "weak close"), "dip buyer": dips(W, "dip buyer")}
    cash, spy = p["cash"], p["Close"]["SPY"].pct_change().loc[slice(*PRACTICE)]
    say(f"Practice years. SPY: {growth(spy):+.1%} a year, worst drop {drop(spy):.0%}, Sharpe {sharpe(spy, cash):.2f}\n")
    say(f"{'Core':16}{'Idle cash':12}{'growth of the 3 settings':28}{'average':>9}{'worst drop':>12}{'Sharpe':>8}")
    for c in SETTINGS:
        rows = []
        for k in DIPS:
            rs = [run(W, core(W, c, s), D[k], *PRACTICE)[0] for s in SETTINGS[c]]
            g, dd = [growth(r) for r in rs], np.mean([drop(r) for r in rs])
            rows.append((np.mean(g) if dd <= .20 else np.mean(g) - 1, k, rs[1]))
            say(f"{c:16}{k:12}{'  '.join(f'{x:+.1%}' for x in g):28}{np.mean(g):>+9.1%}{dd:>12.0%}{np.mean([sharpe(r, cash) for r in rs]):>8.2f}")
        _, best[c], kept[c] = max(rows, key=lambda x: x[0])
    table = []
    for n in (1, 2, 3):
        for names in itertools.combinations(SETTINGS, n):
            r = mix([kept[c] for c in names])
            table.append((growth(r), drop(r), sharpe(r, cash), names))
    table.sort(key=lambda t: (t[1] <= .20, t[0]), reverse=True)
    say(f"\nBest of {len(table)} mixes (worst drop 20% or less):")
    for g, dd, s, names in table[:10]:
        say(f"  {g:+.1%} a year, worst drop {dd:.0%}, Sharpe {s:.2f}: {' + '.join(f'{c} ({best[c]})' for c in names)}")
    json.dump({"winner": list(table[0][3]), "idle_cash": best}, open("master_winner.json", "w"), indent=1)


def built(W, names, idle, years, side=SIDE):
    D = {"none": None, "weak close": dips(W, "weak close"), "dip buyer": dips(W, "dip buyer")}
    got = [run(W, core(W, c, middle(c)), D[idle[c]], *years, side) for c in names]
    return mix([g[0] for g in got]), float(np.mean([g[1] for g in got])), [g[0] for g in got]


def beats(a, b, cash, n=5000, block=21, seed=1):
    rng = np.random.default_rng(seed)
    x, y = (a - cash.reindex(a.index)).to_numpy(), (b - cash.reindex(b.index)).to_numpy()
    s = rng.integers(0, len(x) - block, (n, len(x) // block + 1))
    k = (s[:, :, None] + np.arange(block)).reshape(n, -1)[:, :len(x)]
    f = lambda v: v[k].mean(1) / v[k].std(1)
    return (f(x) > f(y)).mean()


def exam(say=print):
    w = json.load(open("master_winner.json"))
    p = load()
    W, cash = World(p), p["cash"]
    hold = lambda f, years: p["Close"][f].pct_change(fill_method=None).loc[slice(*years)]
    spy = hold("SPY", EXAM)
    r, used, parts = built(W, w["winner"], w["idle_cash"], EXAM)
    r2, _, _ = built(W, w["winner"], w["idle_cash"], EXAM, 2 * SIDE)
    c = cash.reindex(r.index)
    share = (r - c).std() / (spy - c).std()
    same = share * spy + (1 - share) * c
    R = World(p, SWAP)
    rr, _, _ = built(R, w["winner"], w["idle_cash"], ("2007-03-01" , LAST))
    mdy = hold("MDY", ("2007-03-01", LAST))
    marks = [sharpe(r, cash) > sharpe(spy, cash), drop(r) <= 2 / 3 * drop(spy), growth(r) > growth(same), sharpe(r2, cash) > sharpe(spy, cash), sharpe(rr, cash) > sharpe(mdy, cash)]
    say(f"MASTER: {' + '.join(w['winner'])}. {'PASSED' if all(marks) else 'DID NOT PASS'} ({sum(map(bool, marks))} of 5: {' '.join('yes' if m else 'NO' for m in marks)})")
    line = lambda n, x: say(f"  {n:34}{growth(x):+7.1%} a year   $1,000 becomes ${1000 * (1 + x).prod():,.0f}   worst drop {drop(x):.0%}   Sharpe {sharpe(x, cash):.2f}")
    line("Master", r); line("Master, double costs", r2); line("Holding SPY", spy); line("Holding QQQ", hold("QQQ", EXAM)); line(f"SPY {share:.0%} and cash, same bumps", same)
    for c_, x in zip(w["winner"], parts):
        line("  part: " + c_, x)
    line("Replacement funds (from 2007)", rr); line("Holding MDY", mdy)
    say(f"  Invested {used:.0%} of the time on average. Beats SPY's Sharpe in {beats(r, spy, cash):.0%} of reshuffles (95% needed for strong evidence).")
    y = pd.DataFrame({"Master": r, "SPY": spy}).add(1).groupby(r.index.year).prod() - 1
    say(y.map(lambda v: f"{v:+.1%}").T.to_string())
    kept = {k: built(W, [k], w["idle_cash"], EXAM)[0] for k in SETTINGS}
    rows = [(sharpe(m, cash), growth(m), n) for k in (1, 2, 3) for n in itertools.combinations(SETTINGS, k) for m in [mix([kept[q] for q in n])]]
    me = tuple(w["winner"])
    for i, what in ((1, "growth"), (0, "Sharpe")):
        order = [t[2] for t in sorted(rows, key=lambda t: -t[i])]
        say(f"  Rank among {len(rows)} mixes by {what} in the exam: {order.index(me) + 1}")
    r.to_csv("master_exam_days.csv")


if __name__ == "__main__":
    {"tweak": tweak, "exam": exam}[sys.argv[1]]()
