"""
LIVE PIPELINE:  Data -> Signal -> Risk Control -> Human Approval -> Live Execution

There is no paper-trading step here: Kennedy removed it on 2026-12-23.
Orders use REAL MONEY once a broker is connected. None is connected yet, so nothing can be sent.

    python live.py --check     show what is still missing; never sends anything
    python live.py             run this morning's session (start before 9:00 am Central)

A person must type the approval. It can't be scheduled, and there is no setting to skip it.
EMERGENCY STOP: create a file named STOP in this folder.
"""
import csv
import json
import os
import sys
import time
from datetime import date

import pandas as pd

from execution import Trader

POINT_VALUE, STOP_POINTS, QTY = 2.0, 50.0, 1      # one micro contract; this is a hard maximum
FEES = 1.50                                       # dollars, in and out: check your broker's real fee
SLIP_ALLOWANCE = 10.0                             # points a stop could fill worse than its price
WORST_CASE = (STOP_POINTS + SLIP_ALLOWANCE) * POINT_VALUE * QTY + FEES
MAX_PRICE_AGE = 5                                 # seconds
APPROVAL_SECONDS = 90
OPEN, RANGE_DONE, ENTRY_DEADLINE, CUTOFF = 34200, 36000, 36120, 39600    # seconds since midnight, Eastern

LIMITS_FILE, LEDGER, STATE = "risk_limits.json", "live_ledger.csv", "live_state.json"
BLANK = {"max_loss_per_trade": None, "max_loss_per_day": None, "max_loss_total": None,
         "contract": None, "last_trading_day_for_bot": None}


# ---- 1. DATA ----
def connect_broker():
    """A real adapter goes in broker_live.py with connect(contract). It must provide the five methods
    in execution.Broker, plus account() -> dollars, price() -> (price, age in seconds) and
    minute_bars() -> today's finished 1-minute bars as [(minute 'HH:MM' Eastern, high, low)]."""
    try:
        import broker_live
    except ModuleNotFoundError:
        return None
    return broker_live.connect


# ---- 2. SIGNAL ----
def make_plan(bars):
    """The frozen rule: orders just outside the 9:30-9:59 range. Every minute must be there."""
    window = {m: (h, l) for m, h, l in bars if "09:30" <= m <= "09:59"}
    if len(window) != 30:
        return None, f"only {len(window)} of 30 opening minutes arrived"
    return {"high": max(h for h, l in window.values()), "low": min(l for h, l in window.values())}, ""


# ---- 3. RISK CONTROL: every line must pass; there is no override ----
def load_limits():
    if not os.path.exists(LIMITS_FILE):
        with open(LIMITS_FILE, "w", encoding="utf-8") as f:
            json.dump(BLANK, f, indent=2)
    with open(LIMITS_FILE, encoding="utf-8") as f:
        return {**BLANK, **json.load(f)}


def limit_problems(x, today):
    out = [f"{k} is blank in {LIMITS_FILE}" for k in BLANK if x[k] in (None, "")]
    if out:
        return out
    money = [x["max_loss_per_trade"], x["max_loss_per_day"], x["max_loss_total"]]
    if not all(isinstance(m, (int, float)) and not isinstance(m, bool) and m > 0 for m in money):
        return ["the three loss limits must be numbers above zero, without $ signs"]
    if not money[0] <= money[1] <= money[2]:
        out.append("limits must go up: per trade, then per day, then total")
    if WORST_CASE > money[0]:
        out.append(f"one trade can lose about ${WORST_CASE:.2f}, more than your ${money[0]:.2f} limit")
    try:
        if date.fromisoformat(x["last_trading_day_for_bot"]) < today:
            out.append("the contract month is out of date; update contract and last_trading_day_for_bot")
    except (TypeError, ValueError):
        out.append("last_trading_day_for_bot must look like 2027-03-10")
    return out


def ledger():
    if not os.path.exists(LEDGER):
        return []
    with open(LEDGER, newline="", encoding="utf-8") as f:
        return [(r["date"], float(r["pnl"])) for r in csv.DictReader(f)]


def risk_problems(x, today, broker, plan):
    out = limit_problems(x, today)
    if out:
        return out
    rows = ledger()
    lost_today = -min(0.0, sum(p for d, p in rows if d == str(today)))
    lost_total = -min(0.0, sum(p for d, p in rows))
    if any(d == str(today) for d, p in rows):
        out.append("already traded today")
    if lost_today + WORST_CASE > x["max_loss_per_day"]:
        out.append("another loss could pass your daily limit")
    if lost_total + WORST_CASE > x["max_loss_total"]:
        out.append("another loss could pass your total limit")
    if os.path.exists("STOP"):
        out.append("STOP file is present")
    if broker.position() or broker.orders():
        out.append("the account already has a position or working orders")
    if broker.account() < x["max_loss_total"]:
        out.append("the account holds less than your total loss limit")
    price, age = broker.price()
    if age > MAX_PRICE_AGE:
        out.append(f"prices are {age:.0f} seconds old; the limit is {MAX_PRICE_AGE}")
    if not plan["low"] <= price <= plan["high"]:
        out.append("price already left the range; the bot doesn't chase")
    return out


