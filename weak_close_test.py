"""
WEAK CLOSE TEST - idea 6 in ideas.md. Uses the 2010 to 2019 prices in free_archive.
    python weak_close_test.py
"""
import os
import sys

import numpy as np
import pandas as pd

import free_test
import ideas

LIMIT, CHECK, COST, TRIES = 0.2, 385, 1.0, 10_000     # minute 385 after 8:30 is 2:55 pm Central


def nights(days, contract):
    """One row per full day: where it stood at 2:55, the 2:56 price, and the move to the next full day's 2:56."""
    rows = []
    for (d, b, _), (d2, b2, _) in zip(days, days[1:]):
        seen = b[:CHECK]
        low, high = seen[:, 2].min(), seen[:, 1].max()
        place = (seen[-1, 3] - low) / (high - low) if high > low else 0.5
        start, end = b[CHECK + 1, 0], b2[CHECK + 1, 0]
        dip = min(b[CHECK + 1:, 2].min(), b2[:CHECK + 1, 2].min())
        rows.append((d, d2, place, start, end - start, dip - start, contract[d] == contract[d2] and (d2 - d).days <= 6))
    return pd.DataFrame(rows, columns=["date", "until", "place", "price", "points", "dip", "ok"])


def held(t):
    """The nights the rule holds. The cost is paid once per trade, on its first night."""
    t = t[t["ok"]].copy()
    h = t[t["place"] < LIMIT].copy()
    new = ~h["date"].isin(set(h["until"]))
    h["percent"] = (h["points"] - np.where(new, COST, 0)) / h["price"] * 100
    h["new"] = new
    return t, h


def judge(t, h, seed=1):
    year = pd.Series([d.year for d in h["date"]], index=h.index)
    by = h.groupby(year)["percent"].sum().reindex(range(2010, 2020), fill_value=0.0)
    score = h["percent"].mean() / (h["percent"].std(ddof=1) / np.sqrt(len(h)))
    every = (t["points"] / t["price"] * 100).to_numpy()
    paid = COST / h["price"].mean() * 100 * h["new"].mean()                    # same average cost for the random tries
    rng = np.random.default_rng(seed)
    luck = np.array([rng.choice(every, len(h), replace=False).mean() for _ in range(TRIES)]) - paid
    beats = (h["percent"].mean() > luck).mean() * 100
    marks = {"Made money in both halves": by.loc[:2014].sum() > 0 and by.loc[2015:].sum() > 0,
             "Made money in at least 7 of 10 years": (by > 0).sum() >= 7,
             "Still made money without its best year": by.sum() - by.max() > 0,
             "Score of 2.0 or higher": score >= 2.0,
             "Beat at least 95% of random nights": beats >= 95}
    return by, score, beats, every.mean() - paid, marks


def load():
    days, _ = free_test.days_without_rolls()                # sets the start year
    days = ideas.full_days(free_test.FOLDER)                # keep contract-change days; those nights are skipped instead
    contract = {}
    for y in free_test.YEARS:
        c = pd.read_parquet(free_test.path(y), columns=["timestamp", "contract"])
        c = c[(c["timestamp"].dt.hour >= 10) & (c["timestamp"].dt.hour < 16)]
        contract.update(c.groupby(c["timestamp"].dt.date)["contract"].last().to_dict())
    return days, contract


def main(say=print):
    t, h = held(nights(*load()))
    by, score, beats, usual, marks = judge(t, h)
    say(f"IDEA 6, buy the weak close: {len(h)} nights held, {int(h['new'].sum())} trades, {t['date'].iloc[0]} to {t['date'].iloc[-1]}\n")
    for y, v in by.items():
        say(f"   {y}: {v:+.1f}%")
    say(f"   Total {by.sum():+.1f}%, score {score:.2f}, {(h['percent'] > 0).mean():.0%} of nights won")
    say(f"   Average night held {h['percent'].mean():+.3f}%. Average of any night {usual:+.3f}%. Beat {beats:.1f}% of random tries.\n")
    for name, ok in marks.items():
        say(f"   {'PASS' if ok else 'FAIL'}  {name}")
    path = h["percent"].cumsum()
    worst = (np.maximum(path.cummax(), 0) - path).max()
    size = 27_700 * 2                                       # one micro contract, about today's price
    say(f"\n   Worst losing stretch {worst:.1f}%, worst single night {h['percent'].min():.1f}%, deepest dip while holding {(h['dip'] / h['price']).min() * 100:.1f}%")
    say(f"   On one micro contract today that stretch is about ${worst / 100 * size:,.0f}. To keep it inside the 15% limit: about ${worst / 15 * size:,.0f}.")
    say("\n" + ("All five passed." if all(marks.values()) else "It did not pass all five."))
    return marks


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sys.exit(None if main() is not None else 1)
