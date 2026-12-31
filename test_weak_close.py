"""Checks weak_close_test.py on made-up days. Run: python test_weak_close.py"""
import datetime as dt
import numpy as np, pandas as pd
import weak_close_test as w
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
def day(k, close, late=None, buy=None):
    b = np.full((390, 4), 100.0); b[10, 1], b[11, 2] = 110, 90; b[384] = [close] * 4; b[385:] = close if buy is None else buy
    if late: b[388, 2] = late
    return (dt.date(2015, 1, 5) + dt.timedelta(days=k), b, 100.0)
days = [day(0, 92), day(1, 93), day(2, 105), day(3, 91), day(4, 100)]
c = {d[0]: 1 for d in days}; t, h = w.held(w.nights(days, c))
check("holds only after weak closes", list(h["date"]) == [days[i][0] for i in (0, 1, 3)], h)
check("cost is paid once for back-to-back nights", list(h["new"]) == [True, False, True], h)
check("profit runs from 2:56 to the next 2:56", np.allclose(h["points"], [1, 12, 9]) and np.isclose(h["percent"].iloc[0], 0), h)
c2 = {**c, days[4][0]: 2}; check("no trade over a contract change", len(w.held(w.nights(days, c2))[1]) == 2)
x = [day(0, 92, late=50), day(1, 100)]; y = [day(0, 92), day(1, 100)]
check("a drop after 2:55 can't change the decision", w.nights(x, c)["place"][0] == w.nights(y, c)["place"][0])
rng = np.random.default_rng(0); D = pd.bdate_range("2010-06-08", "2019-12-31").date; ok = 0
for s in range(40):
    p = pd.DataFrame({"date": D[:-1], "until": D[1:], "place": rng.random(len(D) - 1), "price": 4000.0, "points": rng.normal(2.4, 44, len(D) - 1), "dip": 0.0, "ok": True})
    w.TRIES = 400; ok += all(w.judge(*w.held(p))[4].values())
check("random signals in a rising market rarely pass (40 tries)", ok <= 4, ok)
print(f"({ok} of 40 passed by luck)\nALL WEAK CLOSE CHECKS PASSED")