# ---- 4. HUMAN APPROVAL ----
def approve(plan, x, clock, ask, say):
    code = f"APPROVE {QTY} {x['contract']} {plan['high'] + .25:.2f} {plan['low'] - .25:.2f}"
    passed = "not checked yet (run python gates.py)"
    if os.path.exists("gates.csv"):
        with open("gates.csv", newline="", encoding="utf-8") as f:
            g = [r["result"] for r in csv.DictReader(f)]
        passed = f"{g.count('PASS')} of {len(g)} passed"
    rows = ledger()
    say(f"""
================ REAL MONEY: YOUR APPROVAL IS NEEDED ================
  Buy  {QTY} {x['contract']} if price rises to {plan['high'] + .25:.2f}
  Sell {QTY} {x['contract']} if price falls to {plan['low'] - .25:.2f}   (whichever comes first)
  Stop {STOP_POINTS:.0f} points away. Closed by 10:00 am Central.
  Likely loss if wrong: about ${STOP_POINTS * POINT_VALUE * QTY + FEES:.2f}. A fast market can make it bigger.
  Real results so far: ${sum(p for d, p in rows):+.2f} over {len(rows)} trades.
  Strategy gates: {passed}.
To approve, type this exactly within {APPROVAL_SECONDS} seconds. Anything else means NO.
  {code}
=====================================================================""")
    asked = clock()
    answer = ask("> ")
    if clock() - asked > APPROVAL_SECONDS:
        return "approval came too late"
    return "" if answer.strip() == code else "not approved"


# ---- 5. LIVE EXECUTION ----
def run(broker, today, clock, ask, say=print, sleep=time.sleep):
    """Returns what happened, in words. Nothing is sent before approval."""
    x = load_limits()
    problems = limit_problems(x, today)
    if problems:
        return "NO TRADE: " + "; ".join(problems)
    if clock() > ENTRY_DEADLINE and not os.path.exists(STATE):
        return "NO TRADE: started too late"

    resuming = False
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            old = json.load(f)
        # Also true if it crashed after closing but before the result was written down.
        recorded = any(d == str(today) for d, p in ledger())
        resuming = old["date"] == str(today) and old["phase"] != "stopped" and not recorded
    if resuming:
        say("Restarted during a live session: taking over the open orders. No new approval is needed to protect them.")
        with open(STATE + ".plan", encoding="utf-8") as f:
            plan = json.load(f)
    else:
        while clock() < RANGE_DONE + 2:
            sleep(1)
        plan, why = make_plan(broker.minute_bars())
        if not plan:
            return "NO TRADE: " + why
        problems = risk_problems(x, today, broker, plan)
        if problems:
            return "NO TRADE: " + "; ".join(problems)
        why = approve(plan, x, clock, ask, say)
        if why:
            return "NO TRADE: " + why
        problems = risk_problems(x, today, broker, plan)      # things change while you read
        if clock() > ENTRY_DEADLINE:
            problems.append("too late to place orders")
        if problems:
            return "NO TRADE: " + "; ".join(problems)
        with open(STATE + ".plan", "w", encoding="utf-8") as f:
            json.dump(plan, f)

    trader = Trader(broker, STATE, today, plan["high"], plan["low"], STOP_POINTS, QTY, RANGE_DONE, CUTOFF,
                    entry_grace=ENTRY_DEADLINE - RANGE_DONE + 5, alert=say,
                    stop_requested=lambda: os.path.exists("STOP"))
    while trader.s["phase"] not in ("done", "stopped"):
        trader.step(clock())
        sleep(1)
    if trader.s["phase"] == "stopped":
        return "NO TRADE: halted earlier: " + trader.s["halted"]
    fills = {f[0]: f for f in broker.fills() if f[1].startswith(trader.prefix)}.values()
    if not fills:
        return "No breakout, no trade. " + trader.s["halted"]
    pnl = -sum(f[2] * f[3] * f[4] for f in fills) * POINT_VALUE - FEES * QTY
    fresh = not os.path.exists(LEDGER)
    with open(LEDGER, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if fresh:
            w.writerow(["date", "contract", "pnl", "result"])
        w.writerow([today, x["contract"], round(pnl, 2), trader.s["result"]])
    return f"Closed ({trader.s['result']}): {pnl:+.2f} dollars"


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    now = lambda: pd.Timestamp.now(tz="America/New_York")
    seconds = lambda: (lambda t: t.hour * 3600 + t.minute * 60 + t.second)(now())
    x, connect = load_limits(), connect_broker()
    missing = limit_problems(x, now().date())
    if connect is None:
        missing.append("no broker is connected (broker_live.py doesn't exist)")
    if "--check" in sys.argv or missing:
        print("LIVE TRADING IS " + ("NOT READY:" if missing else "READY. Run python live.py before 9:00 am Central."))
        for m in missing:
            print("  -", m)
        print("Nothing was sent.")
        return
    if not sys.stdin.isatty():
        print("A person has to approve each session, so this can't run from a schedule. Nothing was sent.")
        return
    from nq_bot import only_copy
    lock = only_copy()
    if lock is None:
        print("Another bot is running. Close it first. Nothing was sent.")
        return
    print(run(connect(x["contract"]), now().date(), seconds, input))


if __name__ == "__main__":
    main()
