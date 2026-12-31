"""
NQ PAPER BOT - trades your frozen opening-range rules by itself, with practice money.

There is no broker connection in this file, so it cannot place a real order.

    python nq_bot.py            run this morning's session (start before 9:00 am Central)
    python nq_bot.py --replay   run every morning in nq_1m.csv through the same code
    python nq_bot.py --resume   clear the kill switch after you have reviewed what happened

EMERGENCY STOP: create an empty file named STOP in this folder. The bot closes any open
practice trade at the next bar and takes no new ones until you delete the file.
"""
import csv
import json
import math
import os
import sys
import time
from datetime import datetime

import pandas as pd

MODE = "PAPER"
OFF = "MORNING_BOT_OFF.txt"      # while this file exists, the bot does not trade
STRATEGY = "ORB30-frozen-2026-12-04"

# ---- The frozen rules. They match forward_test.py: do not change them. ----
STOP_POINTS = 50.0
RANGE_START, RANGE_END = "09:30", "09:59"      # Eastern
WATCH_START, WATCH_END = "10:00", "11:00"
NEEDED_OPEN_BARS = 28

# ---- Money and risk limits ----
START_BALANCE = 15000.0      # practice dollars
RISK_PER_TRADE = 0.01        # never risk more than 1% of the account on one trade
DAILY_LOSS_LIMIT = 0.03      # no new trades after losing 3% in a day
KILL_DRAWDOWN = 0.15         # stop everything at 15% below the account's high
MAX_CONTRACTS = 1            # micro contracts (MNQ)
POINT_VALUE = 2.0            # one MNQ point = $2

# ---- Cost assumptions: replace with your broker's real numbers later ----
FEES_ROUND_TRIP = 1.50       # dollars per micro contract, in and out
SLIP_POINTS = 0.25           # one tick worse than the price, each way

# ---- Data safety ----
POLL_SECONDS = 30
MAX_SIGNAL_AGE = 20          # minutes. An older signal is skipped, never chased.
GIVE_UP_TIME = "11:45"       # Eastern

STATE_FILE, TRADES_FILE, PAGE_FILE, STOP_FILE = (
    "paper_state.json", "paper_trades.csv", "bot_dashboard.html", "STOP")
COLUMNS = ["trade_id", "strategy", "mode", "market", "side", "qty", "entry_time_CT", "entry_price",
           "stop", "exit_time_CT", "exit_price", "exit_reason", "points", "fees", "pnl",
           "r_multiple", "signal_age_min", "note"]


def hhmm(ts):
    return ts.strftime("%H:%M")


def central(ts):
    return ts.tz_convert("America/Chicago").strftime("%Y-%m-%d %H:%M")


def new_account():
    return {"balance": START_BALANCE, "high": START_BALANCE, "halted": "", "next_id": 1, "day": None}


def new_day(date, balance):
    return {"date": str(date), "phase": "range", "open_bars": 0, "range_high": None, "range_low": None,
            "last_bar": None, "position": None, "result": "", "start_balance": balance}


