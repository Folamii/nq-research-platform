"""Checks retest_test.py on made-up prices. Run: python test_retest_test.py"""
import numpy as np, pandas as pd
import retest_test as R, ict_test as I, levels_test as L
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
O = R.O; x = np.interp(np.arange(1321), [0, O, O + 30, O + 40, O + 58, O + 100, 1320], [100, 100, 108, 116, 109.9, 150, 150]); b = np.column_stack([x[:-1], np.maximum(x[:-1], x[1:]), np.minimum(x[:-1], x[1:]), x[1:]])
t = R.retest(b, 110, 90, 15); check("buys the retest of a broken high", t and t[1] == 1 and O + 58 < t[0] <= O + 65 and t[3] < 110, t)
f = (200 - b)[:, [0, 2, 1, 3]]; u = R.retest(f, 110, 90, 15); check("the mirror day gives the mirror trade", u and u[1] == -1 and u[0] == t[0] and np.isclose(u[3], 200 - t[3]), u)
z = b.copy(); z[t[0] + 1:] = 3; check("later prices change nothing", R.retest(z, 110, 90, 15) == t)
check("no trade if it falls back below", R.retest(np.where(np.arange(1320)[:, None] > O + 45, 105., b), 110, 90, 15) is None)
rng = np.random.default_rng(6); w = []
for _ in range(2500):
    q = 10000 + np.cumsum(np.r_[0, rng.normal(0, .8, 1320 * 40)]); v = q[:-1].reshape(1320, 40); nx = np.r_[v[1:, 0], q[-1]]
    w.append(np.column_stack([v[:, 0], np.maximum(v.max(1), nx), np.minimum(v.min(1), nx), nx]))
w = np.array(w); L.DRAWS = 3; days = pd.date_range("2012-01-01", periods=2500)
for n, s in (("opening range", lambda i, b: R.retest(b, b[O:O + 5, 1].max(), b[O:O + 5, 2].min(), 16)), ("yesterday's levels", lambda i, b: R.retest(b, b[O - 200:O - 30, 1].max(), b[O - 200:O - 30, 2].min(), 15))):
    k, _ = R.intraday(days, w, s); g = k["points"] / k["risk"]; check(f"{n}: no profit on pure noise ({g.mean():+.3f} R, {len(g)} trades)", abs(g.mean()) < 3.5 * g.std() / len(g) ** .5)
def fund(seed, n=40000):
    r = np.random.default_rng(seed); s = np.exp(np.cumsum(r.normal(0, .012 / 80 ** .5, n * 80)).reshape(n, 80) * 1 % 8 * 0 + 0) if False else 100 + np.cumsum(r.normal(0, .1, n * 80)).reshape(n, 80) + 20000
    return pd.DataFrame({"Open": s[:, 0], "High": s.max(1), "Low": s.min(1), "Close": s[:, -1]}, pd.date_range("1900-01-01", periods=n))
p = fund(1); k = R.rizzy(p, draws=5); g = np.array([r[2] for r in k]); side = np.array([r[1] for r in k])
check(f"Little Rizzy: no profit on pure noise ({g.mean():+.5%}, score {g.mean() / g.std() * len(g) ** .5:+.1f}, {len(g)} trades)", abs(g.mean()) < 3.5 * g.std() / len(g) ** .5)
s = fund(2, 3000); a = R.rizzy(s, draws=2); cut = s.copy(); e = s.index.get_loc(a[40][0]); cut.iloc[e + 1:] = cut.iloc[e].to_numpy() * 1.5; c = R.rizzy(cut, draws=2)
check("Little Rizzy: later prices don't change the entries", [(r[0], r[1]) for r in a if r[0] <= s.index[e]] == [(r[0], r[1]) for r in c if r[0] <= s.index[e]])
print("\nALL RETEST TESTS PASSED")
