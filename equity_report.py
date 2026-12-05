import os
import sys
from datetime import datetime

import matplotlib
matplotlib.use("Agg")   # save charts as image files instead of opening windows
import matplotlib.pyplot as plt
import pandas as pd

from backtest import load_bars, run_orb, summarize

# ---- Settings for this run ----
STOP_POINTS = 50
COST_POINTS = 1.0
LABEL = "orb_30min_stop50"    # a short name for this run; also names the chart file
POINT_VALUE = 20

os.makedirs("reports", exist_ok=True)

# ---- Run the backtest ----
bars = load_bars("nq_1m.csv")
table = run_orb(bars, stop_points=STOP_POINTS, cost_points=COST_POINTS)
trades = table[table["side"].isin(["long", "short"])].copy()

if len(trades) == 0:
    sys.exit("No trades were taken, so there is nothing to chart.")

# ---- Equity curve and drawdown ----
trades["equity"] = trades["points"].cumsum()
trades["peak"] = trades["equity"].cummax().clip(lower=0)
trades["drawdown"] = trades["equity"] - trades["peak"]

max_drawdown = trades["drawdown"].min()

# ---- Draw the chart ----
trade_numbers = list(range(1, len(trades) + 1))

fig, (top, bottom) = plt.subplots(
    2, 1, figsize=(10, 7), sharex=True,
    gridspec_kw={"height_ratios": [2, 1]},
)

top.plot(trade_numbers, trades["equity"].values, marker="o", color="black")
top.axhline(0, color="gray", linewidth=0.8)
top.set_ylabel("Cumulative points")
top.set_title(f"{LABEL}: stop {STOP_POINTS}, cost {COST_POINTS}")

bottom.fill_between(trade_numbers, trades["drawdown"].values, 0, color="red", alpha=0.4)
bottom.set_ylabel("Drawdown (points)")
bottom.set_xlabel("Trade number")

fig.tight_layout()
chart_path = os.path.join("reports", f"{LABEL}_equity.png")
fig.savefig(chart_path, dpi=110)
plt.close(fig)

# ---- Print a summary ----
stats = summarize(table)
print("Chart saved to:", chart_path)
print("Trades:", stats["trades"])
print("Total points:", stats["total_points"])
print("Max drawdown (points):", round(max_drawdown, 1))
print("Max drawdown (dollars, 1 contract):", round(max_drawdown * POINT_VALUE, 2))

# ---- Add this run to the log ----
stats["max_drawdown"] = round(max_drawdown, 1)
record = {
    "run_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "label": LABEL,
    "stop_points": STOP_POINTS,
    "cost_points": COST_POINTS,
    "first_day": str(table["date"].min()),
    "last_day": str(table["date"].max()),
}
record.update(stats)

new_row = pd.DataFrame([record])
log_file = "run_log.csv"
if os.path.exists(log_file):
    log = pd.concat([pd.read_csv(log_file), new_row])
else:
    log = new_row
log.to_csv(log_file, index=False)
print("Run added to:", log_file)