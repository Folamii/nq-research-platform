"""
NQ WEAK-CLOSE BOT - practice money. Trades idea 6 in ideas.md, the rule that passed the final exam.

At 2:55 pm Central it looks at where NQ sits between the day's low and high.
  In the bottom fifth: buy one micro contract, or keep the one it has, and hold overnight.
  Anywhere else: sell if it is holding, otherwise do nothing. It never shorts.

There is no broker connection in this file, so it cannot place a real order.

Free prices are about 11 minutes late. So the bot only learns the 2:55 answer around 3:07, and it takes
the first price AFTER that. The balance uses that honest, later price. Each trade also records the 2:56
price the tests used, so you can see what the delay costs.

    python weak_close_bot.py     (python run_bots.py already does this for you)

STOP IT: create a file named STOP in this folder. It sells at the last known price and turns off.
"""
import csv
import json
import os
import time
from datetime import date, timedelta

import pandas as pd

import nq_prices
from nq_bot import only_copy, write_safely

START_BALANCE, POINT_VALUE, COST = 100_000.0, 2.0, 1.0     # practice dollars; one micro contract; 1 point per trade
LIMIT, KILL = 0.2, 0.15                                    # bottom fifth; stop everything 15% below the account's high
STATE, TRADES, PAGE, STOP = "weakclose_state.json", "weakclose_trades.csv", "weakclose_dashboard.html", "STOP"
LOCK, ENOUGH = "weakclose.lock", 370                       # of the 385 minutes from 8:30 to 2:54
COLUMNS = ["bought_CT", "sold_CT", "entry", "exit", "test_entry", "test_exit", "why", "points", "pnl", "test_pnl"]
LIMITS = ("1 micro contract. No stop, because the tested rule has none. A normal bad night can cost over $1,000. "
          "The bot turns itself off 15% below the account's high.")
EASTERN = "America/New_York"


def ct(ts):
    return pd.Timestamp(ts).tz_convert("America/Chicago").strftime("%Y-%m-%d %H:%M")


def switch_night(d):
    """True on the Thursday and Friday when Yahoo's price moves to the next contract (third Friday of Mar, Jun, Sep, Dec)."""
    if d.month % 3:
        return False
    first = date(d.year, d.month, 1)
    friday = first + timedelta(days=(4 - first.weekday()) % 7 + 14)
    return d in (friday - timedelta(days=1), friday)


def new_state():
    return {"balance": START_BALANCE, "high": START_BALANCE, "stopped": "", "checked": "", "place": None,
            "note": "", "position": None, "order": None}


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return new_state()