class Bot:
    """Feed it closed one-minute bars in order. Replay and live use exactly this code."""

    def __init__(self, account=None, on_trade=None, on_log=None, stop_file=STOP_FILE):
        self.a = account or new_account()
        self.on_trade = on_trade or (lambda t: None)
        self.log = on_log or (lambda text: None)
        self.stop_file = stop_file

    def start_day(self, date):
        d = self.a["day"]
        if d and d["date"] == str(date):
            return                      # restarted during the same morning: carry on
        if d and d["position"]:
            # The bot was off when it should have closed a trade. Never guess the result.
            self.a["halted"] = f"trade from {d['date']} was never closed; check it by hand"
            self.log("KILL SWITCH: " + self.a["halted"])
            return
        self.a["day"] = new_day(date, self.a["balance"])

    # ---- risk checks: every one must pass before a trade ----
    def size(self, stop_distance):
        """Contracts = (account x risk per trade) / dollars at risk, capped."""
        per_contract = stop_distance * POINT_VALUE + FEES_ROUND_TRIP
        return min(MAX_CONTRACTS, math.floor(self.a["balance"] * RISK_PER_TRADE / per_contract))

    def blocked(self, age):
        d = self.a["day"]
        if self.a["halted"]:
            return "kill switch is on: " + self.a["halted"]
        if self.stop_file and os.path.exists(self.stop_file):
            return "STOP file is present"
        if self.a["balance"] <= d["start_balance"] * (1 - DAILY_LOSS_LIMIT):
            return "daily loss limit reached"
        if age > MAX_SIGNAL_AGE:
            return f"signal was {age:.0f} minutes old, too late to take"
        if self.size(STOP_POINTS) < 1:
            return "account too small for 1 micro contract at 1% risk"
        return ""

    def finish(self, result):
        self.a["day"].update(phase="done", result=result)
        self.log(result)

    # ---- trades ----
    def enter(self, ts, side, level, bar, age):
        d = self.a["day"]
        why = self.blocked(age)
        if why:
            return self.finish(f"No trade ({side} signal at {central(ts)[-5:]}): {why}")
        sign = 1 if side == "long" else -1
        # If price jumped past the level, a real order fills at the worse price.
        worst = max(level, bar.Open) if side == "long" else min(level, bar.Open)
        price = worst + sign * SLIP_POINTS
        d["position"] = {"side": side, "qty": self.size(STOP_POINTS), "entry": price,
                         "stop": price - sign * STOP_POINTS, "time": str(ts), "age": round(age, 1)}
        d["phase"] = "open"
        self.log(f"PAPER {side.upper()} at {price:.2f}, stop {d['position']['stop']:.2f}")
        # One-minute bars don't show what came first inside the entry minute.
        # If the stop was touched in it, assume the worst.
        if self.stop_hit(bar):
            sure = (bar.Close - d["position"]["stop"]) * sign <= 0
            self.exit(ts, d["position"]["stop"], "stop",
                      "" if sure else "stop touched in entry minute; assumed hit")

    def stop_hit(self, bar):
        p = self.a["day"]["position"]
        return bar.Low <= p["stop"] if p["side"] == "long" else bar.High >= p["stop"]

    def exit(self, ts, price, reason, note=""):
        a, d = self.a, self.a["day"]
        p = d["position"]
        sign = 1 if p["side"] == "long" else -1
        fill = price - sign * SLIP_POINTS
        points = (fill - p["entry"]) * sign
        fees = FEES_ROUND_TRIP * p["qty"]
        pnl = points * POINT_VALUE * p["qty"] - fees
        a["balance"] += pnl
        a["high"] = max(a["high"], a["balance"])
        trade = {"trade_id": a["next_id"], "strategy": STRATEGY, "mode": MODE, "market": "MNQ",
                 "side": p["side"], "qty": p["qty"], "entry_time_CT": central(pd.Timestamp(p["time"])),
                 "entry_price": round(p["entry"], 2), "stop": round(p["stop"], 2),
                 "exit_time_CT": central(ts), "exit_price": round(fill, 2), "exit_reason": reason,
                 "points": round(points, 2), "fees": fees, "pnl": round(pnl, 2),
                 "r_multiple": round(pnl / (STOP_POINTS * POINT_VALUE * p["qty"]), 2),
                 "signal_age_min": p["age"], "note": note}
        a["next_id"] += 1
        d["position"] = None
        self.finish(f"PAPER EXIT ({reason}) at {fill:.2f}: {pnl:+.2f} dollars")
        self.on_trade(trade)
        if a["balance"] <= a["high"] * (1 - KILL_DRAWDOWN):
            a["halted"] = f"account fell {KILL_DRAWDOWN:.0%} from its high"
            self.log("KILL SWITCH: " + a["halted"])

    # ---- one closed bar at a time ----
    def on_bar(self, ts, bar, age=0.0):
        d = self.a["day"]
        if d["phase"] == "done" or str(ts.date()) != d["date"]:
            return
        if d["last_bar"] and ts <= pd.Timestamp(d["last_bar"]):
            return
        d["last_bar"] = str(ts)
        t = hhmm(ts)

        if RANGE_START <= t <= RANGE_END:
            d["open_bars"] += 1
            d["range_high"] = float(max(bar.High, d["range_high"] or bar.High))
            d["range_low"] = float(min(bar.Low, d["range_low"] or bar.Low))
            return
        if t < WATCH_START:
            return

        if d["phase"] == "range":
            if d["open_bars"] < NEEDED_OPEN_BARS:
                return self.finish(f"No trade: only {d['open_bars']} of 30 opening bars arrived")
            d["phase"] = "watch"
            self.log(f"Opening range set: {d['range_low']:.2f} to {d['range_high']:.2f}")

        if d["phase"] == "open":
            p = d["position"]
            if self.stop_file and os.path.exists(self.stop_file):
                return self.exit(ts, float(bar.Open), "STOP file")
            if t > WATCH_END:               # the 11:00 bar never arrived
                return self.exit(ts, float(bar.Open), "time", "11:00 bar missing")
            if self.stop_hit(bar):
                # A jump past the stop fills at the worse price, not at the stop.
                worst = min(p["stop"], bar.Open) if p["side"] == "long" else max(p["stop"], bar.Open)
                return self.exit(ts, float(worst), "stop")
            if t == WATCH_END:
                return self.exit(ts, float(bar.Close), "time")
            return

        if t > WATCH_END:
            return self.finish("No trade: price never left the opening range")
        up, down = bar.High > d["range_high"], bar.Low < d["range_low"]
        if up and down:
            return self.finish("No trade: one minute broke both sides")
        if up:
            self.enter(ts, "long", d["range_high"], bar, age)
        elif down:
            self.enter(ts, "short", d["range_low"], bar, age)
        if d["phase"] == "open" and t == WATCH_END:
            self.exit(ts, float(bar.Close), "time")
        elif d["phase"] == "watch" and t == WATCH_END:
            self.finish("No trade: price never left the opening range")


