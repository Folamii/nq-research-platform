"""Checks master_test.py on made-up prices. Run: python test_master.py"""
import numpy as np, pandas as pd, master_test as M
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
rng = np.random.default_rng(2); days = pd.bdate_range("2003-01-01", "2010-12-31"); F = list(dict.fromkeys(["SPY","EFA","IEF","GLD","VNQ","AGG","TLT","QQQ","EEM","IWM","DIA","MDY","BIL","SHY"] + M.SECTORS))
C = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(.0003, .012, (len(days), len(F))), 0)), days, F)
p = {"Close": C, "High": C * (1 + rng.uniform(0, .01, C.shape)), "Low": C * (1 - rng.uniform(0, .01, C.shape)), "cash": pd.Series(.0001, days)}; W = M.World(p); Y = ("2006-01-01", "2010-11-30")
full = pd.DataFrame({"SPY": np.where(W.month_end, 1., np.nan)}, days); r, u = M.run(W, full, None, *Y, side=0)
check("all in SPY equals SPY", np.allclose(r, C["SPY"].pct_change()[r.index]) and abs(u - 1) < 1e-9)
r, _ = M.run(W, full * 0, None, *Y); check("all in cash equals cash", np.allclose(r, .0001))
cut = days[1500]; P2 = {k: v[:cut] for k, v in p.items()}; W2 = M.World(P2)
for c in M.SETTINGS:
    a, b = M.core(W, c, M.middle(c)).loc[:days[1470]], M.core(W2, c, M.middle(c)).loc[:days[1470]]
    check(f"{c} never looks ahead and never borrows", a.equals(b) and a.sum(axis=1).max() <= 1 + 1e-9 and a.notna().any().all())
for k in M.DIPS[1:]: check(f"{k} never looks ahead", M.dips(W, k).loc[:cut].equals(M.dips(W2, k)))
# a slow, separate version of one account: Trend 10 with the weak close, dollars and shares
def slow(cost):
    m = C["SPY"][W.month_end.to_numpy()]; sig = (m > m.rolling(10).mean()); cashd, sh, dip, vals = 1000., 0., {}, []; ds = [d for d in days if days[days.get_loc("2006-01-02") - 1] <= d <= pd.Timestamp("2010-11-30")]
    prev = sig[sig.index <= ds[0]].iloc[-1]
    for n, d in enumerate(ds):
        if n: cashd *= 1.0001
        px = C.loc[d]; total = cashd + sh * px["SPY"] + sum(q * px[f] for f, q in dip.items()); vals.append(total)
        tgt = (total if sig[d] else 0) if d in sig.index else sh * px["SPY"]
        if n == 0: tgt = total if prev else 0; sh = tgt / px["SPY"]; cashd = total - tgt
        else:
            t = abs(tgt - sh * px["SPY"]); cashd -= t * cost + tgt - sh * px["SPY"]; sh = tgt / px["SPY"]
        go = [f for f in ("QQQ", "SPY", "IWM", "DIA") if (px[f] - p["Low"].loc[d, f]) / (p["High"].loc[d, f] - p["Low"].loc[d, f]) < .2]; idle = max(0, total - tgt)
        want = {f: idle / len(go) for f in go} if idle > 1e-6 else {}
        moved = sum(abs(want.get(f, 0) - dip.get(f, 0) * px[f]) for f in set(want) | set(dip)); cashd -= moved * cost + sum(want.values()) - sum(q * px[f] for f, q in dip.items()); dip = {f: v / px[f] for f, v in want.items()}
    return vals[-1] / vals[0]
r, _ = M.run(W, M.core(W, "Trend", 10), M.dips(W, "weak close"), "2006-01-01", "2010-11-30"); a, b = (1 + r).prod(), slow(M.SIDE)
check("a separate share-by-share account agrees", abs(a / b - 1) < 2e-3, (a, b)); print("  ", a, b)
x = pd.Series(rng.normal(0, .01, 600), days[:600]); check("a mix of the same thing twice is itself", np.allclose(M.mix([x, x]), x))
print("\nALL MASTER TESTS PASSED")
