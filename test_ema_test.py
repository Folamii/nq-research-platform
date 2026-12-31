"""Checks ema_test.py on made-up days. Run: python test_ema_test.py"""
import numpy as np, pandas as pd
import ema_test as E, ict_test as I, levels_test as L
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
rng = np.random.default_rng(8)
def noise(step=.8):
    x = 10000 + np.cumsum(np.r_[0, rng.normal(0, step, 1320 * 40)]); q = x[:-1].reshape(1320, 40); nx = np.r_[q[1:, 0], x[-1]]
    return np.column_stack([q[:, 0], np.maximum(q.max(1), nx), np.minimum(q.min(1), nx), nx])
w = np.array([noise() for _ in range(700)]); s = [E.signals(b) for b in w]
check("finds signals both ways, inside the hours", {x[1] for d in s for x in d} == {1, -1} and all(E.FIRST <= x[0] <= E.LAST for d in s for x in d))
f = w[:, :, [0, 2, 1, 3]] * -1 + 20000; check("the mirror day gives mirror trades", all([(a, -b, round(20000 - c, 6)) for a, b, c in p] == [(a, b, round(c, 6)) for a, b, c in E.signals(q)] for p, q in zip(s, f)))
ok = True
for b, p in zip(w[:60], s):
    if p:
        at = p[0][0]; z = b.copy(); z[at:] = 7; ok &= E.signals(z)[0] == p[0]
check("later prices change nothing", ok)
L.DRAWS = 3; k, _ = E.run(pd.date_range("2012-01-01", periods=700), w); g = k["points"] / k["risk"]
check(f"no profit on pure noise ({g.mean():+.3f} R, {len(g)} trades)", abs(g.mean()) < 3.5 * g.std() / len(g) ** .5)
print("\nALL EMA TESTS PASSED")
