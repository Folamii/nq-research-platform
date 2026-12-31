"""Tries to break the order system with a pretend broker that fails on purpose.
Run: python test_execution.py          (takes under a minute; no internet or account used)"""
import os
import random
import sys
import tempfile

from execution import Broker, BrokerError, Trader

START, CUTOFF = 36000, 36240      # a short pretend session: 4 minutes


class FakeBroker(Broker):
    def __init__(self, r, trouble=0.0):
        self.r, self.trouble, self.t, self.price = r, trouble, 0, 100.0
        self.work, self.done, self.seen_ids, self.queue = {}, [], set(), []
        self.pos, self.offline_until, self.worst, self.naked, self.max_naked = 0, -1, 0, 0, 0
        self.rules, self.rejected = {}, []       # rules: scripted faults for named orders

    def bad(self, scale=1.0):
        return self.r.random() < self.trouble * scale

    def check(self):
        if self.t < self.offline_until:
            raise BrokerError("offline")

    # reports can lag reality, separately for position and fills
    def position(self):
        self.check()
        return sum(f["side"] * f["qty"] for f in self.done if f["pos_at"] <= self.t)

    def orders(self):
        self.check()
        return {k: dict(v) for k, v in self.work.items()}

    def fills(self):
        self.check()
        out = [(f["id"], f["oid"], f["side"], f["qty"], f["price"]) for f in self.done if f["fill_at"] <= self.t]
        self.r.shuffle(out)
        return out + (out[:1] if self.bad() else [])           # sometimes repeats a report

    def submit(self, oid, side, qty, kind, price):
        self.check()
        rule = next((v for k, v in self.rules.items() if oid.endswith(k)), None)
        if rule == "drop" or self.bad(.5): raise BrokerError("never arrived")
        if rule == "reject" or self.bad(.5): self.rejected.append(oid); return
        delay = self.r.randint(1, 9) if rule == "slow" or self.bad(.5) else 0
        self.queue.append((self.t + delay, "new", oid, dict(side=side, qty=qty, kind=kind, price=price)))
        self.deliver()
        if rule == "lost reply" or self.bad(): raise BrokerError("reply lost")

    def cancel(self, oid):
        self.check()
        if self.bad(): raise BrokerError("never arrived")
        self.queue.append((self.t + (self.r.randint(1, 6) if self.bad(3) else 0), "cancel", oid, None))
        self.deliver()

    def deliver(self):
        for item in [q for q in self.queue if q[0] <= self.t]:
            self.queue.remove(item)
            _, what, oid, o = item
            if what == "cancel": self.work.pop(oid, None)
            elif oid not in self.seen_ids:                      # brokers refuse a repeated id
                self.seen_ids.add(oid); self.work[oid] = o
        self.match()

    def match(self):
        for oid, o in list(self.work.items()):
            hit = o["kind"] == "market" or (self.price - o["price"]) * o["side"] >= 0
            if hit:
                del self.work[oid]
                self.pos += o["side"] * o["qty"]
                self.worst = max(self.worst, abs(self.pos))
                lag = lambda: self.t + (self.r.randint(1, 5) if self.bad(2) else 0)
                self.done.append(dict(id=f"x{len(self.done)}", oid=oid, side=o["side"], qty=o["qty"],
                                      price=self.price, pos_at=lag(), fill_at=lag()))

    def tick(self, t, move):
        self.t = t; self.price += move
        if self.bad(.15): self.offline_until = t + self.r.randint(2, 40)
        self.deliver()
        covered = any(k.endswith("stop") for k in self.work)
        self.naked = self.naked + 1 if self.pos and not covered and t >= self.offline_until else 0
        self.max_naked = max(self.max_naked, self.naked)


def session(seed=0, trouble=0.0, moves=None, rules=None, crash=(), stop_at=None, begin=START - 5, setup=None):
    r = random.Random(seed)
    path = os.path.join(tempfile.gettempdir(), f"nqtest{os.getpid()}.json")
    if os.path.exists(path): os.remove(path)
    b = FakeBroker(r, trouble); b.rules = rules or {}
    if setup: setup(b)
    alerts, clock = [], {"t": 0}
    make = lambda: Trader(b, path, "TEST", 120.0, 80.0, start=START, cutoff=CUTOFF, alert=alerts.append,
                          stop_requested=lambda: stop_at is not None and clock["t"] >= stop_at)
    tr = make()
    for t in range(begin, CUTOFF + 900):
        if t == CUTOFF + 300: b.trouble, b.offline_until = 0.0, -1     # the broker recovers in the end
        clock["t"] = t
        move = moves(t - START) if moves else (r.gauss(0, 2.5) + (r.choice([-1, 1]) * r.uniform(30, 130) if r.random() < .004 else 0))
        b.tick(t, move)
        if t in crash or (trouble and r.random() < .01): tr = make()   # program crashed and restarted
        tr.step(t)
        if tr.s["phase"] in ("done", "stopped") and not b.queue and t > CUTOFF + 320: break
    return b, tr, alerts


