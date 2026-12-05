import pandas as pd

from backtest import load_bars, run_orb
from features import compute_day_features

STOP_POINTS = 50
COST_POINTS = 1.0

bars = load_bars("nq_1m.csv")
features = compute_day_features(bars)
trades = run_orb(bars, stop_points=STOP_POINTS, cost_points=COST_POINTS)

missing = trades[trades["side"].isin(["long", "short"]) & ~trades["date"].isin(features["date"])]
print("Trades with no features:", list(missing["date"]))

# Join the two tables: match each morning's features to that morning's result
data = features.merge(trades, on="date")
data = data[data["side"].isin(["long", "short"])]

columns = ["date", "side", "points", "range_size", "pre_range", "gap", "range_position"]
print(data[columns].to_string(index=False))
print()

# For each feature, split the mornings into a "low" half and a "high" half
for name in ["range_size", "pre_range", "gap", "range_position"]:
    valid = data.dropna(subset=[name])
    middle = valid[name].median()
    low = valid[valid[name] <= middle]
    high = valid[valid[name] > middle]

    print(name, "| median:", round(middle, 2))
    print("   low half :", len(low), "trades, average points", round(low["points"].mean(), 1))
    print("   high half:", len(high), "trades, average points", round(high["points"].mean(), 1))