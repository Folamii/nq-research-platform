"""Checks mastermind_test.py on made-up days. Run: python test_mastermind.py"""
from datetime import date, timedelta
import numpy as np, pandas as pd
import mastermind_test as M
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
rng = np.random.default_rng(2); days, d, p = [], date(2012, 1, 2), 5000.
while len(days) < 1500:
    if d.weekday() < 5:
        x = p + np.cumsum(rng.normal(0, 2.5, 391)); b = np.column_stack([x[:-1], np.maximum(x[:-1], x[1:]), np.minimum(x[:-1], x[1:]), x[1:]]); days.append((d, b, p)); p = x[-1] + rng.normal(0, 10)
    d += timedelta(1)
c = {x[0]: 1 for x in days}; vix = pd.Series(20 + np.cumsum(rng.normal(0, .3, 3000)), pd.date_range("2008-01-01", periods=3000, freq="B"))
f = M.facts(days, vix); k = 700
late = [(a, (b if i <= k else b * 3), e) for i, (a, b, e) in enumerate(days)]; cut = [list(z) for z in late]; cut[k][1] = cut[k][1].copy(); cut[k][1][M.base.CHECK:] = 1
v2 = vix.copy(); v2[v2.index >= pd.Timestamp(days[k][0])] = 999
g = M.facts([tuple(z) for z in cut], v2); check("filters use nothing after 2:55 that day, and only earlier VIX closes", np.allclose(f.iloc[:k + 1].fillna(0), g.iloc[:k + 1].fillna(0)))
t = M.nights(days, c, f); s = M.compare(t, (t["fear"] > 0).astype(object))
h = t[t["place"] < .2]; check("the base side matches the tested rule", np.isclose(s["old"], M.base.held(M.base.nights(days, c))[1]["percent"].mean()))
allow = pd.Series(True, t.index, dtype=object); s = M.compare(t, allow); check("a filter that allows everything changes nothing", np.isclose(s["old"], s["new"]) and s["kept"] == 1)
check("no filter passes on pure noise", not any(all(M.marks(M.compare(t, (t[n] > 0).where(t[n].notna()).astype(object)))) for n in M.NAMES))
print("\nALL MASTERMIND TESTS PASSED")
