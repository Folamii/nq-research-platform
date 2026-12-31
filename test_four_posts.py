"""Checks four_posts_test.py on made-up prices. Run: python test_four_posts.py"""
import numpy as np, pandas as pd
import four_posts_test as F
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
def P(rows): return pd.DataFrame(rows, columns=["Open", "High", "Low", "Close"], index=pd.bdate_range("2020-01-01", periods=len(rows))).assign(Volume=1.)
no = lambda n: np.zeros(n, bool)
p = P([(10, 11, 9, 10), (10, 11, 9.5, 10.5), (11, 12, 10.5, 11.5), (12, 13, 11, 12), (8.2, 9.5, 8, 9), (9, 10, 8, 9)]); sig = np.array([1, 0, 0, 0, 0, 0]); d = np.full(6, 1.5)
check("enters at the next open; a gap past the stop fills at the open", F.play(p, (sig, no(6), no(6), d)) == [(1, 4, 1, 10, 8.2)], F.play(p, (sig, no(6), no(6), d)))
x = no(6); x[2] = True
check("a signal exit fills at the next open", F.play(p, (sig, x, no(6), d)) == [(1, 3, 1, 10, 12)])
check("stop inside a candle", F.play(p, (sig, no(6), no(6), np.full(6, .4))) == [(1, 1, 1, 10, 9.6)])
check("target", F.play(p, (sig, no(6), no(6), d), reward=1) == [(1, 2, 1, 10, 11.5)])
check("stop first when both are touched", F.play(p, (sig, no(6), no(6), np.full(6, .5)), reward=1) == [(1, 1, 1, 10, 9.5)])
check("time exit", F.play(p, (sig, no(6), no(6), np.full(6, np.nan)), days=2) == [(1, 3, 1, 10, 12)])
e = no(6); e[2] = True
check("out at the close when the contract ends", F.play(p, (sig, no(6), no(6), d), last_ok=e) == [(1, 2, 1, 10, 11.5)])
check("a short's stop is above", F.play(p, (-sig, no(6), no(6), d), long_only=False) == [(1, 2, -1, 10, 11.5)], F.play(p, (-sig, no(6), no(6), d), long_only=False))
rng = np.random.default_rng(3); c = 100 * np.exp(np.cumsum(rng.normal(0, .01, 900))); o = np.r_[100, c[:-1]] * np.exp(rng.normal(0, .003, 900))
q = P(np.c_[o, np.maximum(o, c) * 1.004, np.minimum(o, c) * .996, c]).assign(Volume=rng.integers(50, 200, 900) * 1.)
for f in (F.stack, F.quant, F.breakout):
    full = f(q); ok = True
    for cut in (300, 555, 801):
        part = f(q.iloc[:cut]); ok &= all(np.array_equal(np.nan_to_num(a[:cut]), np.nan_to_num(b)) for a, b in zip(full, part))
    check(f"{f.__name__} never looks ahead ({int((full[0] != 0).sum())} signals)", ok and (full[0] != 0).any())
# separate, slow versions of the indicators
a, h, l, c = None, q["High"].tolist(), q["Low"].tolist(), q["Close"].tolist(); tr = [h[0] - l[0]] + [max(h[i], c[i-1]) - min(l[i], c[i-1]) for i in range(1, 900)]
for v in tr: a = v if a is None else a + (v - a) / 14
check("ATR", abs(a - F.atr(q).iloc[-1]) < 1e-9)
m = c[0]
for v in c[1:]: m = m + (v - m) / (0.6 * 14 * pow(v / m, 4))
check("McGinley", abs(m - F.mcginley(q["Close"])[-1]) < 1e-9)
t = P([(100 + i, 101 + i, 99 + i, 100.5 + i) for i in range(60)] + [(160 - 3 * i, 161 - 3 * i, 157 - 3 * i, 158 - 3 * i) for i in range(40)]); s = F.supertrend(t)
check("Supertrend is up in a rise and down in a fall", (s[15:58] == 1).all() and (s[75:] == -1).all())
check("ADX is high in a steady trend", F.adx(t).iloc[55] > 60)
print("\nALL TESTS PASSED")
