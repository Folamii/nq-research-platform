"""The second test in master_plan.md (addendum): steady risk with the weak close on 12 other funds, 2016 to 2026. Run once."""
import numpy as np, pandas as pd, master_test as M
p = M.load(); cash = p["cash"]; Y = M.EXAM; rows = []
for f in ["MDY", "EWJ", "EWG", "EWU", "EWC", "EWA", "EWH", "VNQ", "XLF", "XLE", "XLK", "XLV"]:
    W = M.World(p, {k: f for k in ("SPY", "QQQ", "IWM", "DIA")}); core = M.core(W, "Steady risk", .125); D = M.dips(W, "weak close")
    D[["QQQ", "IWM", "DIA"]] = False                          # one fund only, so its signal is counted once
    a, plain, twice = M.run(W, core, D, *Y)[0], M.run(W, core, None, *Y)[0], M.run(W, core, D, *Y, 2 * M.SIDE)[0]
    h = p["Close"][f].pct_change(fill_method=None).loc[slice(*Y)]; c = cash.reindex(h.index); k = (a - c).std() / (h - c).std(); same = k * h + (1 - k) * c; s = lambda x: M.sharpe(x, cash)
    rows.append((f, M.growth(a), M.growth(h), M.growth(same), M.drop(a), M.drop(h), s(a), s(h), s(plain), s(twice)))
t = pd.DataFrame(rows, columns=["fund", "growth", "holding", "same_bumps", "drop", "hold_drop", "sharpe", "hold_sharpe", "plain_sharpe", "sharpe_2x"]).set_index("fund")
n = [(t.sharpe > t.hold_sharpe).sum(), (t.growth > t.same_bumps).sum(), t["drop"].mean() / t.hold_drop.mean(), (t.sharpe_2x > t.hold_sharpe).sum(), (t.sharpe > t.plain_sharpe).sum()]
m = [n[0] >= 9, n[1] >= 9, n[2] <= 2 / 3, n[3] >= 9, n[4] >= 9]
print(t.round(3).to_string()); print("averages", t.mean().round(3).to_dict()); print("PASSED" if all(m) else "DID NOT PASS", f"({sum(m)} of 5)", n)
