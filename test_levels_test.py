"""Checks levels_test.py on made-up days. Run: python test_levels_test.py"""
import numpy as np
import levels_test as L
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
def day(points, n=386):
    x = np.interp(np.arange(n + 1), [p[0] for p in points], [p[1] for p in points]); o, c = x[:-1], x[1:]
    return np.column_stack([o, np.maximum(o, c), np.minimum(o, c), c, np.ones(n)])
fail = day([(0, 100), (20, 120), (40, 100), (60, 108), (75, 96), (85, 104), (120, 115), (386, 115)])
t = L.find(fail, 60, 330, "failed")
check("failed breakout buys back inside the range", t and t[1] == 1 and abs(t[2] - 95.75) < 1e-9 and t[3] == 110, t)
check("it reaches the middle", L.play(fail, *t[:2], t[2], t[3], 385) == 110)
flip = fail.copy(); flip[:, 0] = 220 - fail[:, 0]; flip[:, 3] = 220 - fail[:, 3]; flip[:, 1] = 220 - fail[:, 2]; flip[:, 2] = 220 - fail[:, 1]
u = L.find(flip, 60, 330, "failed"); check("the mirror day gives the mirror trade", u[0] == t[0] and u[1] == -1 and np.isclose(u[2], 220 - t[2]) and np.isclose(u[3], 220 - t[3]), u)
check("staying outside too long is not a failed breakout", L.find(day([(0, 100), (20, 120), (40, 100), (60, 108), (75, 96), (120, 96), (130, 104), (386, 104)]), 60, 330, "failed") is None)
up = day([(0, 100), (60, 120), (90, 109), (100, 114), (150, 125), (386, 125)])
t = L.find(up, 60, 330, "trend"); check("trend continuation buys at the middle, aims for the top", t and t[1] == 1 and t[3] == 120 and t[2] < 110, t)
for kind, d in (("failed", fail), ("trend", up)):
    a = L.find(d, 60, 330, kind); z = d.copy(); z[a[0], 1:] = 0; z[a[0] + 1:] = 0
    check(f"{kind}: later prices change nothing", L.find(z, 60, 330, kind) == a)
b = day([(0, 100), (386, 100)]); b[5, 1], b[5, 2] = 110, 90
check("a minute touching both counts as a loss", L.play(b, 5, 1, 95, 105, 385) == 95 and L.play(b, 5, -1, 105, 95, 385) == 105)
b[7, 0] = b[7, 2] = 80; b[5] = b[4]; check("a jump past the stop fills at the worse price", L.play(b, 5, 1, 95, 105, 385) == 80)
rng = np.random.default_rng(3); w = []
for _ in range(4000):
    x = 1000 + np.cumsum(np.r_[0, rng.normal(0, .2, 386 * 100)]); x = x[:386 * 100].reshape(386, 100); nx = np.r_[x[1:, 0], x[-1, 3]]
    w.append(np.column_stack([x[:, 0], np.maximum(x.max(1), nx), np.minimum(x.min(1), nx), nx, np.ones(386)]))
for kind in ("failed", "trend"):
    L.DRAWS = 20; k, luck = L.run(__import__("pandas").date_range("2010-01-01", periods=4000), np.array(w), 60, 330, 385, kind)
    g = k["points"] / k["risk"]; check(f"{kind}: no profit on pure noise ({g.mean():+.3f} R, {len(g)} trades)", abs(g.mean()) < 3.5 * g.std() / len(g) ** .5)
print("\nALL LEVELS TESTS PASSED")
