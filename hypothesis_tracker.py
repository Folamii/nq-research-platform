from datetime import date

import pandas as pd

from backtest import load_bars, run_orb
from features import compute_day_features

# ---- Fixed in advance (see hypotheses.md): do not edit after looking at results ----
WRITTEN_ON = date(2026, 12, 5)      # only mornings after this date count
STOP_POINTS = 50
COST_POINTS = 1.0
RANGE_POSITION_CUT = 0.8
RANGE_SIZE_CUT = 309.75             # medians from the first 17 trades
PRE_RANGE_CUT = 305.25

bars = load_bars("nq_1m.csv")
features = compute_day_features(bars)
trades = run_orb(bars, stop_points=STOP_POINTS, cost_points=COST_POINTS)

data = features.merge(trades, on="date")
data = data[data["side"].isin(["long", "short"])]
data = data[data["date"] > WRITTEN_ON]

print("Trades counted (mornings after", WRITTEN_ON, "):", len(data))
print()


def describe(label, group):
    """Print how many trades, how many wins, and the average points for a group."""
    count = len(group)
    if count == 0:
        print(f"  {label}: no trades yet")
        return
    wins = int((group["points"] > 0).sum())
    average = round(group["points"].mean(), 1)
    print(f"  {label}: {count} trades, {wins} wins, average {average} points")


print("H1: long breakouts after a range that closed in its top 20% do worse")
is_h1 = (data["side"] == "long") & (data["range_position"] > RANGE_POSITION_CUT)
describe("matching mornings ", data[is_h1])
describe("all other trades  ", data[~is_h1])
print()

print("H2: a positive overnight gap does better than a negative gap")
describe("gap above zero    ", data[data["gap"] > 0])
describe("gap zero or below ", data[data["gap"] <= 0])
print()

print("H3: range size and premarket range do not separate winners from losers")
describe("range size above cut", data[data["range_size"] > RANGE_SIZE_CUT])
describe("range size at/below ", data[data["range_size"] <= RANGE_SIZE_CUT])
describe("premarket above cut ", data[data["pre_range"] > PRE_RANGE_CUT])
describe("premarket at/below  ", data[data["pre_range"] <= PRE_RANGE_CUT])
print()
print("Reminder: groups with fewer than about 20 trades are anecdotes, not evidence.")