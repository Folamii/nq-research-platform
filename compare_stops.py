import pandas as pd

from backtest import load_bars, run_orb, summarize

COST_POINTS = 1.0     # commission + slippage guess, in points

bars = load_bars("nq_1m.csv")

rows = []
for stop in [25, 50, 75, 100, 150, None]:
    table = run_orb(bars, stop_points=stop, cost_points=COST_POINTS)
    stats = summarize(table)
    stats["stop"] = "none" if stop is None else stop
    rows.append(stats)

comparison = pd.DataFrame(rows)
comparison = comparison[["stop", "trades", "win_rate", "avg_win", "avg_loss",
                         "total_points", "total_ex_best", "worst_streak"]]

print("Cost per trade (points):", COST_POINTS)
print(comparison.to_string(index=False))