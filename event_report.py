import pandas as pd

from backtest import load_bars, load_event_dates, run_orb, summarize

STOP_POINTS = 50
COST_POINTS = 1.0

bars = load_bars("nq_1m.csv")
events = load_event_dates("events.csv")
table = run_orb(bars, stop_points=STOP_POINTS, cost_points=COST_POINTS)

normal_days = table[~table["date"].isin(events)]
event_days = table[table["date"].isin(events)]

print("Event days listed:", len(events))
print("Mornings flagged incomplete:", int((table["side"] == "incomplete").sum()))
print()

rows = []
for name, part in [("all days", table),
                   ("without event days", normal_days),
                   ("event days only", event_days)]:
    stats = summarize(part)
    stats["group"] = name
    rows.append(stats)

result = pd.DataFrame(rows)
result = result[["group", "trades", "win_rate", "avg_win", "avg_loss",
                 "total_points", "total_ex_best", "worst_streak"]]
print(result.to_string(index=False))