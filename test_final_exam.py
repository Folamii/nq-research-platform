"""Checks final_exam.py with pretend prices. Run: python test_final_exam.py"""
import json, os, subprocess, sys, tempfile
import numpy as np, pandas as pd
import final_exam as x, weak_close_test as w
HERE = os.path.dirname(os.path.abspath(__file__))
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
os.chdir(tempfile.mkdtemp()); rng = np.random.default_rng(2)
class Store:
    def __init__(s, a, b, lift): s.a, s.b, s.lift = a, b, lift
    def to_df(s):
        out, weak = [], False
        for d in pd.bdate_range(s.a, pd.Timestamp(s.b) + pd.Timedelta(days=3)):
            i = pd.date_range(f"{d.date()} 09:30", periods=390, freq="min", tz="America/New_York").tz_convert("UTC")
            step = rng.normal(0, .0005, 390); step[0] += s.lift if weak else 0
            c = 15000 * np.exp(np.cumsum(step)); o = np.r_[c[0], c[:-1]]; weak = (c[384] - c[:385].min()) / np.ptp(c[:385]) < .2
            c = c / c[0] * (15000 * (1 + step[0])); o = np.r_[c[0], c[:-1]]
            out.append(pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c, "volume": 1, "instrument_id": d.year * 10 + d.quarter}, index=i))
        return pd.concat(out)
class Fake:
    def __init__(s, price=1.6, lift=0.): s.price, s.lift, s.got, s.metadata, s.timeseries = price, lift, [], s, s
    def get_cost(s, **k): return s.price
    def get_range(s, start, end, **k): s.got.append((start, end)); return Store(start, end, s.lift)
quiet = lambda *a: None
c = Fake(); check("nothing is bought without a yes", not x.download(c, lambda q: "", quiet) and not c.got)
c = Fake(); check("yes downloads seven years", x.download(c, lambda q: "yes", quiet) and len(c.got) == 7)
check("asks for nothing outside 2020 to October 2026", c.got[0][0] == "2020-01-01" and c.got[-1][1] == "2026-11-01", c.got)
last = pd.read_parquet("exam_prices/nq_2026.parquet")["timestamp"]; check("November 2026 is thrown away", last.max() < pd.Timestamp("2026-11-01"))
t = w.nights(*x.load()); w.TRIES = 1000; said = []; r = x.exam(lambda *a: said.append(" ".join(map(str, a))))
check("the result is saved", json.load(open(x.RESULT)) == r)
h = w.held(t)[1]; k = x.trades(h); check("trades add up to the nights", np.isclose(k["percent"].sum(), h["percent"].sum()) and len(k) == h["new"].sum())
check("the week already seen is left out", r["nights"] <= len(h))
os.remove(x.RESULT); import shutil; shutil.rmtree("exam_prices"); c = Fake(lift=.02); x.download(c, lambda q: "yes", quiet); good = x.exam(quiet); check("a strong real edge passes", good["passed"], good)
d = tempfile.mkdtemp()
for f in ("final_exam.py", "free_test.py", "ideas.py", "archive_test.py", "weak_close_test.py", "backtest.py"): shutil.copy(os.path.join(HERE, f), d)
shutil.copy(x.RESULT, d); out = subprocess.run([sys.executable, "final_exam.py"], cwd=d, capture_output=True, text=True).stdout
check("it can't be taken twice", "already taken" in out and "PASSED" in out, out)
print("\nALL FINAL EXAM CHECKS PASSED")
