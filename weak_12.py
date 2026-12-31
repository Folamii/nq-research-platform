"""Description only, not a pass or fail: the weak-close rule against ordinary nights on 12 other funds, 2016 to December 23, 2026."""
import numpy as np, pandas as pd, master_test as M
p = M.load(); c, h, l = p["Close"], p["High"], p["Low"]; ex = []; rows = []
for f in ["MDY", "EWJ", "EWG", "EWU", "EWC", "EWA", "EWH", "VNQ", "XLF", "XLE", "XLK", "XLV"]:
    on = ((c[f] - l[f]) / (h[f] - l[f]).where(h[f] > l[f]) < .2); r = c[f].pct_change(fill_method=None).shift(-1); fee = .0005 * (on & ~on.shift(fill_value=False))
    k = r.loc["2016-01-01":"2026-12-22"]; o = on.reindex(k.index); held = (k - fee.reindex(k.index))[o]; rows.append((f, len(held), held.mean() * 100, k.mean() * 100)); ex.append(held - k.mean())
t = pd.DataFrame(rows, columns=["fund", "nights", "held %", "any %"]).set_index("fund"); d = pd.concat(ex, axis=1).mean(axis=1)
print(t.round(3)); print("ahead on", (t["held %"] > t["any %"]).sum(), "of 12; average lead %.3f%% a night after costs, t = %.2f on %d days" % (d.mean() * 100, d.mean() / d.std() * len(d) ** .5, len(d)))
for a, b in (("2016", "2020"), ("2021", "2026")):
    x = d.loc[a:b]; print(a, b, "lead %.3f%%, t = %.2f" % (x.mean() * 100, x.mean() / x.std() * len(x) ** .5))
