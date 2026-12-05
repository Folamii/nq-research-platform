import pandas as pd

# ---- Settings (times are Eastern, because that's how the data is stamped) ----
RANGE_START = "09:30"
RANGE_END = "09:59"
WATCH_START = "10:00"
WATCH_END = "11:00"
STOP_POINTS = 50      # exit if price moves this far against you
COST_POINTS = 5.0     # placeholder for commission + slippage per trade
POINT_VALUE = 20      # dollars per NQ point

# ---- Load the data ----
bars = pd.read_csv("nq_1m.csv", index_col=0)
bars.index = pd.to_datetime(bars.index, utc=True).tz_convert("America/New_York")

results = []

for day, day_bars in bars.groupby(bars.index.date):
    opening = day_bars.between_time(RANGE_START, RANGE_END)
    watch = day_bars.between_time(WATCH_START, WATCH_END)

    if opening.empty or watch.empty:
        continue

    range_high = opening["High"].max()
    range_low = opening["Low"].min()

    # ---- Step A: find the first breakout ----
    side = "none"
    entry_time = None
    entry_price = None

    for time, bar in watch.iterrows():
        broke_high = bar["High"] > range_high
        broke_low = bar["Low"] < range_low

        if broke_high and broke_low:
            side = "skipped"
            break
        if broke_high:
            side = "long"
            entry_time = time
            entry_price = range_high
            break
        if broke_low:
            side = "short"
            entry_time = time
            entry_price = range_low
            break

    # ---- Step B: manage the trade (stop loss or time exit) ----
    points = 0.0
    exit_reason = ""

    if side in ("long", "short"):
        later = watch[watch.index > entry_time]
        exit_price = watch["Close"].iloc[-1]
        exit_reason = "time"

        for time, bar in later.iterrows():
            if side == "long" and bar["Low"] <= entry_price - STOP_POINTS:
                exit_price = entry_price - STOP_POINTS
                exit_reason = "stop"
                break
            if side == "short" and bar["High"] >= entry_price + STOP_POINTS:
                exit_price = entry_price + STOP_POINTS
                exit_reason = "stop"
                break

        if side == "long":
            points = exit_price - entry_price
        else:
            points = entry_price - exit_price

        points = points - COST_POINTS

    entry_ct = ""
    if entry_time is not None:
        entry_ct = entry_time.tz_convert("America/Chicago").strftime("%H:%M")

    results.append({
        "date": day,
        "side": side,
        "entry_time_CT": entry_ct,
        "exit": exit_reason,
        "points": round(points, 2),
    })

# ---- Statistics ----
summary = pd.DataFrame(results)
trades = summary[summary["side"].isin(["long", "short"])]

print(summary)
print()
print("Trades taken:", len(trades))

if len(trades) > 0:
    winners = trades[trades["points"] > 0]
    losers = trades[trades["points"] <= 0]

    win_rate = len(winners) / len(trades) * 100
    avg_win = winners["points"].mean() if len(winners) > 0 else 0
    avg_loss = losers["points"].mean() if len(losers) > 0 else 0
    total = trades["points"].sum()

    streak = 0
    worst_streak = 0
    for p in trades["points"]:
        if p <= 0:
            streak = streak + 1
            if streak > worst_streak:
                worst_streak = streak
        else:
            streak = 0

    print("Win rate (%):", round(win_rate, 1))
    print("Average win (points):", round(avg_win, 2))
    print("Average loss (points):", round(avg_loss, 2))
    print("Total (points):", round(total, 2))
    print("Total (dollars, 1 contract):", round(total * POINT_VALUE, 2))
    print("Worst losing streak:", worst_streak)

    summary.to_csv("orb_results.csv", index=False)