"""
ORDER SYSTEM - places, protects and closes one trade a day, and survives failures.
Designed by Claude with a review from ChatGPT (2026-12-23).

It is NOT connected to any broker. It has only been run against the pretend broker in
test_execution.py. A real broker would need a small adapter with the five methods in Broker.

The idea: every second, ask the broker what is true, then do the one next safe thing.
Never trust a "sent" message; only trust what the broker reports back.
"""
import json
import os

TICK = 0.25
CONFIRM_SECONDS = 5       # how long an order may stay unconfirmed
QUIET_SECONDS = 15        # nothing open or working for this long before we believe it's over...
LATE_ORDER_SECONDS = 30   # ...and this long since the last order, in case one arrives late


class BrokerError(Exception):
    """The message failed or timed out. The order may or may not have arrived."""


class Broker:
    """What a real broker adapter must provide. side: +1 buy, -1 sell."""
    def position(self): raise NotImplementedError                      # signed number of contracts
    def orders(self): raise NotImplementedError                        # {order id: working order}
    def fills(self): raise NotImplementedError                         # [(fill id, order id, side, qty, price)] today
    def submit(self, oid, side, qty, kind, price): raise NotImplementedError   # kind: "stop" or "market"
    def cancel(self, oid): raise NotImplementedError


class Trader:
    """One session. Call step(now) about once a second. Times are seconds since midnight, Eastern."""

    def __init__(self, broker, path, date, high, low, stop_points=50.0, qty=1,
                 start=36000, cutoff=39600, entry_grace=60, alert=print, stop_requested=lambda: False):
        self.b, self.path, self.alert, self.stop_requested = broker, path, alert, stop_requested
        self.high, self.low, self.points, self.qty = high, low, stop_points, qty
        self.start, self.cutoff, self.grace = start, cutoff, entry_grace
        self.prefix = f"NQBOT-{date}-"
        self.quiet_since, self.mismatch_since, self.gone = None, None, {}
        self.s = {"date": str(date), "phase": "ready", "halted": "", "sent": {}, "closes": 0, "result": ""}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                old = json.load(f)
            if old["date"] == str(date):
                self.s = old                            # restarted during the same session
            elif old["halted"] or old["phase"] != "done":
                self.s.update(phase="stopped", halted=old["halted"] or f"session {old['date']} never finished cleanly")
        self.save()

    # ---- saving: always written BEFORE an order is sent, so a crash can't forget one ----
    def save(self):
        with open(self.path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(self.s, f)
        os.replace(self.path + ".tmp", self.path)

    def send(self, now, name, side, qty, kind, price=None):
        oid = self.prefix + name
        self.s["sent"][oid] = now
        self.save()
        try:
            self.b.submit(oid, side, qty, kind, price)
        except BrokerError:
            pass                                        # the next check shows whether it arrived

    def cancel(self, oids):
        for oid in oids:
            try:
                self.b.cancel(oid)
            except BrokerError:
                pass                                    # tried again on the next check

    def halt(self, why):
        if not self.s["halted"]:
            self.s["halted"] = why
            self.alert("HALT: " + why)
        self.s["phase"] = "closing"
        self.save()

    # ---- one check ----
    def step(self, now):
        if self.s["phase"] in ("done", "stopped"):
            return
        try:
            pos = self.b.position()
            working = {k: v for k, v in self.b.orders().items() if k.startswith(self.prefix)}
            fills = {f[0]: f for f in self.b.fills() if f[1].startswith(self.prefix)}   # repeats collapse
        except BrokerError:
            self.quiet_since, self.gone = None, {}
            return                                      # offline: the stop is resting at the broker

        # The position must equal our own fills. If not, reports are still arriving, or
        # something else is trading the account. Acting now could double or reverse a trade.
        ours = sum(f[2] * f[3] for f in fills.values())
        if pos != ours:
            self.quiet_since = None
            self.mismatch_since = self.mismatch_since if self.mismatch_since is not None else now
            if now - self.mismatch_since > 30 and not self.s["halted"]:
                self.s["halted"] = f"NEEDS YOU: broker shows {pos}, the bot's trades add up to {ours}"
                self.s["phase"] = "closing"
                self.save()
                self.alert("HALT: " + self.s["halted"])
                self.cancel([k for k in working if k.endswith(("buy", "sell"))])
            return
        self.mismatch_since = None

        if self.s["phase"] != "closing":
            if self.stop_requested():
                self.halt("STOP requested")
            elif now >= self.cutoff:
                self.s["phase"] = "closing"
                self.save()
        if self.s["phase"] == "closing":
            return self.close_out(now, pos, working, fills)
        if self.s["phase"] == "ready":
            return self.open_orders(now, pos)
        self.watch(now, pos, working, fills)

    def open_orders(self, now, pos):
        if now < self.start:
            return
        if pos or now > self.start + self.grace:
            self.s.update(phase="closing", result="started too late")
            return self.save()
        self.s["phase"] = "live"
        self.save()
        # Both orders wait at the broker, so the breakout price is really available to us.
        self.send(now, "buy", 1, self.qty, "stop", self.high + TICK)
        self.send(now, "sell", -1, self.qty, "stop", self.low - TICK)

    def watch(self, now, pos, working, fills):
        p, sent = self.prefix, self.s["sent"]
        filled = {f[1] for f in fills.values()}

        def lost(oid):
            """Not working and not filled for several seconds. One glance is not enough,
            because an order leaves the working list a moment before its fill is reported."""
            if oid in working or oid in filled:
                self.gone.pop(oid, None)
                return False
            return now - self.gone.setdefault(oid, now) > CONFIRM_SECONDS

        entries = [p + "buy", p + "sell"]
        got = [e for e in entries if e in filled]

        if len(got) == 2:
            return self.halt("both sides filled in a fast market")
        if abs(pos) > self.qty:
            return self.halt("position is bigger than allowed")
        if not got:
            if any([lost(e) for e in entries]):
                self.halt("an entry order was refused or lost")
            return

        self.cancel([e for e in entries if e in working and e != got[0]])
        if pos == 0:                                    # the stop did its job
            self.s.update(phase="closing", result="stopped out")
            return self.save()

        stop = p + "stop"
        if stop in working:
            if working[stop]["qty"] != abs(pos):
                self.halt("the stop does not cover the position")
        elif stop not in sent:
            side = 1 if pos > 0 else -1
            mine = [f for f in fills.values() if f[1] == got[0]]
            price = sum(f[3] * f[4] for f in mine) / sum(f[3] for f in mine)
            self.send(now, "stop", -side, abs(pos), "stop", price - side * self.points)
        elif lost(stop):
            self.halt("the protective stop was refused or lost")

    def close_out(self, now, pos, working, fills):
        """Cancel everything, CONFIRM it is gone, then close what is left. In that order,
        because a leftover stop could otherwise fire after the close and reverse the trade."""
        if working:
            self.quiet_since = None
            return self.cancel(list(working))
        if pos == 0:
            self.quiet_since = self.quiet_since if self.quiet_since is not None else now
            last_sent = max(self.s["sent"].values(), default=now - LATE_ORDER_SECONDS)
            if now - self.quiet_since >= QUIET_SECONDS and now - last_sent >= LATE_ORDER_SECONDS:
                self.s["phase"] = "done"
                self.s["result"] = self.s["halted"] or self.s["result"] or "closed at the time limit"
                self.save()
            return
        self.quiet_since = None
        last = self.prefix + f"close{self.s['closes']}"
        if self.s["closes"] and now - self.s["sent"].get(last, 0) <= CONFIRM_SECONDS:
            return                                      # give the last close time to report back
        if self.s["closes"]:
            self.cancel([last])
        if self.s["closes"] == 5:
            self.alert("NEEDS YOU: five attempts to close have not worked. Close it in the broker's app.")
        self.s["closes"] += 1
        self.send(now, f"close{self.s['closes']}", -1 if pos > 0 else 1, abs(pos), "market")
