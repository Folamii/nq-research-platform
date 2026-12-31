"""Checks weak_close_bot.py on pretend days, with prices arriving 11 minutes late. Run: python test_weak_close_bot.py"""
import json, os, tempfile
from datetime import date
import numpy as np, pandas as pd
import weak_close_bot as w, weak_close_test as rule
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
E = "America/New_York"
def day(d, close, base=20000.0, until="16:59", gap=0):
    """One session. `close` is where it stands at 2:55 Central inside a 200-point range."""
    i = pd.date_range(f"{d} 09:30", f"{d} {until}", freq="min", tz=E); n = len(i)
    c = np.full(n, base + 100.0); c[20:40] = base + 200; c[60:90] = base; c[300:] = base + 200 * close
    if n > 386: c[386:] = base + 200 * close + np.arange(n - 386) * .5       # drifts, so late prices differ
    df = pd.DataFrame({"Open": c, "High": c, "Low": c, "Close": c, "Volume": 1}, index=i)
    return df.drop(df.index[100:100 + gap])
def play(days, start, end, delay=11, off=(), hook=None):
    """Runs the real loop on a pretend clock. off: (from, to) times when the bot isn't running."""
    os.chdir(tempfile.mkdtemp()); allbars = pd.concat(days); t = {"now": pd.Timestamp(start, tz=E)}; sold, said = [], []; end = pd.Timestamp(end, tz=E)
    class Over(Exception): pass
    def get():
        b = allbars[allbars.index <= t["now"] - pd.Timedelta(minutes=delay)]
        return b[b.index > t["now"] - pd.Timedelta(days=6)]
    def sleep(x):
        t["now"] += pd.Timedelta(seconds=x)
        if hook: hook(t["now"])
        if t["now"] >= end: raise Over
        for a, b in off:
            if pd.Timestamp(a, tz=E) <= t["now"] < pd.Timestamp(b, tz=E): t["now"] = pd.Timestamp(b, tz=E); raise InterruptedError
    while True:
        try: w.run(get, lambda: t["now"], sleep, lambda *a: said.append(" ".join(map(str, a))), sold.append); break
        except InterruptedError: continue
        except Over: break
    return json.load(open(w.STATE)), sold, said
A, B, C = "2027-01-05", "2027-01-06", "2027-01-07"                          # Tue, Wed, Thu
s, sold, said = play([day(A, .1), day(B, .6, 20300)], f"{A} 09:00", f"{B} 18:00")
check("buys a weak close and sells the next afternoon", len(sold) == 1 and s["position"] is None, said)
r = sold[0]; check("tests' price is 2:56", r["test_entry"] == 20020.0 and r["test_exit"] == 20420.0, r)
check("its own price comes after it could know", r["bought_CT"] >= f"{A} 15:07" and r["entry"] > r["test_entry"], r)
check("money adds up", np.isclose(r["pnl"], (r["exit"] - r["entry"] - 1) * 2) and np.isclose(s["balance"], 100000 + r["pnl"]), r)
check("the page was drawn", "Weak-close bot" in open(w.PAGE, encoding="utf-8").read())
real, w.draw = w.draw, lambda *a: None
s, sold, _ = play([day(A, .5)], f"{A} 09:00", f"{A} 18:00"); check("an ordinary close does nothing", not sold and not s["position"] and s["checked"] == A)
s, sold, _ = play([day(A, .1), day(B, .15), day(C, .9)], f"{A} 09:00", f"{C} 18:00"); check("weak twice is one longer trade", len(sold) == 1 and sold[0]["bought_CT"][:10] == A and sold[0]["sold_CT"][:10] == C, sold)
s, sold, _ = play([day(A, .1), day(B, .9, until="12:59"), day(C, .9)], f"{A} 09:00", f"{C} 18:00"); check("holds through a short day", len(sold) == 1 and sold[0]["sold_CT"][:10] == C, sold)
s, sold, _ = play([day(A, .1, gap=30)], f"{A} 09:00", f"{A} 18:00"); check("no trade when prices are missing", not s["position"] and "missing" in s["note"])
s, sold, _ = play([day(A, .1), day(C, .9)], f"{A} 09:00", f"{C} 18:00"); check("holds over a holiday", len(sold) == 1 and sold[0]["sold_CT"][:10] == C, sold)
s, sold, _ = play([day(A, .1), day(B, .9)], f"{A} 09:00", f"{B} 18:00", off=[(f"{A} 16:12", f"{B} 10:00")]); check("a restart keeps the position", len(sold) == 1 and sold[0]["bought_CT"][:10] == A, sold)
s, sold, _ = play([day(A, .1)], f"{A} 17:20", f"{A} 19:00"); check("starting too late doesn't chase", not s["position"] and not s["order"] and "too late" in s["note"], s)
s, sold, _ = play([day(A, .1, until="16:05"), day(B, .5)], f"{A} 09:00", f"{B} 11:00"); check("a buy that can't fill is dropped, not filled tomorrow", not s["position"] and not s["order"], s)
s, sold, _ = play([day(A, .1), day(B, .9)], f"{A} 09:00", f"{B} 18:00", off=[(f"{B} 15:00", f"{B} 17:40")]); check("a missed sale still happens", len(sold) + bool(s["order"]) == 1, (s, sold))
q = "2027-03-18"; s, sold, _ = play([day(q, .1)], f"{q} 09:00", f"{q} 18:00"); check("no trade when the contract changes", not s["position"] and w.switch_night(date(2027, 3, 19)) and not w.switch_night(date(2027, 3, 12)) and not w.switch_night(date(2027, 1, 15)))
def stop(now):
    if now >= pd.Timestamp(f"{B} 10:00", tz=E): open(w.STOP, "w").close()
