import pandas as pd

# ---- Settings (Eastern time, because that's how the data is stamped) ----
RANGE_START = "09:30"
RANGE_END = "09:59"
WATCH_START = "10:00"
WATCH_END = "10:30"

# ---- Load the data ----
bars = pd.read_csv("nq_1m.csv", index_col=0)
bars.index = pd.to_datetime(bars.index, utc=True).tz_convert("America/New_York")

# ---- Test the setup one day at a time ----
results = []   # an empty list; we'll add one result per day

for day, day_bars in bars.groupby(bars.index.date):
    opening = day_bars.between_time(RANGE_START, RANGE_END)
    watch = day_bars.between_time(WATCH_START, WATCH_END)

    # Skip days that have no bars in these windows
    if opening.empty or watch.empty:
        continue

    range_high = opening["High"].max()
    range_low = opening["Low"].min()

    side = "none"
    entry_time = None

    # Walk through the watch period one minute at a time
    for time, bar in watch.iterrows():
        if bar["High"] > range_high:
            side = "long"
            entry_time = time
            break
        if bar["Low"] < range_low:
            side = "short"
            entry_time = time
            break

    final_close = watch["Close"].iloc[-1]

    if side == "long":
        points = final_close - range_high
    elif side == "short":
        points = range_low - final_close
    else:
        points = 0.0

    entry_ct = ""
    if entry_time is not None:
        entry_ct = entry_time.tz_convert("America/Chicago").strftime("%H:%M")

    results.append({
        "date": day,
        "side": side,
        "entry_time_CT": entry_ct,
        "points": round(points, 2),
    })

summary = pd.DataFrame(results)
print(summary)
print("Total points:", summary["points"].sum())