import os
import shutil
import sys
from datetime import date, timedelta

import pandas as pd
import yfinance as yf

FILE = "nq_1m.csv"
BACKUP_FOLDER = "backups"
DAYS_BACK = 29    # the free source only keeps about 30 days of 1-minute bars
CHUNK_DAYS = 7    # the free source limits how many days one request can cover

print("update_nq.py: starting")

# ---- 1. Download in 7-day pieces ----
ticker = yf.Ticker("NQ=F")
pieces = []
start = date.today() - timedelta(days=DAYS_BACK)

while start <= date.today():
    end = start + timedelta(days=CHUNK_DAYS)
    piece = ticker.history(start=str(start), end=str(end), interval="1m")
    if not piece.empty:
        pieces.append(piece)
    start = end

if len(pieces) == 0:
    sys.exit("No data came back from the download. Your file was not changed.")

new_data = pd.concat(pieces)
new_data.index = new_data.index.tz_convert("UTC")

# ---- 2. Load what we already have ----
if not os.path.exists(FILE):
    sys.exit("Could not find nq_1m.csv here. Nothing was changed.")

old_data = pd.read_csv(FILE, index_col=0)
old_data.index = pd.to_datetime(old_data.index, utc=True)
rows_before = len(old_data)

# ---- 3. Back up the current file before touching it ----
os.makedirs(BACKUP_FOLDER, exist_ok=True)
backup_path = os.path.join(BACKUP_FOLDER, f"nq_1m_{date.today()}.csv")
shutil.copy(FILE, backup_path)

# ---- 4. Merge: stack old and new, drop repeated minutes, sort by time ----
combined = pd.concat([old_data, new_data])
combined = combined[~combined.index.duplicated(keep="last")]
combined = combined.sort_index()

# ---- 5. Safety check ----
if len(combined) < rows_before:
    sys.exit("The merged file is smaller than the old one. Nothing was saved.")

combined.to_csv(FILE)

# ---- 6. Report ----
ny_index = combined.index.tz_convert("America/New_York")
days_in_file = len(set(ny_index.date))

print("Rows before:", rows_before)
print("Rows now:", len(combined))
print("New rows added:", len(combined) - rows_before)
print("Trading days in file:", days_in_file)
print("First bar:", ny_index[0])
print("Last bar:", ny_index[-1])
print("Backup saved to:", backup_path)