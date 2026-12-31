"""Checks ict_test.py on made-up days. Run: python test_ict_test.py"""
import numpy as np, pandas as pd
import ict_test as I, levels_test as L
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
def day(points):
    x = np.interp(np.arange(1321), [p[0] for p in points], [p[1] for p in points]); o, c = x[:-1], x[1:]
    return np.column_stack([o, np.maximum(o, c), np.minimum(o, c), c])
O = I.OPEN
b = day([(0, 1000), (O + 35, 1000), (O + 41, 1012), (O + 60, 1001), (O + 80, 1040), (1320, 1040)])
t = I.silver_bullet(b); check("Silver Bullet buys the pullback into a rising gap", t and t[1] == 1 and t[0] > O + 41 and t[3] < t[2], t)
check("and takes twice the risk", np.isclose(I.result(b, *t, t[2] + 2 * (t[2] - t[3])) - t[2], 2 * (t[2] - t[3])))
m = day([(0, 1000), (300, 1010), (600, 990), (O, 1000), (O + 20, 1015), (O + 45, 992), (O + 60, 1003), (O + 120, 940), (1320, 940)])
u = I.model_2022(m); check("2022 model sells after the overnight high is passed", u and u[1] == -1 and np.isclose(u[3], 1015.25) and u[0] > O + 30, u)
f = 2000 - m; f = f[:, [0, 2, 1, 3]]; v = I.model_2022(f); check("the mirror day gives the mirror trade", v and v[1] == 1 and v[0] == u[0] and np.isclose(v[2], 2000 - u[2]) and np.isclose(v[3], 2000 - u[3]), v)
for n, fn, d in (("Silver Bullet", I.silver_bullet, b), ("2022 model", I.model_2022, m)):
    a = fn(d); z = d.copy(); z[a[0] + 1:] = 5; check(f"{n}: later prices change nothing", fn(z) == a, (fn(z), a))
rng = np.random.default_rng(4); w = []
for _ in range(2500):
    x = 10000 + np.cumsum(np.r_[0, rng.normal(0, .8, 1320 * 40)]); q = x[:-1].reshape(1320, 40); nx = np.r_[q[1:, 0], x[-1]]
    w.append(np.column_stack([q[:, 0], np.maximum(q.max(1), nx), np.minimum(q.min(1), nx), nx]))
L.DRAWS = 5
for n, fn in (("Silver Bullet", I.silver_bullet), ("2022 model", I.model_2022)):
    k, _ = I.run(pd.date_range("2012-01-01", periods=2500), np.array(w), fn, O + 33, O + 90); g = k["points"] / k["risk"]
    check(f"{n}: no profit on pure noise ({g.mean():+.3f} R, {len(g)} trades)", g.mean() < 3 * g.std() / len(g) ** .5)
print("\nALL ICT TESTS PASSED")
