import glob

import pandas as pd

from backtest import run_orb

SYMBOL = "NQ"
FOLDER = "archive_sample/intraday_sample/by_date/futures_1min"

files = sorted(glob.glob(FOLDER + "/*.parquet"))
print("Daily files found:", len(files))

data = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
data["timestamp"] = pd.to_datetime(data["timestamp"])

print("Symbols in the pack:", sorted(data["symbol"].unique()))
print("Timestamp type:", data["timestamp"].dtype)

nq = data[data["symbol"] == SYMBOL].copy()
print()
print(SYMBOL, "rows:", len(nq))
if nq.empty:
    raise SystemExit("No rows for " + SYMBOL + ". Pick the right name from the symbol list above.")

# ---- Checks 1 and 2: bars per day, and the busiest minutes (a time zone test) ----
nq["day"] = nq["timestamp"].dt.date
for day, part in nq.groupby("day"):
    busiest = part.nlargest(3, "volume")
    labels = [(t.strftime("%H:%M"), int(v)) for t, v in zip(busiest["timestamp"], busiest["volume"])]
    print(day, "| rows", len(part),
          "| first", part["timestamp"].min().strftime("%H:%M"),
          "| last", part["timestamp"].max().strftime("%H:%M"),
          "| high", part["high"].max(), "| low", part["low"].min())
    print("    busiest minutes:", labels)

# ---- Check 3: run our own opening-range test on the sample week ----
bars = nq.set_index("timestamp")[["open", "high", "low", "close", "volume"]]
bars.columns = ["Open", "High", "Low", "Close", "Volume"]
if bars.index.tz is None:
    bars.index = bars.index.tz_localize("America/New_York")    # ASSUMPTION: confirm with the busiest minutes
else:
    bars.index = bars.index.tz_convert("America/New_York")

print()
for day, day_bars in bars.groupby(bars.index.date):
    window = day_bars.between_time("09:30", "09:59")
    if not window.empty:
        print(day, "opening range", window["Low"].min(), "to", window["High"].max(),
              "| bars in window:", len(window))

print()
print(run_orb(bars, stop_points=50, cost_points=1.0).to_string(index=False))