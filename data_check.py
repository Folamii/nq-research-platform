import pandas as pd

from backtest import load_bars
from features import compute_day_features

bars = load_bars("nq_1m.csv")

# ---- Part 1: how many bars does each day have in each window? ----
rows = []
for day, day_bars in bars.groupby(bars.index.date):
    premarket = day_bars.between_time("04:00", "09:29")
    opening = day_bars.between_time("09:30", "09:59")
    watch = day_bars.between_time("10:00", "11:00")
    cash_close = day_bars.between_time("15:59", "15:59")

    rows.append({
        "date": day,
        "day": pd.Timestamp(day).day_name()[:3],
        "all_bars": len(day_bars),
        "pre(330)": len(premarket),
        "open(30)": len(opening),
        "watch(61)": len(watch),
        "has_3:59pm": len(cash_close) > 0,
    })

report = pd.DataFrame(rows)
print("PART 1: bars per window (the number in brackets is what a full day has)")
print(report.to_string(index=False))

# ---- Part 2: the five biggest overnight gaps ----
features = compute_day_features(bars)
features["abs_gap"] = features["gap"].abs()
biggest = features.sort_values("abs_gap", ascending=False).head(5)
print()
print("PART 2: five biggest overnight gaps (points)")
print(biggest[["date", "gap"]].to_string(index=False))

# ---- Part 3: the five biggest one-minute price jumps ----
change = bars["Close"].diff().abs()
minutes_apart = bars.index.to_series().diff().dt.total_seconds() / 60
one_minute_changes = change[minutes_apart == 1]
print()
print("PART 3: five biggest close-to-close jumps between neighboring minutes")
print(one_minute_changes.sort_values(ascending=False).head(5))