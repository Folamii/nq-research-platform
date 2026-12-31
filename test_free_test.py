"""Checks free_test.py with pretend prices and a pretend Databento. Run: python test_free_test.py"""
import os, tempfile
import numpy as np, pandas as pd
import free_test as f
def check(name, ok, info=""): print("PASS" if ok else "FAIL", name, "" if ok else info); assert ok, name
os.chdir(tempfile.mkdtemp()); rng = np.random.default_rng(3)
class Store:
    def __init__(s, a, b): s.a, s.b = a, b
    def to_df(s):
        out = []
        for d in pd.bdate_range(s.a, pd.Timestamp(s.b) + pd.Timedelta(days=2)):      # hands over a bit too much on purpose
            i = pd.date_range(f"{d.date()} 09:30", periods=390, freq="min", tz="America/New_York").tz_convert("UTC")
            c = 2000 * np.exp(np.cumsum(rng.normal(0, .0004, 390))); o = np.r_[2000, c[:-1]]
            out.append(pd.DataFrame({"open": o, "high": np.maximum(o, c) + .25, "low": np.minimum(o, c) - .25, "close": c,
                                     "volume": 5, "instrument_id": d.year * 10 + d.quarter}, index=i))
        return pd.concat(out)
class Fake:
    def __init__(s, price=1.5, broken=None):
        s.price, s.broken, s.got, s.asked, s.metadata, s.timeseries = price, broken, [], [], s, s
    def get_cost(s, start, end, **k): s.asked.append((start, end)); return s.price
    def get_range(s, start, end, **k):
        assert k == f.ASK
        if start[:4] == s.broken: raise ConnectionError("no")
        s.got.append(start[:4]); return Store(start, end)
said = []; say = lambda *a: said.append(" ".join(map(str, a)))
c = Fake(); check("nothing is bought without a yes", not f.download(c, lambda q: "no", say) and not c.got)
c = Fake(9.0); check("too expensive is refused without asking", not f.download(c, lambda q: 1 / 0, say) and not c.got)
c = Fake(broken="2013"); check("a failed year stops cleanly", not f.download(c, lambda q: "yes", say) and c.got == ["2010", "2011", "2012"])
c = Fake(); check("it carries on where it stopped", f.download(c, lambda q: " Yes ", say) and c.got[0] == "2013" and len(c.got) == 7)
check("never asks for 2020 or later", all(e <= "2020-01-01" for _, e in c.asked))
last = pd.read_parquet(f.path(2019)); check("2020 prices are thrown away", last["timestamp"].dt.year.max() == 2019)
days, rolled = f.days_without_rolls(); check("contract-change days are left out", rolled == 38 and len(days) > 2300, (rolled, len(days)))
said.clear(); marks = f.test(say); check("random prices don't pass", not all(marks.values()), said); print("\n".join(said))
mk = lambda y: pd.DataFrame([(pd.Timestamp(f"{k}-03-01").date() + pd.Timedelta(days=i), v / 50 + (.001 if i % 2 else -.001)) for k, v in y.items() for i in range(50)], columns=["date", "percent"])
ok = f.verdict(mk({2010: 3, 2011: 4, 2012: 2, 2013: 3, 2014: 2, 2015: 3}))[2]; check("steady profit passes", all(ok.values()), ok)
bad = f.verdict(mk({2010: -1, 2011: 30, 2012: -1, 2013: 0.1, 2014: -1, 2015: 0.1}))[2]; check("one lucky year fails", not bad["Still made money without its best year"], bad)
print("\nALL FREE TEST CHECKS PASSED")
