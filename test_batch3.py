"""Checks batch3_test.py on made-up prices. Run: python test_batch3.py"""
import numpy as np, pandas as pd
import batch3_test as B
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
def world(seed, days, step=.6):
    r = np.random.default_rng(seed); ts = pd.date_range("2012-01-01 18:00", periods=days * 1440, freq="min"); ts = ts[(ts.hour != 17)]
    x = 20000 + np.cumsum(np.r_[0, r.normal(0, step, len(ts) * 20)]); q = x[:-1].reshape(-1, 20); nx = np.r_[q[1:, 0], x[-1]]
    return ts, np.column_stack([q[:, 0], np.maximum(q.max(1), nx), np.minimum(q.min(1), nx), nx])
ts, p = world(1, 1200); cut = len(p) // 2
for name, f, spread, wait, one in B.SETUPS:
    a = f(ts, p); z = p.copy(); z[cut:] = 50; b = f(ts, z)
    early = lambda v: [x[:4] for x in v if x[0] < cut - 5]
    check(f"{name}: later prices change nothing ({len(a)} buys)", len(a) > 5 and early(a) == early(b), (len(early(a)), len(early(b))))
    k, _ = B.run(ts, p, f, spread, wait, one, draws=2); g = k["points"] / k["risk"]
    check(f"{name}: no profit on pure noise ({g.mean():+.3f} R, {len(g)} trades)", abs(g.mean()) < 3.5 * g.std() / len(g) ** .5 + .03)
    check(f"{name}: both sides trade", set(k["side"]) == {1, -1})
t = pd.DataFrame({"timestamp": ts[:6], "open": [1., 2, 3, 13, 14, 15], "high": [2., 3, 4, 14, 15, 16], "low": [1., 2, 3, 13, 14, 15], "close": [2., 3, 4, 14, 15, 16], "contract": [1, 1, 1, 2, 2, 2]})
check("contract changes leave no jump, and the newest prices are true", np.allclose(B.joined(t)[1][:, 0], [10, 11, 12, 13, 14, 15]), B.joined(t)[1][:, 0])
print("\nALL BATCH 3 TESTS PASSED")
