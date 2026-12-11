import glob
import os

import pandas as pd


def load_archive_bars(path, symbol="NQ"):
    """Read vendor 1-minute files (one file, or a folder of daily files) into our format.

    Returns a table indexed by Eastern-time timestamps with Open, High, Low, Close, Volume.
    """
    if os.path.isdir(path):
        files = sorted(glob.glob(os.path.join(path, "**", "*.parquet"), recursive=True))
        files += sorted(glob.glob(os.path.join(path, "**", "*.csv"), recursive=True))
    else:
        files = [path]

    if len(files) == 0:
        raise FileNotFoundError("No .parquet or .csv files found in " + path)

    pieces = []
    for file_name in files:
        if file_name.endswith(".parquet"):
            table = pd.read_parquet(file_name)
        else:
            table = pd.read_csv(file_name)
        if "symbol" in table.columns:
            table = table[table["symbol"] == symbol]
        pieces.append(table)

    data = pd.concat(pieces, ignore_index=True)
    data["timestamp"] = pd.to_datetime(data["timestamp"])
    data = data.drop_duplicates(subset="timestamp").sort_values("timestamp")

    bars = data.set_index("timestamp")[["open", "high", "low", "close", "volume"]]
    bars.columns = ["Open", "High", "Low", "Close", "Volume"]

    if bars.index.tz is None:
        # The sample's timestamps proved to be Eastern: see the busiest-minute check.
        bars.index = bars.index.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
    else:
        bars.index = bars.index.tz_convert("America/New_York")

    bars = bars[bars.index.notna()]
    return bars