import os

import pandas as pd
import yfinance as yf

LOG_FILE = "lag_log.csv"

now_ny = pd.Timestamp.now(tz="America/New_York")

bars = yf.Ticker("NQ=F").history(period="1d", interval="1m")

if bars.empty:
    raise SystemExit("No bars came back. Try again in a minute.")

newest = bars.index[-1].tz_convert("America/New_York")
lag_minutes = round((now_ny - newest).total_seconds() / 60, 1)

print("Now (New York):        ", now_ny.strftime("%Y-%m-%d %H:%M:%S"))
print("Newest bar (New York): ", newest.strftime("%Y-%m-%d %H:%M:%S"))
print("Lag (minutes):         ", lag_minutes)

row = pd.DataFrame([{
    "run_time_ny": now_ny.strftime("%Y-%m-%d %H:%M:%S"),
    "newest_bar_ny": newest.strftime("%Y-%m-%d %H:%M:%S"),
    "lag_minutes": lag_minutes,
}])
if os.path.exists(LOG_FILE):
    row = pd.concat([pd.read_csv(LOG_FILE), row])
row.to_csv(LOG_FILE, index=False)
print("Added to", LOG_FILE)