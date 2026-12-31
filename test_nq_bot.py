"""Safety tests for the paper bot. Run: python test_nq_bot.py   (uses a temporary folder)"""
import json
import os
import tempfile
from collections import namedtuple

import pandas as pd

import nq_bot as n
from backtest import load_bars, run_orb

HERE = os.path.dirname(os.path.abspath(__file__))
B = namedtuple("B", "Open High Low Close")
T = lambda t, d="2026-12-23": pd.Timestamp(f"{d} {t}", tz="America/New_York")


def ready(account=None, low=90, **kw):
    out = []
    bot = n.Bot(account, out.append, **{"stop_file": None, **kw})
    bot.start_day(T("09:30").date())
    for m in range(30):
        bot.on_bar(T(f"09:{30 + m}"), B(100, 110, low, 100))
    return bot, out


def check(name, ok):
    print("PASS" if ok else "FAIL", name)
    assert ok, name


bot, out = ready()
bot.on_bar(T("10:00"), B(105, 112, 104, 111)); bot.on_bar(T("10:01"), B(111, 111, 40, 45))
check("stop loss closes the trade at -1R plus costs", out[0]["points"] == -50.25 and out[0]["pnl"] == -102.0)
bot.on_bar(T("10:02"), B(105, 300, 104, 290))
check("only one trade a day", len(out) == 1)

bot, out = ready()
bot.on_bar(T("10:00"), B(105, 112, 104, 111)); bot.on_bar(T("10:01"), B(20, 25, 10, 15))
check("a jump past the stop fills at the worse price", out[0]["exit_price"] == 19.75)

bot, out = ready(low=20)
bot.on_bar(T("10:00"), B(105, 112, 55, 111))
check("stop touched in the entry minute counts as a loss", out and out[0]["note"] != "")

bot, out = ready()
bot.on_bar(T("10:00"), B(95, 96, 88, 89)); bot.on_bar(T("11:00"), B(60, 61, 58, 59))
check("short trade is closed at 11:00", out[0]["exit_reason"] == "time" and out[0]["points"] == 30.5)

bot, out = ready()
bot.on_bar(T("10:00"), B(100, 112, 88, 100))
check("a minute that breaks both sides is skipped", not out and bot.a["day"]["phase"] == "done")

bot, out = ready()
bot.on_bar(T("10:00"), B(105, 112, 104, 111), age=45)
check("a stale signal is not chased", bot.a["day"]["position"] is None and "too late" in bot.a["day"]["result"])

bot, out = ready({**n.new_account(), "balance": 8000.0, "high": 8000.0})
bot.on_bar(T("10:00"), B(105, 112, 104, 111))
check("a small account can't take the trade", "too small" in bot.a["day"]["result"])

bot, out = ready({**n.new_account(), "balance": 12800.0})
bot.on_bar(T("10:00"), B(105, 112, 104, 111)); bot.on_bar(T("10:01"), B(111, 111, 40, 45))
check("kill switch turns on at 15% below the high", bool(bot.a["halted"]))
bot.start_day(T("09:30", "2026-12-24").date())
check("kill switch blocks the next day", "kill switch" in bot.blocked(0))

bot = n.Bot(stop_file=None); bot.start_day(T("09:30").date())
for m in range(20): bot.on_bar(T(f"09:{30 + m}"), B(100, 110, 90, 100))
bot.on_bar(T("10:00"), B(105, 112, 104, 111))
check("missing opening bars means no trade", "20 of 30" in bot.a["day"]["result"])

bars = load_bars(os.path.join(HERE, "nq_1m.csv"))
old = run_orb(bars); old = old[old["side"].isin(["long", "short"])]
new = n.replay(bars, risk_limits=False)[0]
check("same days, sides and entry minutes as the frozen backtest",
      [(str(r.date), r.side, r.entry_time_CT) for r in old.itertuples()]
      == [(r.entry_time_CT[:10], r.side, r.entry_time_CT[-5:]) for r in new.itertuples()])

os.chdir(tempfile.mkdtemp())
stop = os.path.abspath("STOP")
bot, out = ready(stop_file=stop)
bot.on_bar(T("10:00"), B(105, 112, 104, 111)); open(stop, "w").close(); bot.on_bar(T("10:01"), B(111, 113, 108, 112))
check("STOP file closes the trade", out[0]["exit_reason"] == "STOP file")
os.remove(stop)

# A whole live morning on recorded prices arriving 11 minutes late, with a crash in the middle
day = bars[bars.index.date == pd.Timestamp("2026-12-17").date()]
clock = {"t": T("09:55", "2026-12-17"), "calls": 0, "crash": T("10:20", "2026-12-17")}


class Crash(BaseException):
    pass


def feed():
    clock["calls"] += 1
    if clock["calls"] % 7 == 0:
        raise ConnectionError("pretend internet problem")
    return day[day.index <= clock["t"] - pd.Timedelta(minutes=11)]


def wait(seconds):
    clock["t"] += pd.Timedelta(seconds=seconds)
    if clock["crash"] and clock["t"] > clock["crash"]:
        clock["crash"] = None
        raise Crash


try:
    n.session(feed, lambda: clock["t"], wait)
except Crash:
    pass
check("the open trade survived a crash", json.load(open("paper_state.json"))["day"]["position"] is not None)
clock["t"] += pd.Timedelta(minutes=3)
n.session(feed, lambda: clock["t"], wait)
live = pd.read_csv("paper_trades.csv")
same = new[new["entry_time_CT"].str.startswith("2026-12-17")]
check("live morning gives the same trade as the replay", len(live) == 1 and live["pnl"][0] == same["pnl"].iloc[0])
page = open("bot_dashboard.html", encoding="utf-8").read()
check("dashboard shows the result", "up $100.00" in page and "polyline" in page)
import bot_page
good, bot_page.render = bot_page.render, None
os.remove("paper_state.json"); os.remove("paper_trades.csv"); clock["t"] = T("09:55", "2026-12-17")
n.session(feed, lambda: clock["t"], wait); bot_page.render = good
check("a broken page can't stop a trade", pd.read_csv("paper_trades.csv")["pnl"][0] == 100.0)
first = n.only_copy()
check("a second copy of the bot refuses to start", first is not None and n.only_copy() is None)
print("\nALL SAFETY TESTS PASSED")
