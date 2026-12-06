import pandas as pd

from backtest import load_bars

bars = load_bars("nq_1m.csv")


def show(day, start, end):
    """Print the bars on one day between two times (Eastern)."""
    day_bars = bars[bars.index.date == pd.Timestamp(day).date()]
    print(day, start, "to", end)
    print(day_bars.between_time(start, end)[["Open", "High", "Low", "Close", "Volume"]])
    print()


show("2026-11-20", "15:55", "15:59")
show("2026-11-23", "09:28", "09:32")
show("2026-11-23", "08:53", "08:58")