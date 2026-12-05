import pandas as pd

# Window to study, in Eastern time (the market open is 09:30 Eastern)
WINDOW_START = "09:30"
WINDOW_END = "09:59"   # last one-minute bar of the first 30 minutes

# Load the saved file; the first column holds the timestamps
bars = pd.read_csv("nq_1m.csv", index_col=0)

# Make Python treat the timestamps as real times, shown in New York time
bars.index = pd.to_datetime(bars.index, utc=True).tz_convert("America/New_York")

# Keep only the bars between the start and end times, on every day
window = bars.between_time(WINDOW_START, WINDOW_END).copy()

# Add a column saying which day each bar belongs to
window["date"] = window.index.date

# For each day, find the highest high and lowest low in the window
daily = window.groupby("date").agg(
    range_high=("High", "max"),
    range_low=("Low", "min"),
)
daily["range_size"] = daily["range_high"] - daily["range_low"]

print(daily)
print("Average range (points):", round(daily["range_size"].mean(), 2))