s, sold, _ = play([day(A, .1), day(B, .9)], f"{A} 09:00", f"{B} 18:00", hook=stop); check("STOP sells and turns off", len(sold) == 1 and sold[0]["why"] == "STOP file" and not s["position"], sold)
s, sold, _ = play([day(A, .1), day(B, .5, 12000)], f"{A} 09:00", f"{B} 18:00"); check("a crash past 15% sells and turns it off", s["stopped"] and sold[0]["why"] == "Account limit", (s, sold))
def bad(*a): raise ConnectionError("offline")
st = w.load_state(); os.chdir(tempfile.mkdtemp()); n = {"k": 0}
def few(x):
    n["k"] += 1
    if n["k"] > 5: open(w.STOP, "w").close()
w.run(bad, lambda: pd.Timestamp(f"{A} 12:00", tz=E) + pd.Timedelta(minutes=4 * n["k"]), few, lambda *a: None, bad); check("survives losing the internet", True)
w.draw = lambda *a: None                                      # drawing 45 days of pages is slow
rng = np.random.default_rng(4); ds = pd.bdate_range("2027-04-05", periods=45); days, blocks, wl = [], [], []
for d in ds:
    x = 20000 + np.cumsum(rng.normal(0, 6, 450)); i = pd.date_range(f"{d.date()} 09:30", periods=450, freq="min", tz=E)
    days.append(pd.DataFrame({"Open": np.r_[x[0], x[:-1]], "High": np.maximum(x, np.r_[x[0], x[:-1]]), "Low": np.minimum(x, np.r_[x[0], x[:-1]]), "Close": x, "Volume": 1}, index=i))
    blocks.append((d.date(), days[-1][["Open", "High", "Low", "Close"]].to_numpy()[:390], 0.0))
s, sold, said = play(days, f"{ds[0].date()} 09:00", f"{ds[-1].date()} 18:00")
h = rule.held(rule.nights(blocks, {b[0]: 1 for b in blocks}))[1]; want = (h.groupby(h["new"].cumsum())["points"].sum() - 1).round(2).tolist(); got = [round(r["test_pnl"] / 2, 2) for r in sold]
check(f"at the tests' prices it matches the tested rule on 45 random days ({len(got)} trades)", len(got) >= 5 and np.allclose(got, want[:len(got)], atol=.02) and len(want) - len(got) <= 1, (got, want))
print("\nALL WEAK-CLOSE BOT TESTS PASSED")
