import pandas as pd

from backtest import load_bars, run_orb, summarize

COST_POINTS = 1.0
SPLIT_FRACTION = 0.5    # first half of the mornings = "build", second half = "check"

bars = load_bars("nq_1m.csv")

rows = []
for stop in [25, 50, 75, 100, 150, None]:
    table = run_orb(bars, stop_points=stop, cost_points=COST_POINTS)
    table = table.sort_values("date").reset_index(drop=True)

    cut = int(len(table) * SPLIT_FRACTION)
    build = table.iloc[:cut]
    check = table.iloc[cut:]

    for name, part in [("build", build), ("check", check)]:
        stats = summarize(part)
        stats["stop"] = "none" if stop is None else stop
        stats["period"] = name
        rows.append(stats)

result = pd.DataFrame(rows)
result = result[["stop", "period", "trades", "win_rate", "total_points",
                 "total_ex_best", "worst_streak"]]

print("Build period:", build["date"].iloc[0], "to", build["date"].iloc[-1])
print("Check period:", check["date"].iloc[0], "to", check["date"].iloc[-1])
print("Cost per trade (points):", COST_POINTS)
print(result.to_string(index=False))