def save_trade(t):
    fresh = not os.path.exists(TRADES)
    for _ in range(5):
        try:
            with open(TRADES, "a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, COLUMNS)
                if fresh:
                    w.writeheader()
                w.writerow(t)
            return
        except PermissionError:                            # open in Excel
            time.sleep(1)
    print("COULD NOT SAVE THIS TRADE. Close", TRADES, "and copy this in:", t)


def sell(s, when, price, test_price, why, save, say):
    p = s["position"]
    points = price - p["entry"] - COST
    test = (test_price if test_price is not None else price) - p["test_entry"] - COST
    s["balance"] = round(s["balance"] + points * POINT_VALUE, 2)
    s["high"] = max(s["high"], s["balance"])
    s["position"] = None
    save({"bought_CT": ct(p["time"]), "sold_CT": ct(when), "entry": p["entry"], "exit": price, "test_entry": p["test_entry"],
          "test_exit": test_price if test_price is not None else price, "why": why, "points": round(points, 2),
          "pnl": round(points * POINT_VALUE, 2), "test_pnl": round(test * POINT_VALUE, 2)})
    say(f"{ct(when)} CT  Sold at {price:,.2f} ({why}): {points * POINT_VALUE:+,.2f} dollars. Balance {s['balance']:,.2f}")
    if s["balance"] <= s["high"] * (1 - KILL):
        s["stopped"] = "The account fell 15% from its high."


def step(s, bars, now, save=save_trade, say=print):
    """Look at the newest prices once. bars: minutes in New York time. Changes s."""
    today, order = now.date(), s["order"]
    if order:                                              # waiting for the first price after the decision
        later = bars[bars.index >= pd.Timestamp(order["after"])]
        end = pd.Timestamp(order["after"]).normalize() + pd.Timedelta(hours=16, minutes=55)
        if order["side"] == "buy" and (later.index[0] > end if len(later) else now > end + pd.Timedelta(minutes=30)):
            s["order"], s["note"] = None, "It wanted to buy, but no price arrived before the market closed. No trade."
        elif len(later):
            when, price = later.index[0], float(later["Open"].iloc[0])
            s["order"] = None
            if order["side"] == "buy":
                s["position"] = {"time": str(when), "entry": price, "test_entry": order["test_price"]}
                say(f"{ct(when)} CT  Bought 1 MNQ at {price:,.2f}. Holding overnight.")
            else:
                sell(s, when, price, order["test_price"], order["why"], save, say)

    if s["checked"] != str(today) and today.weekday() < 5 and not s["order"] and not s["stopped"]:
        day = bars[bars.index.date == today]
        seen, after = day.between_time("09:30", "15:54"), day.between_time("15:56", "16:59")
        if len(after):                                     # a 2:56 price exists, so 2:54 is finished
            s["checked"] = str(today)
            if len(seen) < ENOUGH or after.index[0].strftime("%H:%M") > "15:59":
                s["place"], s["note"] = None, "Short day or missing prices, so there was no check today."
            else:
                low, high = float(seen["Low"].min()), float(seen["High"].max())
                s["place"] = (float(seen["Close"].iloc[-1]) - low) / (high - low) if high > low else 0.5
                weak, test_price = s["place"] < LIMIT, float(after["Open"].iloc[0])
                switch, late = switch_night(today), now.strftime("%H:%M") > "16:40"
                spot = f"NQ stood {s['place']:.0%} of the way up its range at 2:55."
                if s["position"] and (not weak or switch):
                    s["order"] = {"side": "sell", "after": str(now.ceil("min")), "test_price": test_price,
                                  "why": "Contract change" if weak else "Bounce over"}
                    s["note"] = spot + " Selling."
                elif s["position"]:
                    s["note"] = spot + " Still weak, so it keeps holding."
                elif weak and switch:
                    s["note"] = spot + " Weak, but the contract changes this week, so no trade."
                elif weak and late:
                    s["note"] = spot + " Weak, but the bot saw it too late to buy. No trade."
                elif weak:
                    s["order"] = {"side": "buy", "after": str(now.ceil("min")), "test_price": test_price}
                    s["note"] = spot + " Weak close, so it is buying."
                else:
                    s["note"] = spot + " Not weak enough, so no trade."
            say(f"{ct(now)} CT  {s['note']}")
        elif now.hour >= 17:
            s["checked"], s["place"], s["note"] = str(today), None, "The market was closed or prices didn't arrive, so there was no check today."
            say(f"{ct(now)} CT  {s['note']}")

    if s["position"] and not s["order"] and len(bars):
        worth = s["balance"] + (float(bars["Close"].iloc[-1]) - s["position"]["entry"]) * POINT_VALUE
        if worth <= s["high"] * (1 - KILL):
            s["order"] = {"side": "sell", "after": str(now.ceil("min")), "test_price": None, "why": "Account limit"}
            say(f"{ct(now)} CT  The account is 15% below its high. Selling and turning off.")
    return s


def fetch():
    return nq_prices.fetch("2d", "Weak-close bot")


def draw(s, status, bars):
    try:                                                   # the page is only for looking at; it can't stop the bot
        import bot_page
        trades = pd.read_csv(TRADES) if os.path.exists(TRADES) else None
        write_safely(PAGE, bot_page.render_weak_close(s, status, bars, trades, START_BALANCE, POINT_VALUE, LIMITS))
    except Exception as problem:
        print("The page could not be drawn:", type(problem).__name__, problem)


def wait(now):
    """How often to ask for prices: every minute around the check, every 3 minutes in the day, else every 15."""
    t = now.strftime("%H:%M")
    return 60 if "15:50" <= t < "17:05" else 180 if "09:30" <= t < "15:50" else 900


def run(get=fetch, clock=lambda: pd.Timestamp.now(tz=EASTERN), sleep=time.sleep, say=print, save=save_trade):
    s, bars, asked, status = load_state(), None, None, "Waiting for prices."
    say(f"MODE: PAPER. Weak-close bot running, balance ${s['balance']:,.2f}. It checks at 2:55 pm Central.")
    while True:
        now = clock()
        if os.path.exists(STOP):
            if s["position"]:
                price = float(bars["Close"].iloc[-1]) if bars is not None and len(bars) else s["position"]["entry"]
                sell(s, now, price, None, "STOP file", save, say)
            s["order"] = None
            write_safely(STATE, json.dumps(s, indent=1))
            draw({**s, "stopped": "You stopped it with the STOP file."}, "", bars)
            return say("STOP file found. The bot is off.")
        if s["stopped"] and not s["position"]:
            draw(s, "", bars)
            return say("Stopped:", s["stopped"], f"To start fresh, rename {STATE} and {TRADES}.")
        if asked is None or (now - asked).total_seconds() >= wait(now) - 5:
            asked = now
            try:
                new = get()
                if len(new):
                    bars = new
                    step(s, bars, now, save, say)
                    write_safely(STATE, json.dumps(s, indent=1))
                    age = (now - bars.index[-1]).total_seconds() / 60
                    status = f"Newest price is {age:.0f} minutes old." if age < 90 else "The market is closed."
            except Exception as problem:                   # a bad download must not end the bot
                status = "Download problem; trying again."
                say(f"{ct(now)} CT  Download problem: {type(problem).__name__}: {problem}")
        draw(s, status + nq_prices.note, bars)
        sleep(60)


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    lock = only_copy(LOCK)
    if lock is None:
        return print("The weak-close bot is already running in another window. This copy is closing.")
    try:
        run()
    except KeyboardInterrupt:
        print("\nOff. Anything it holds is saved, and it carries on when you start it again.")


if __name__ == "__main__":
    main()
