import os
import sys
from datetime import date, datetime

import pandas as pd

from backtest import load_bars, run_orb, summarize

# ---- THE FROZEN RULES: do not change these once the forward test has started ----
STOP_POINTS = 50
COST_POINTS = 1.0
RANGE_START = "09:30"      # Eastern time (8:30 Central)
RANGE_END = "09:59"
WATCH_START = "10:00"
WATCH_END = "11:00"
FREEZE_AFTER = date(2026, 12, 4)    # only mornings AFTER this date count
POINT_VALUE = 20

RULES_TEXT = (f"stop {STOP_POINTS}, cost {COST_POINTS}, "
              f"range {RANGE_START}-{RANGE_END}, watch {WATCH_START}-{WATCH_END}, "
              f"after {FREEZE_AFTER}")
LOG_FILE = "forward_log.csv"

bars = load_bars("nq_1m.csv")
print("Rules:", RULES_TEXT)
print("Data runs through:", bars.index[-1].date())

# ---- Stop if the rules differ from the last logged run ----
old_log = None
if os.path.exists(LOG_FILE):
    old_log = pd.read_csv(LOG_FILE)
    if old_log["rules"].iloc[-1] != RULES_TEXT:
        sys.exit("The rules differ from the last logged run. If you changed them "
                 "on purpose, that is a NEW test: rename forward_log.csv first.")

# ---- Run the frozen rules on all data, then keep only the forward mornings ----
table = run_orb(bars, stop_points=STOP_POINTS, cost_points=COST_POINTS,
                range_start=RANGE_START, range_end=RANGE_END,
                watch_start=WATCH_START, watch_end=WATCH_END)

forward = table[table["date"] > FREEZE_AFTER]
stats = summarize(forward)

if forward.empty:
    print("No forward mornings yet. Update your data after a trading day, then run again.")
else:
    print()
    print(forward.to_string(index=False))
    print()
    print("Mornings counted:", len(forward))
    print("Trades:", stats["trades"])
    print("Win rate (%):", stats["win_rate"])
    print("Total points:", stats["total_points"])
    print("Total dollars (1 contract):", round(stats["total_points"] * POINT_VALUE, 2))
    print("Worst losing streak:", stats["worst_streak"])
    forward.to_csv("forward_trades.csv", index=False)

# ---- Add a snapshot of this run to the log ----
record = {
    "run_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "rules": RULES_TEXT,
    "mornings": len(forward),
}
record.update(stats)
new_row = pd.DataFrame([record])

if old_log is not None:
    log = pd.concat([old_log, new_row])
else:
    log = new_row
log.to_csv(LOG_FILE, index=False)
print("Snapshot added to:", LOG_FILE)