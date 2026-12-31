"""
FREE TEST - gets official NQ prices for June 2010 to 2019 and tests the all-day bot's rule on them.

    python free_test.py            download (first time only), then test
    python free_test.py --test     test again without downloading

Needs a free Databento account (databento.com/signup). New accounts get free credit.
It asks for your key and hides it as you paste. The key is never saved or printed.
It shows the exact price first and downloads nothing unless you type yes. It refuses anything above $40.
It never asks for prices from 2020 or later. Those stay saved for the one-time check.
"""
import getpass
import os
import subprocess
import sys

import numpy as np
import pandas as pd

import ideas

FOLDER, MOST = "free_archive", 40.0
ASK = dict(dataset="GLBX.MDP3", symbols=["NQ.v.0"], stype_in="continuous", schema="ohlcv-1m")
YEARS = {y: (f"{y}-01-01" if y > 2010 else "2010-06-07", f"{y + 1}-01-01") for y in range(2010, 2020)}


def path(year):
    return os.path.join(FOLDER, f"nq_{year}.parquet")


def tidy(df):
    """Databento's table -> the layout the other tests read, in New York time."""
    df = df[df.index.year < 2020]
    ts = df.index.tz_convert("America/New_York").tz_localize(None)
    return pd.DataFrame({"timestamp": ts, **{c: df[c].to_numpy(float) for c in ("open", "high", "low", "close")},
                         "volume": df["volume"].to_numpy(), "contract": df["instrument_id"].to_numpy()})


def download(client=None, ask=input, say=print):
    todo = [y for y in YEARS if not os.path.exists(path(y))]
    if not todo:
        say("The prices are already here.")
        return True
    if client is None:
        try:
            import databento
        except ImportError:
            say("Installing Databento's own download tool first. This takes about a minute...")
            done = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "databento==0.94.0"])
            if done.returncode:
                say("The install didn't work. Send Claude a picture of this window.")
                return False
            import databento
        key = getpass.getpass("Paste your Databento key and press Enter (nothing will show as you paste): ").strip()
        try:
            client = databento.Historical(key)
        except Exception:
            say("That doesn't look like a Databento key. It starts with db- and is on the API keys page of your account.")
            return False
    try:
        price = sum(client.metadata.get_cost(**ASK, start=YEARS[y][0], end=YEARS[y][1]) for y in todo)
    except Exception as problem:
        say(f"Databento didn't answer the price question ({type(problem).__name__}). Nothing was downloaded. "
            "Check the key and your internet, then try again.")
        return False
    say(f"\nDatabento's price for these prices: ${price:.2f}. Free credit is used first, if your account has enough left.")
    if price > MOST:
        say(f"That is more than ${MOST:.0f}, so this program won't buy it. Tell Claude.")
        return False
    say("Check that your free credit on their billing page covers it. Anything above your credit is charged to you.")
    if ask("Type yes to download, or anything else to stop: ").strip().lower() != "yes":
        say("Stopped. Nothing was downloaded.")
        return False
    os.makedirs(FOLDER, exist_ok=True)
    for y in todo:
        say(f"Getting {y}...")
        try:
            table = tidy(client.timeseries.get_range(**ASK, start=YEARS[y][0], end=YEARS[y][1]).to_df())
        except Exception as problem:
            say(f"The download of {y} failed ({type(problem).__name__}). Finished years are kept. Run this again to go on.")
            return False
        table.to_parquet(path(y) + ".tmp", index=False)
        os.replace(path(y) + ".tmp", path(y))
    return True


def days_without_rolls():
    """Full days, minus the first day of each new contract: its gap from yesterday isn't a real move."""
    ideas.FIRST = pd.Timestamp("2010-01-01").date()
    days = ideas.full_days(FOLDER)
    main = {}
    for y in YEARS:
        t = pd.read_parquet(path(y), columns=["timestamp", "contract"])
        t = t[(t["timestamp"].dt.hour >= 10) & (t["timestamp"].dt.hour < 16)]
        main.update(t.groupby(t["timestamp"].dt.date)["contract"].last().to_dict())
    order = sorted(main)
    rolled = {d for before, d in zip(order, order[1:]) if main[before] != main[d]}
    return [x for x in days if x[0] not in rolled], len(rolled)


def verdict(t):
    """t: one row per day with 'percent'. The marks were written in ideas.md before any result was seen."""
    t = t.assign(year=[d.year for d in t["date"]])
    fresh = t[t["year"] <= 2015]
    by = fresh.groupby("year")["percent"].sum()
    score = fresh["percent"].mean() / (fresh["percent"].std(ddof=1) / np.sqrt(len(fresh)))
    marks = {"Made money in total": by.sum() > 0,
             "Still made money without its best year": by.sum() - by.max() > 0,
             "Made money in at least 4 of the 6 years": (by > 0).sum() >= 4,
             "Score of 2.0 or higher": score >= 2.0}
    return by, score, marks


def test(say=print):
    days, rolled = days_without_rolls()
    say(f"\n{len(days):,} full days, {days[0][0]} to {days[-1][0]}. {rolled} contract-change days left out.")
    result = None
    for cost in (1.0, 0.6):
        ideas.COST, past, rows = cost, [], []
        for d, b, prev in days:
            if len(past) == 14:
                rows.append((d, sum(ideas.unusual_move(b, prev, past)) / b[0, 0] * 100))
            past = past[-13:] + [np.abs(b[:, 3] / b[0, 0] - 1)]
        t = pd.DataFrame(rows, columns=["date", "percent"])
        by, score, marks = verdict(t)
        if cost == 1.0:
            result = marks
            say("\nTHE TEST: all-day rule, June 2010 to 2015, 1 point of cost per trade")
            for y, v in by.items():
                say(f"   {y}: {v:+.1f}%")
            say(f"   Total {by.sum():+.1f}%, score {score:.2f}\n")
            for name, ok in marks.items():
                say(f"   {'PASS' if ok else 'FAIL'}  {name}")
            old = t[[d.year > 2015 for d in t["date"]]]
            say(f"\n   2016 to 2019, already seen on other prices: {old['percent'].sum():+.1f}% here, +32.1% there")
        else:
            say(f"   For information only, at 0.6 points of cost: {by.sum():+.1f}%")
    ideas.COST = 1.0
    say("\n" + ("All four passed. That's encouraging, not proof. Bring this to Claude." if all(result.values())
                else "It did not pass. That is a real answer. Bring this to Claude before changing anything."))
    return result


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if "--test" in sys.argv or download():
        missing = [y for y in YEARS if not os.path.exists(path(y))]
        if missing:
            return print("The prices aren't all here yet. Run: python free_test.py")
        test()


if __name__ == "__main__":
    main()