n = 0
def check(name, ok):
    global n; n += 1
    print("PASS" if ok else "FAIL", name)
    if not ok: sys.exit(1)


up = lambda s: 25 if s == 10 else 0
clean = lambda b: b.pos == 0 and not b.work
b, t, a = session(moves=lambda s: 0);             check("no breakout: no trade, nothing left behind", clean(b) and not b.done and not a)
b, t, a = session(moves=up);                      check("breakout, then closed at the time limit", clean(b) and len(b.done) == 2 and not a)
b, t, a = session(moves=lambda s: up(s) - (60 if s == 50 else 0)); check("stop loss works", clean(b) and t.s["result"] == "stopped out" and len(b.done) == 2)
b, t, a = session(moves=lambda s: -25 if s == 10 else 0); check("short side works", clean(b) and b.done[0]["side"] == -1)
b, t, a = session(moves=lambda s: 25 if s == 10 else -60 if s == 11 else 0); check("both sides hit within a second: ends flat", clean(b))
b, t, a = session(moves=up, rules={"-stop": "reject"}); check("stop refused: closes the trade and halts", clean(b) and "protective" in t.s["halted"] and b.max_naked <= 10)
b, t, a = session(moves=up, rules={"-stop": "drop"}); check("stop never arrives: closes and halts", clean(b) and t.s["halted"])
b, t, a = session(moves=up, rules={"-stop": "lost reply"}); check("stop accepted but reply lost: no duplicate", clean(b) and not t.s["halted"] and len(b.done) == 2)
b, t, a = session(moves=up, rules={"-buy": "lost reply", "-sell": "lost reply"}); check("entry replies lost: no duplicates", clean(b) and not t.s["halted"] and b.worst == 1)
b, t, a = session(moves=lambda s: 0, rules={"-sell": "reject"}); check("one entry refused: cancels the other and halts", clean(b) and t.s["halted"])
b, t, a = session(moves=up, rules={"close1": "reject", "close2": "drop"}); check("closing order refused twice: keeps trying", clean(b) and t.s["closes"] == 3)
b, t, a = session(moves=up, rules={"close1": "slow"}); check("slow closing order: still ends flat", clean(b))
b, t, a = session(moves=up, crash=(START + 11, START + 12, START + 60, CUTOFF + 1)); check("crashes at the worst moments: same single trade", clean(b) and b.worst == 1 and len(b.done) == 2)
def off(b): b.tick_, b.tick = b.tick, lambda t, m: (setattr(b, "offline_until", START + 100 if START + 12 <= t < START + 100 else CUTOFF + 60 if CUTOFF - 5 <= t < CUTOFF + 60 else -1), b.tick_(t, m))
b, t, a = session(moves=up, setup=off); check("offline mid-trade and at the close: closes after reconnecting", clean(b))
b, t, a = session(moves=up, stop_at=START + 40); check("emergency stop closes the trade", clean(b) and t.s["halted"] == "STOP requested")
b, t, a = session(moves=up, begin=START + 120); check("started late: doesn't chase", clean(b) and not b.done)
def own(b): b.pos = 1; b.done.append(dict(id="you", oid="MANUAL", side=1, qty=1, price=100, pos_at=0, fill_at=0)); b.work["MANUAL-stop"] = dict(side=-1, qty=1, kind="stop", price=1)
b, t, a = session(moves=lambda s: 0, setup=own); check("your own position is left alone, and it asks for you", b.pos == 1 and "MANUAL-stop" in b.work and "NEEDS YOU" in t.s["halted"])
path = os.path.join(tempfile.gettempdir(), f"nqtest{os.getpid()}.json")
t2 = Trader(FakeBroker(random.Random(1)), path, "NEXT-DAY", 120, 80, alert=lambda x: 0); check("a halt survives into the next day", t2.s["phase"] == "stopped")

RUNS = 5000
bad, halts, trades, worst, naked = [], 0, 0, 0, (0, 0)
for seed in range(RUNS):
    b, t, a = session(seed, trouble=random.Random(seed).choice([.02, .05, .12]))
    trades += bool(b.done); halts += bool(t.s["halted"]); worst = max(worst, b.worst); naked = max(naked, (b.max_naked, seed))
    if not clean(b) or t.s["phase"] not in ("done",): bad.append((seed, b.pos, list(b.work), t.s))
print(f"\n{RUNS} random sessions full of failures: {trades} traded, {halts} halted for safety")
print(f"Largest position ever held: {worst} contract(s). Longest time online without a stop: {naked[0]} seconds (session {naked[1]})")
if bad: print("PROBLEMS:", len(bad), bad[:3])
check("every session ended flat with no orders left", not bad)
print("\nALL ORDER SYSTEM TESTS PASSED")
