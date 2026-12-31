"""
One-minute Nasdaq futures prices for the practice bots. It only reads prices.

Yahoo stopped sending minute prices for futures on December 30, 2026. While they are missing, this uses the QQQ fund, which
holds the same 100 companies, scaled up to the size of the futures price. On 33 days with both, November 6 to December 28,
2026, the weak-close rule made the same decision every time. Real futures prices take over again as soon as they return.
Days that used QQQ are listed in standin_days.csv, so those results can be told apart.
"""
import json
import os

import pandas as pd

EASTERN, RATIO, DAYS = "America/New_York", "nq_ratio.json", "standin_days.csv"
COLUMNS = ["Open", "High", "Low", "Close"]
missed = None                                                      # when the futures prices were last found missing
note = ""                                                          # added to the bots' pages


def download(symbol, days):
    import yfinance as yf
    b = yf.Ticker(symbol).history(period=days, interval="1m", prepost=symbol == "QQQ", auto_adjust=False)
    if len(b):
        b.index = b.index.tz_convert(EASTERN)
        b = b.dropna(subset=COLUMNS)
    return b


def saved_futures():
    b = pd.read_csv("nq_1m.csv", index_col=0)
    b.index = pd.to_datetime(b.index, utc=True).tz_convert(EASTERN)
    return b


def ratio(get):
    """Futures price divided by QQQ's price, measured once on the last market minutes that have both. Kept the same after that,
    so a trade's result is simply how far QQQ moved."""
    try:
        with open(RATIO, encoding="utf-8") as f:
            return float(json.load(f)["ratio"])
    except (OSError, ValueError, KeyError):
        pass
    q, n = get("QQQ", "5d"), saved_futures()
    both = pd.concat([n["Close"].rename("n"), q["Close"].rename("q")], axis=1).dropna().between_time("09:30", "15:59").tail(390)
    if len(both) < 200:
        raise ValueError("not enough shared prices to compare QQQ with the futures")
    r = both["n"] / both["q"]
    if r.max() / r.min() - 1 > .005:
        raise ValueError("QQQ and the futures didn't move together, so QQQ can't stand in")
    with open(RATIO + ".part", "w", encoding="utf-8") as f:
        json.dump({"ratio": float(r.median()), "measured": str(both.index[-1])}, f)
    os.replace(RATIO + ".part", RATIO)
    return float(r.median())


def write_down(bot, day):
    line = f"{day},{bot}\n"
    old = open(DAYS, encoding="utf-8").read() if os.path.exists(DAYS) else "date,bot\n"
    if line not in old:
        with open(DAYS, "w", encoding="utf-8") as f:
            f.write(old + line)


def fetch(days, bot, now=None, get=download):
    global note, missed
    now = now or pd.Timestamp.now(tz=EASTERN)
    wait = missed is not None and pd.Timedelta(0) <= now - missed < pd.Timedelta(minutes=10)
    real = None if wait else get("NQ=F", days)                     # while they're off, look for them every 10 minutes
    market = now.weekday() < 5 and "09:45" <= now.strftime("%H:%M") < "17:00"
    if real is not None and len(real) and not (market and now - real.index[-1] > pd.Timedelta(minutes=60)):
        note, missed = "", None
        return real
    missed = missed if wait else now
    q = get("QQQ", days)
    if not len(q):
        return q if real is None else real
    q = q[COLUMNS] * ratio(get)
    q = ((q * 4).round() / 4)                                      # futures move in quarter points
    note = " Using QQQ's prices as a stand-in, because Yahoo's futures prices are off."
    if q.index[-1].date() == now.date():
        write_down(bot, now.date())
    return q
