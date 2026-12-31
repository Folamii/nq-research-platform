"""Checks the live pipeline with a pretend broker. Run: python test_live.py   (sends nothing)"""
import json
import os
import tempfile
from datetime import date

import live
from execution import Broker

os.chdir(tempfile.mkdtemp())
DAY = date(2027, 1, 5)
GOOD = {"max_loss_per_trade": 150, "max_loss_per_day": 150, "max_loss_total": 500,
        "contract": "MNQTEST", "last_trading_day_for_bot": "2027-03-10"}


class Pretend(Broker):
    def __init__(self, path=lambda t: 100.0, bars=30, age=0, cash=5000, mine=0):
        self.path, self.n, self.age, self.cash, self.mine = path, bars, age, cash, mine
        self.t, self.work, self.done = 35990, {}, []
    def position(self): return self.mine + sum(f[2] * f[3] for f in self.done)
    def orders(self): return dict(self.work)
    def fills(self): return list(self.done)
    def account(self): return self.cash
    def price(self): return self.path(self.t), self.age
    def minute_bars(self): return [(f"09:{30 + i}", 110.0, 90.0) for i in range(self.n)]
    def submit(self, oid, side, qty, kind, price): self.work[oid] = dict(side=side, qty=qty, kind=kind, price=price)
    def cancel(self, oid): self.work.pop(oid, None)
    def tick(self, seconds=1):
        for _ in range(int(seconds)):
            self.t += 1; p = self.path(self.t)
            for k, o in list(self.work.items()):
                if o["kind"] == "market" or (p - o["price"]) * o["side"] >= 0:
                    del self.work[k]; self.done.append((f"x{len(self.done)}", k, o["side"], o["qty"], p))


CODE = "APPROVE 1 MNQTEST 110.25 89.75"
def go(b, limits=GOOD, answer=CODE, wait=5, keep=False, stop=False):
    if not keep:
        for f in os.listdir("."): os.remove(f)
    json.dump(limits, open(live.LIMITS_FILE, "w"))
    if stop: open("STOP", "w").close()
    said = []
    def ask(_): b.tick(wait); return answer
    return live.run(b, DAY, lambda: b.t, ask, said.append, b.tick), said


def check(name, ok, info=""):
    print("PASS" if ok else "FAIL", name, "" if ok else info); assert ok, name

rise = lambda t: 100.0 if t < 36300 else 130.0
def blocked(name, b, text, **kw):
    r, _ = go(b, **kw); check(name, text in r and not b.done and not b.work, r)

b = Pretend(rise); r, said = go(b)
check("approved session trades once, closes and records it", "Closed" in r and b.position() == 0 and len(b.done) == 2 and len(live.ledger()) == 1, r)
b2 = Pretend(rise); r, _ = go(b2, keep=True); check("no second trade the same day", "NO TRADE" in r and not b2.done, r)
blocked("blank limits block everything", Pretend(rise), "blank", limits=live.BLANK)
blocked("a wrong approval sends nothing", Pretend(rise), "not approved", answer="yes")
blocked("no answer sends nothing", Pretend(rise), "not approved", answer="")
blocked("a slow approval sends nothing", Pretend(rise), "too late", wait=100)
blocked("a trade limit that is too small blocks", Pretend(rise), "more than your", limits={**GOOD, "max_loss_per_trade": 100})
blocked("old prices block", Pretend(rise, age=660), "seconds old")
blocked("a missing opening minute blocks", Pretend(rise, bars=29), "29 of 30")
blocked("an existing position blocks", Pretend(rise, mine=1), "already has a position")
blocked("a price outside the range blocks", Pretend(lambda t: 130.0), "chase")
blocked("the STOP file blocks", Pretend(rise), "STOP", stop=True)
blocked("a small account blocks", Pretend(rise, cash=100), "account holds less")
blocked("an expired contract blocks", Pretend(rise), "out of date", limits={**GOOD, "last_trading_day_for_bot": "2026-12-18"})
b = Pretend(lambda t: 100.0 if t < 36004 else 130.0); r, _ = go(b, wait=20)
check("price leaving the range during approval blocks", "chase" in r and not b.done, r)
for f in os.listdir("."): os.remove(f)
open(live.LEDGER, "w").write("date,contract,pnl,result\n2027-01-04,X,-400,stop\n")
b = Pretend(rise); r, _ = go(b, keep=True); check("the total loss limit blocks", "total limit" in r and not b.done, r)
b = Pretend(lambda t: 100.0 if t < 36300 else 130.0 if t < 36400 else 60.0); r, _ = go(b)
check("a losing trade is stopped out and recorded", live.ledger()[0][1] < -100 and b.position() == 0, r)
os.remove(live.LEDGER); r, _ = go(b, keep=True)
check("a crash before recording can't hide a loss", len(live.ledger()) == 1 and live.ledger()[0][1] < -100, r)
print("\nALL LIVE PIPELINE TESTS PASSED")