def replay(bars, risk_limits=True):
    """Run every morning in the file. Returns (trades table, bot)."""
    trades = []
    bot = Bot(on_trade=trades.append, stop_file=None)
    session = bars.between_time(RANGE_START, "11:05")
    for date, day in session.groupby(session.index.date):
        if not risk_limits:                 # judge the strategy itself, not the account
            bot.a.update(balance=START_BALANCE, high=START_BALANCE, halted="")
        bot.start_day(date)
        for bar in day.itertuples():
            bot.on_bar(bar.Index, bar)
    return pd.DataFrame(trades, columns=COLUMNS), bot


# ============================================================================
# FILES AND DASHBOARD
# ============================================================================
def write_safely(path, text):
    """Write to a spare file first, so a crash can't leave half a file."""
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    for attempt in range(5):
        try:
            os.replace(path + ".tmp", path)
            return
        except PermissionError:             # OneDrive or Excel is holding the file
            time.sleep(1)
    print("Could not update", path, "- is it open in another program?")


def load_account():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return new_account()


def save_trade(trade):
    fresh = not os.path.exists(TRADES_FILE)
    for attempt in range(5):
        try:
            with open(TRADES_FILE, "a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, COLUMNS)
                if fresh:
                    w.writeheader()
                w.writerow(trade)
            return
        except PermissionError:
            time.sleep(1)
    print("COULD NOT SAVE THIS TRADE. Close paper_trades.csv and copy this in:", trade)


def write_page(a, status, events, bars=None):
    """The page is only for looking at. If drawing it fails, trading carries on."""
    try:
        import bot_page
        trades = pd.read_csv(TRADES_FILE) if os.path.exists(TRADES_FILE) else None
        gates = pd.read_csv("gates.csv") if os.path.exists("gates.csv") else None
        write_safely(PAGE_FILE, bot_page.render(a, status, events, bars, trades, gates,
                                                START_BALANCE, KILL_DRAWDOWN, POINT_VALUE))
    except Exception as problem:
        print("The dashboard page could not be drawn:", type(problem).__name__, problem)


# ============================================================================
# LIVE SESSION (delayed free prices)
# ============================================================================
def fetch():
    import yfinance as yf
    bars = yf.Ticker("NQ=F").history(period="1d", interval="1m")
    if bars.empty:
        return bars
    bars.index = bars.index.tz_convert("America/New_York")
    return bars.dropna(subset=["Open", "High", "Low", "Close"])


def session(get_bars=fetch, clock=lambda: pd.Timestamp.now(tz="America/New_York"), sleep=time.sleep):
    os.makedirs("logs", exist_ok=True)
    events = []
    log_path = os.path.join("logs", f"bot_{clock():%Y-%m-%d}.txt")

    def log(text):
        line = f"{clock().tz_convert('America/Chicago'):%H:%M:%S} CT  {text}"
        print(line)
        events.append(line)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    bot = Bot(load_account(), save_trade, log)
    today = clock().date()
    log(f"MODE: {MODE}. Balance {bot.a['balance']:,.2f}. Rules: {STRATEGY}")
    if clock().weekday() >= 5:
        log("The market is closed for the weekend. Nothing to do.")
        return bot
    bot.start_day(today)
    failures, bars = 0, None
    while True:
        now = clock()
        status = "Waiting for data."
        if not bot.a["halted"] and now.strftime("%H:%M") >= "09:31":
            try:
                new = get_bars()
                bars = new[new.index.date == today]
                # The newest bar may still be forming, so only earlier ones are used.
                for bar in bars.iloc[:-1].itertuples():
                    age = (now - bar.Index).total_seconds() / 60 - 1
                    bot.on_bar(bar.Index, bar, age)
                failures = 0
                if len(bars):
                    behind = (now - bars.index[-1]).total_seconds() / 60
                    status = f"Newest price is {behind:.0f} minutes old."
                    if behind > MAX_SIGNAL_AGE:
                        status += " TOO OLD: new trades are blocked."
            except Exception as problem:        # a bad download must not kill an open trade
                failures += 1
                status = f"Download problem number {failures} in a row; retrying."
                if failures in (1, 10):
                    log(f"Download problem: {type(problem).__name__}: {problem}")
        write_safely(STATE_FILE, json.dumps(bot.a, indent=1))
        write_page(bot.a, status, events, bars)
        if bot.a["halted"]:
            log("Not trading. Review what happened, then run: python nq_bot.py --resume")
            break
        if bot.a["day"]["phase"] == "done":
            break
        if now.strftime("%H:%M") >= GIVE_UP_TIME:
            if bot.a["day"]["position"]:
                bot.a["halted"] = "prices stopped while a trade was open; check it by hand"
                log("KILL SWITCH: " + bot.a["halted"])
            else:
                bot.finish("No trade: not enough data arrived (holiday or feed problem)")
            break
        sleep(POLL_SECONDS)
    write_safely(STATE_FILE, json.dumps(bot.a, indent=1))
    write_page(bot.a, "Finished for today.", events, bars)
    log("Finished for today.")
    return bot


def only_copy(name="bot.lock"):
    """Hold a lock file while running, so two bots can't trade at once. Windows frees it if we crash."""
    f = open(name, "a+")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    return f


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if "--replay" in sys.argv:
        from backtest import load_bars
        trades, bot = replay(load_bars("nq_1m.csv"))
        trades.to_csv("replay_trades.csv", index=False)
        print(trades[["entry_time_CT", "side", "exit_reason", "points", "pnl", "note"]].to_string(index=False))
        print(f"\nTrades: {len(trades)}   Total: {trades['pnl'].sum():+.2f} dollars on 1 micro contract")
        print("This is a test on past data. It did not touch the practice account.")
    elif "--resume" in sys.argv:
        a = load_account()
        print("Kill switch was:", a["halted"] or "already off")
        if a["day"] and a["day"]["position"]:
            print("An open practice trade was dropped WITHOUT a result:", a["day"]["position"])
        # Restart the drawdown count from here, otherwise it would trip again at once.
        a.update(halted="", day=None, high=a["balance"])
        write_safely(STATE_FILE, json.dumps(a, indent=1))
        print("Cleared.")
    elif os.path.exists(OFF):
        # Turned off on purpose. Ending normally tells run_bots.py it is done for today.
        print(f"The Morning bot is turned off. Delete {OFF} to turn it back on.")
    else:
        lock = only_copy()
        if lock is None:
            print("The bot is already running in another window. This copy is closing.")
            return
        session()


if __name__ == "__main__":
    main()
