"""Safety tests for the all-day bot. Run: python test_allday_bot.py   (recorded prices, temporary folder)"""
import json, os, tempfile
import numpy as np
import pandas as pd
import allday_bot as bot
from backtest import load_bars

HERE = os.path.dirname(os.path.abspath(__file__))
ALL = load_bars(os.path.join(HERE, "nq_1m.csv"))
NY = "America/New_York"
def check(name, ok, info=""): print("PASS" if ok else "FAIL", name, "" if ok else info); assert ok, name
class Crash(BaseException): pass

expect = bot.replay(ALL)
def world(start, end, crash=(), stop_at=None, outage=None, late=11, flaky=True, bars=ALL):
    """Run the real loop with a pretend clock and prices that arrive late."""
    t = {"now": pd.Timestamp(start, tz=NY), "n": 0}; end = pd.Timestamp(end, tz=NY)
    crash = [pd.Timestamp(c, tz=NY) for c in crash]; said = []
    out = [pd.Timestamp(x, tz=NY) for x in outage] if outage else None
    def get():
        t["n"] += 1
        if flaky and t["n"] % 9 == 0: raise ConnectionError
        if out and out[0] <= t["now"] < out[1]: raise ConnectionError
        seen = bars[(bars.index <= t["now"] - pd.Timedelta(minutes=late)) & (bars.index.date == t["now"].date())]
        return seen
    def sleep(s):
        n = t["now"]; away = n.weekday() > 4 or not 9 <= n.hour < 17
        t["now"] += pd.Timedelta(minutes=5 if away else 2)
        if stop_at and t["now"] >= pd.Timestamp(stop_at, tz=NY): open("STOP", "w").close()
        if t["now"] > end: raise Crash("end")
        if crash and t["now"] > crash[0]: crash.pop(0); raise Crash("crash")
    while True:
        try: bot.run(get, lambda: bars[bars.index < t["now"].normalize()], lambda: t["now"], sleep, lambda *a: said.append(" ".join(map(str, a)))); break
        except Crash as c:
            if str(c) == "end": break
    return said
def fresh(): os.chdir(tempfile.mkdtemp())
book = lambda: pd.read_csv("allday_trades.csv") if os.path.exists("allday_trades.csv") else pd.DataFrame(columns=bot.COLUMNS)
money = lambda: json.load(open("allday_state.json"))
def same(got, want):
    want = want.reset_index(drop=True)
    return len(got) == len(want) and np.allclose(got["pnl"], want["pnl"], atol=.011) and list(got["entry_time_CT"]) == list(want["entry_time_CT"])
span = lambda a, b: expect[[a <= str(d) <= b for d in expect["date"]]]

fresh(); world("2026-12-08 08:00", "2026-12-18 20:00")
check("nine trading days in a row match the replay exactly", same(book(), span("2026-12-08", "2026-12-18")), book())
check("the balance equals the trades", abs(money()["balance"] - 25000 - book()["pnl"].sum()) < .1)
check("the page was drawn", "All-Day Bot" in open("allday_dashboard.html", encoding="utf-8").read())
fresh(); world("2026-12-08 08:00", "2026-12-18 20:00", crash=["2026-12-09 10:15", "2026-12-10 12:40", "2026-12-10 16:12", "2026-12-14 10:44", "2026-12-17 23:00"])
check("five crashes change nothing", same(book(), span("2026-12-08", "2026-12-18")))
fresh(); world("2026-12-17 08:00", "2026-12-17 20:00", stop_at="2026-12-17 13:00")
b = book(); check("STOP closes the open trade and turns it off", len(b) == 1 and b["why"][0] == "STOP file" and not money()["stopped"])
said = world("2026-12-18 08:00", "2026-12-18 20:00"); check("it won't start while STOP is there", len(book()) == 1 and "Delete it" in said[0])
os.remove("STOP"); world("2026-12-18 08:00", "2026-12-18 20:00"); check("deleting STOP lets it run again", len(book()) == 2)
fresh(); world("2026-12-17 11:15", "2026-12-17 20:00"); b = book()
check("starting late doesn't pretend it caught the early trade", len(b) == 0 or b["entry_time_CT"].min() >= "10:00", b)
fresh(); world("2026-12-10 08:00", "2026-12-10 20:00", outage=["2026-12-10 11:50", "2026-12-10 13:05"]); b = book()
check("no trade is taken on prices from a long outage", not (b["entry_time_CT"] == "11:00").any(), b)
half = ALL[~((ALL.index.date == pd.Timestamp("2026-12-17").date()) & (ALL.index.hour >= 13))]
fresh(); world("2026-12-17 08:00", "2026-12-17 20:00", bars=half); b = book()
check("an early close still settles the day", len(b) == 1 and b["why"][0] == "Market closed early" and b["exit_time_CT"][0] in ("11:59", "12:00"), b)
gone = ALL[ALL.index.date != pd.Timestamp("2026-12-17").date()]
fresh(); world("2026-12-17 08:00", "2026-12-17 20:00", bars=gone); check("a holiday means no trades", len(book()) == 0)
fresh(); world("2026-12-17 08:00", "2026-12-17 14:00"); world("2026-12-18 08:00", "2026-12-18 09:00"); b = book()
check("switched off mid-trade: settled with the last price it saw", len(b) == 1 and b["why"][0] == "Bot was off", b)
fresh(); json.dump({"balance": 21300.0, "high": 25000.0, "stopped": "", "date": "", "bars": {}, "skip": [], "settled": ""}, open("allday_state.json", "w"))
world("2026-12-09 08:00", "2026-12-14 20:00"); check("15% below the high turns it off", money()["stopped"] and len(book()) == 1)
p = np.linspace(1000, 1000, 390); s = {"balance": 10000.0, "skip": [], "date": "a", "settled": ""}
big = bot.guard(s, np.c_[p, p, p, p] * 27 + np.r_[np.zeros(25), np.full(365, 300)][:, None], 27000, [np.full(390, .002)] * 14)
check("a trade that risks over 1% is refused", not big["trades"] and not big["position"])
bot.look_, os.environ["x"] = bot.look, "1"
import bot_page; keep, bot_page.render_all_day = bot_page.render_all_day, None
fresh(); world("2026-12-17 08:00", "2026-12-17 20:00"); bot_page.render_all_day = keep
check("a broken page can't stop trading", same(book(), span("2026-12-17", "2026-12-17")))
print("\nALL ALL-DAY TESTS PASSED")
