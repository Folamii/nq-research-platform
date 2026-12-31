"""Checks the archive test. Run: python test_archive_test.py   (made-up prices, temporary folder)"""
import glob, io, json, os, tempfile, threading
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

import numpy as np
import pandas as pd

import archive_test as a
from backtest import load_bars, run_orb

HERE = os.path.dirname(os.path.abspath(__file__))
def check(name, ok):
    print("PASS" if ok else "FAIL", name); assert ok, name

def as_table(bars):
    t = bars.rename(columns=str.lower).copy(); t["timestamp"] = bars.index; return t

def same(bars, **kw):
    d, b = a.mornings(as_table(bars))
    new = a.run(d, b, strict=False, **{"fixed": kw.get("fixed"), "fraction": .2})
    old = run_orb(bars, stop_points=kw.get("fixed"), stop_range_fraction=None if kw.get("fixed") else .2)
    new = new[new.date.isin(old.date)].reset_index(drop=True)
    return len(new) == len(old) and list(new.side) == list(old.side) and np.allclose(new.points, old.points, atol=.006)

bars = load_bars(os.path.join(HERE, "nq_1m.csv"))
check("matches backtest.py on your own data (20% stop)", same(bars))
check("matches backtest.py on your own data (50-point stop)", same(bars, fixed=50))
files = sorted(glob.glob(os.path.join(HERE, "archive_sample", "**", "futures_1min", "*.parquet"), recursive=True))
check("found your free sample week", len(files) == 5)
from archive import load_archive_bars
sample = load_archive_bars(os.path.dirname(files[0]))
check("matches backtest.py on the vendor's sample week", same(sample))

def day(moves):       # quiet opening range 90-110, then given watch bars
    b = np.full((91, 4), 100.0); b[:30, 1], b[:30, 2] = 110, 90
    for i, bar in moves.items(): b[30 + i] = bar
    return b
f = lambda m: a.one_day(day(m), .2, 0)
check("a stop in the entry minute counts as a loss", f({0: (105, 112, 104, 111)})[1] == -4)
check("a jump past the stop fills worse", f({0: (108, 112, 108, 111), 1: (95, 96, 94, 95)})[1] == -15)
b = day({}); b[31:34] = np.nan; b[40:42] = np.nan
check("missing minutes are not traded", a.one_day(b, .2, 0)[0] == "incomplete")

os.chdir(tempfile.mkdtemp())
r = np.random.default_rng(1)
def fake(year, edge):
    rows = []
    for d in pd.bdate_range(f"{year}-01-01", f"{year}-12-31"):
        p = 15000 + np.cumsum(r.normal(0, 8, 91))
        if edge:                                    # plant a real pattern: breakouts keep going
            hi, lo = p[:30].max() + 3, p[:30].min() - 3
            up = np.nonzero((p[30:] > hi) | (p[30:] < lo))[0]
            if len(up): k = 30 + up[0]; p[k:] += np.sign(p[k] - (hi + lo) / 2) * np.linspace(0, 60, 91 - k)
        o = np.r_[p[0], p[:-1]]
        rows.append(pd.DataFrame({"timestamp": pd.date_range(d + pd.Timedelta(minutes=570), periods=91, freq="min"), "symbol": "NQ",
            "open": o, "high": np.maximum(o, p) + 1, "low": np.minimum(o, p) - 1, "close": p, "volume": 1}))
    return pd.concat(rows)
quiet = lambda *x, **k: None
a_print = print
def world(edge):
    folder = tempfile.mkdtemp()
    for y in a.YEARS: fake(y, edge).to_parquet(f"{folder}/nq_{y}.parquet")
    return folder
a.print = quiet
none, real = world(False), world(True)
a.check(none, lambda q: "USE MY ONE CHECK"); check("the check needs a build test first", not os.path.exists(a.CHECK_FILE))
a.build(none); b1 = json.load(open(a.BUILD_FILE)); check("random prices are not called convincing", "Not convincing" in b1["result"])
a.check(none, lambda q: "yes"); check("the one check needs the exact words", not os.path.exists(a.CHECK_FILE))
a.check(none, lambda q: "USE MY ONE CHECK"); c1 = json.load(open(a.CHECK_FILE)); check("random prices fail the check", "FAILED" in c1["result"])
a.check(real, lambda q: "USE MY ONE CHECK"); check("a second check is refused", json.load(open(a.CHECK_FILE)) == c1)
os.remove(a.CHECK_FILE); a.build(real); a.check(real, lambda q: "USE MY ONE CHECK")
c2 = json.load(open(a.CHECK_FILE)); check("a real pattern passes", "PASSED" in c2["result"] and c2["better_than_random"] > 95)
d, bl = a.load(*a.CHECK, real)
check("a report was written", "Running total" in open(a.REPORT, encoding="utf-8").read())

# the downloader, against a pretend website that is sometimes busy
raw = {os.path.basename(x)[:10]: open(x, "rb").read() for x in files}; hits = {"n": 0}
class Site(BaseHTTPRequestHandler):
    def do_GET(self):
        hits["n"] += 1
        if self.path.startswith("/m"):
            if self.headers.get("Authorization") != "Bearer good": self.send_response(401); self.end_headers(); return
            body = json.dumps({"files": [{"date": k, "download_url": f"http://127.0.0.1:{port}/f/{k}"} for k in raw]}).encode()
        elif hits["n"] % 4 == 0: self.send_response(429); self.send_header("Retry-After", "1"); self.end_headers(); return
        else: body = raw[self.path[3:]]
        self.send_response(200); self.end_headers(); self.wfile.write(body)
    def log_message(self, *x): pass
site = HTTPServer(("127.0.0.1", 0), Site); port = site.server_port; threading.Thread(target=site.serve_forever, daemon=True).start()
folder = tempfile.mkdtemp(); a.download(folder, f"http://127.0.0.1:{port}/m", "good", [2026])
dd, bb = a.mornings(pd.read_parquet(f"{folder}/nq_2026.parquet")); sd, sb = a.mornings(as_table(sample))
check("the downloader gives exactly the sample prices", dd == sd and np.array_equal(bb, sb, equal_nan=True))
try: a.download(tempfile.mkdtemp(), f"http://127.0.0.1:{port}/m", "bad", [2026]); ok = False
except SystemExit as e: ok = "refused the key" in str(e)
check("a wrong key gives a clear message", ok)
print("\nALL ARCHIVE TESTS PASSED")
