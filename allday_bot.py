"""
NQ ALL-DAY BOT - practice money. Trades from 9:00 am to 3:00 pm Central, every trading day,
until you tell it to stop. It uses idea 2 in ideas.md ("Unusual move").

There is no broker connection in this file, so it cannot place a real order.

    python allday_bot.py            start it (it keeps going day after day)
    python allday_bot.py --replay   show what it would have done on the days in nq_1m.csv

STOP IT: create a file named STOP in this folder, or press Ctrl+C. Delete STOP to start again.
"""
import csv
import json
import os
import sys
import time

import numpy as np
import pandas as pd

import ideas
import nq_prices
from backtest import load_bars
from nq_bot import only_copy, write_safely

START_BALANCE, POINT_VALUE = 25000.0, 2.0      # practice dollars; one micro contract (MNQ)
RISK_PER_TRADE, DAILY_LOSS, KILL = 0.01, 0.03, 0.15
MAX_AGE, POLL = 20, 30                         # minutes, seconds
STATE, TRADES, PAGE, STOP = "allday_state.json", "allday_trades.csv", "allday_dashboard.html", "STOP"
LIMITS = "1 micro contract. A stop 0.25% away, at most 1% of the account. No new trades after losing 3% in a day."
COLUMNS = ["date", "side", "entry_time_CT", "exit_time_CT", "entry", "exit", "why", "points", "pnl"]
clock_text = lambda m: f"{(510 + m) // 60:02d}:{(510 + m) % 60:02d}"


def blocks(bars):
    """{date: 390 minutes of open/high/low/close}, with missing minutes as NaN."""
    out = {}
    session = bars.between_time("09:30", "15:59")
    for d, g in session.groupby(session.index.date):
        b = np.full((390, 4), np.nan)
        b[g.index.hour * 60 + g.index.minute - 570] = g[["Open", "High", "Low", "Close"]].to_numpy(float)
        out[d] = b
    return out


def fill(b):
    """A missing minute means price stood still. Minutes that haven't happened yet are cut off."""
    have = np.nonzero(~np.isnan(b[:, 3]))[0]
    if not len(have) or have[0] > 2:
        return b[:0]
    b = b[: have[-1] + 1].copy()
    b[: have[0]] = b[have[0], 0]
    for m in range(have[0], len(b)):
        if np.isnan(b[m, 3]):
            b[m] = b[m - 1, 3]
    return b


def background(bars, today):
    """Yesterday's close and the last 14 full days' normal movement."""
    past, prev, last = [], None, None
    for d, raw in sorted(blocks(bars).items()):
        if d >= today:
            break
        full = (~np.isnan(raw[:, 3])).sum() >= 380
        b = fill(raw)
        if len(b):
            prev, last = b[-1, 3], d
        if full and len(b) == 390:
            past.append(np.abs(b[:, 3] / b[0, 0] - 1))
    if last is None or (today - last).days > 5:
        prev = None
    return prev, past[-14:]


def look(b, prev, past, skip, phase):
    """Everything the page and the bot need to know about the day so far."""
    done, pos, band = ideas.unusual_day(b, prev, past, skip) if prev else ([], None, [])
    here = 0.0
    if pos:
        here = ((b[-1, 3] - pos["entry"]) * pos["side"] - ideas.COST) * POINT_VALUE
    return {"trades": done, "position": pos, "band": band, "closes": b[:, 3].tolist(), "phase": phase,
            "today": sum(t["points"] for t in done) * POINT_VALUE, "open": here}


def save_state(s):
    write_safely(STATE, json.dumps(s))


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return {"balance": START_BALANCE, "high": START_BALANCE, "stopped": "", "date": "", "bars": {}, "skip": [], "settled": ""}


def draw(s, status, view):
    try:                                    # the page is only for looking at; it can't stop the bot
        import bot_page
        trades = pd.read_csv(TRADES) if os.path.exists(TRADES) else None
        write_safely(PAGE, bot_page.render_all_day(s, status, view, trades, START_BALANCE, LIMITS))
    except Exception as problem:
        print("The page could not be drawn:", type(problem).__name__, problem)


