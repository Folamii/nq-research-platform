"""The posts' checklist on our own two rules, daily prices, 2009 to December 23, 2026. Costs 0.1% a side is the posts' number, so both costs are shown."""
import sys, numpy as np, pandas as pd, six_prompts_test as S
d = pd.read_csv(sys.argv[1], parse_dates=["Date"]); d = d[d["Date"] <= "2026-12-23"]
P = {f: x.set_index("Date").sort_index().loc["2008":] for f, x in d.groupby("Fund")}
def weak(p):
    w = p["High"] - p["Low"]; on = ((p["Close"] - p["Low"]) / w.where(w > 0)).fillna(.5) < .2
    return on, ~on, on
def show(name, rule, funds):
    for cost in (.0005, .002):
        rows, path = [], []
        for f in funds:
            p = P[f]; c = p["Close"]; pos = pd.Series(0., p.index); fee = pd.Series(0., p.index)
            for i, j in S.trades(p, rule, "2009-01-01"):
                rows.append((p.index[i], c.iloc[j] / c.iloc[i] - 1 - cost)); pos.iloc[i:j] = 1; fee.iloc[i] += cost
            path.append((c.shift(-1) / c - 1).fillna(0) * pos - fee)
        r = pd.Series(dict(enumerate(x for _, x in rows))); day = pd.DatetimeIndex([x for x, _ in rows]); a = pd.concat(path, axis=1).mean(axis=1).loc["2009":]
        g = (1 + a).cumprod(); h = pd.concat([P[f]["Close"].pct_change() for f in funds], axis=1).mean(axis=1).loc["2009":]; H = (1 + h).cumprod()
        cut = a.index[len(a) * 2 // 3]; last = r[day >= cut]; m = r.groupby(day.to_period("M")).mean(); m2 = a.mean() / a.std() * len(a) ** .5
        pf = lambda x: x[x > 0].sum() / -x[x < 0].sum()
        print(f"{name}, cost {cost:.2%} a round trip: {len(r)} trades, wins {(r > 0).mean():.0%}, average {r.mean():+.3%}, profit factor {pf(r):.2f}, worst drop {(1 - g / g.cummax()).max():.0%}, t by month {m.mean() / m.std() * len(m) ** .5:.2f}, t of daily account {m2:.2f}")
        print(f"    last third (from {cut.date()}): {len(last)} trades, profit factor {pf(last):.2f}. Grew {g.iloc[-1] - 1:+.0%}; holding {H.iloc[-1] - 1:+.0%} with a worst drop of {(1 - H / H.cummax()).max():.0%}. Worst day {a.min():.1%}, days worse than -4%: {(a < -.04).sum()}, worst week {(1 + a).resample('W').prod().min() - 1:.1%}")
four = ("QQQ", "SPY", "IWM", "DIA")
show("Weak close, QQQ", weak, ("QQQ",)); show("Weak close, four funds", weak, four); show("Dip buyer, four funds", S.dip, four)