def settle(s, view, last_minute, why):
    """End of the day (or STOP): close anything open, write the trades down once, update the account."""
    trades = list(view["trades"])
    if view["position"]:
        p, price = view["position"], view["closes"][-1]
        trades.append({**p, "out": last_minute, "exit": price, "why": why, "points": (price - p["entry"]) * p["side"] - ideas.COST})
    new = not os.path.exists(TRADES)
    s["balance"] += sum(t["points"] for t in trades) * POINT_VALUE
    s["high"] = max(s["high"], s["balance"])
    s["settled"] = s["date"]
    save_state(s)                           # first, so a crash can't count the day twice
    with open(TRADES, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(COLUMNS)
        for t in trades:
            w.writerow([s["date"], "long" if t["side"] > 0 else "short", clock_text(t["in"]), clock_text(t["out"]), round(t["entry"], 2),
                        round(t["exit"], 2), t["why"], round(t["points"], 2), round(t["points"] * POINT_VALUE, 2)])
    if s["balance"] <= s["high"] * (1 - KILL):
        s["stopped"] = "It fell 15% below its high. Review the trades before starting again."
        save_state(s)
    return trades


def fetch(days="1d"):
    return nq_prices.fetch(days, "All-day bot")


def history():
    """Your saved prices plus the last few days, in case the 3:30 routine missed one."""
    old = load_bars("nq_1m.csv")
    try:
        recent = fetch("5d")
        # Stand-in prices only fill holes; they never replace a saved futures price.
        both = pd.concat([recent, old] if nq_prices.note else [old, recent]) if len(recent) else old
        return both[~both.index.duplicated(keep="last")].sort_index()
    except Exception as problem:
        print("Using saved prices only:", problem)
        return old


def run(get=fetch, get_history=history, clock=lambda: pd.Timestamp.now(tz="America/New_York"), sleep=time.sleep, say=print):
    s = load_state()
    empty = look(np.empty((0, 4)), None, [], [], "before")
    if s["stopped"]:
        draw(s, "", empty)
        return say("The bot stopped itself earlier:", s["stopped"], f"To start fresh, rename {STATE} and {TRADES}.")
    if os.path.exists(STOP):
        return say("There is a file named STOP in this folder. Delete it, then start again.")
    say(f"MODE: PAPER. All-day bot running, balance ${s['balance']:,.2f}. It stops when a file named STOP appears.")
    prev, past, ready, told, view = None, [], "", 0, empty
    while True:
        now = clock()
        today, minute = str(now.date()), now.hour * 60 + now.minute - 570
        stop = os.path.exists(STOP)
        if s["date"] and s["date"] != today and s["settled"] != s["date"]:
            # Off when yesterday ended: finish that day with the prices it had seen.
            d = pd.Timestamp(s["date"]).date()
            prev, past = background(get_history(), d)
            b = as_array(s["bars"])
            settle(s, look(b, prev, past, s["skip"], "after"), len(b), "Bot was off")
            ready = ""
            if s["stopped"]:
                draw(s, "", empty)
                return say("Stopped:", s["stopped"])
        if now.weekday() > 4 or minute < 0 or s["settled"] == today:
            if stop:
                s["stopped_note"] = "STOP file"
                save_state(s)
                draw({**s, "stopped": "You stopped it with the STOP file."}, "", view)
                return say("STOP file found. The bot is off.")
            draw(s, "Market closed." if s["settled"] != today else "Finished for today.", view if s["settled"] == today else empty)
            sleep(POLL if minute > -30 else 60)
            continue
        if s["date"] != today:
            s.update(date=today, bars={}, skip=[])
            told = 0
        if ready != today:
            prev, past = background(get_history(), now.date())
            ready = today
            if prev is None or len(past) < 14:
                say("Not enough recent price history to know what is normal, so no trades today. Run python update_nq.py.")
        status = "Waiting for prices."
        try:
            bars = get()
            bars = bars[bars.index.date == now.date()].between_time("09:30", "15:59") if len(bars) else bars
            newest = bars.index[-1] if len(bars) else None
            for ts, r in zip(bars.index, bars[["Open", "High", "Low", "Close"]].to_numpy(float)):
                m = ts.hour * 60 + ts.minute - 570
                if ts == newest and m < 389:
                    continue                                    # still forming
                if m == 389 and (now - ts).total_seconds() < 60:
                    continue
                key = str(m)
                if key in s["bars"]:
                    continue                                    # a price is never changed after it was used
                s["bars"][key] = r.tolist()
                if m % 30 == 0 and m >= 30 and (now - ts).total_seconds() / 60 - 1 > MAX_AGE:
                    s["skip"].append(m)                         # too old to act on: never chase
            if newest is not None:
                status = f"Newest price is {(now - newest).total_seconds() / 60:.0f} minutes old." + nq_prices.note
        except Exception as problem:
            status = "Download problem; trying again."
            say(f"{now:%H:%M} download problem: {type(problem).__name__}")
        b = as_array(s["bars"])
        view = guard(s, b, prev, past)
        for t in view["trades"][told:]:
            say(f"{clock_text(t['out'])} CT  closed {'long' if t['side'] > 0 else 'short'}: {t['points'] * POINT_VALUE:+.2f} dollars ({t['why']})")
        told = len(view["trades"])
        over = len(b) == 390 or minute >= 390 + 25
        if stop or over:
            settle(s, view, len(b), "STOP file" if stop else "Market closed early")
            view = {**guard(s, b, prev, past), "position": None, "phase": "after"}
            total = s["balance"] - START_BALANCE
            say(f"Day settled. Balance ${s['balance']:,.2f} ({total:+,.2f} since the start).")
            if stop or s["stopped"]:
                draw({**s, "stopped": s["stopped"] or "You stopped it with the STOP file."}, status, view)
                return say("The bot is off.")
        save_state(s)
        draw(s, status, view)
        sleep(POLL)


def as_array(saved):
    b = np.full((390, 4), np.nan)
    for m, r in saved.items():
        b[int(m)] = r
    return fill(b)


def guard(s, b, prev, past):
    """Apply the account limits: skip entries that would risk too much or come after a bad day."""
    if s["settled"] == s["date"]:
        return look(b, prev, past, s["skip"], "after")
    while True:
        view = look(b, prev, past, s["skip"], "during")
        lost, changed = 0.0, False
        every = view["trades"] + ([view["position"]] if view["position"] else [])
        for t in every:
            risk = abs(t["entry"] - t["stop"]) * POINT_VALUE + ideas.COST * POINT_VALUE
            if lost <= -s["balance"] * DAILY_LOSS or risk > s["balance"] * RISK_PER_TRADE:
                s["skip"].append(t["in"])
                changed = True
                break
            lost += t.get("points", 0.0) * POINT_VALUE
        if not changed:
            return view


def replay(bars):
    rows, days = [], sorted(blocks(bars))
    for d in days:
        prev, past = background(bars, d)
        b = fill(blocks(bars[bars.index.date == d]).get(d, np.full((390, 4), np.nan)))
        if prev and len(past) == 14 and len(b) == 390:
            s = {"skip": [], "balance": START_BALANCE, "date": "x", "settled": ""}
            for t in guard(s, b, prev, past)["trades"]:
                rows.append([d, "long" if t["side"] > 0 else "short", clock_text(t["in"]), clock_text(t["out"]), t["entry"], t["exit"], t["why"], t["points"], t["points"] * POINT_VALUE])
    return pd.DataFrame(rows, columns=COLUMNS)


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if "--replay" in sys.argv:
        t = replay(load_bars("nq_1m.csv"))
        print(t.round(2).to_string(index=False))
        print(f"\n{len(t)} trades on {t['date'].nunique()} days: {t['pnl'].sum():+.2f} dollars. Past data only; the practice account wasn't touched.")
        return
    lock = only_copy("allday.lock")
    if lock is None:
        return print("The all-day bot is already running in another window. This copy is closing.")
    try:
        run()
    except KeyboardInterrupt:
        print("\nOff. An open practice trade is picked up again if you restart it today.")


if __name__ == "__main__":
    main()
