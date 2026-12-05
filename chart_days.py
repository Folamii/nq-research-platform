import os

import matplotlib
matplotlib.use("Agg")   # save charts as image files instead of opening windows
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

# ---- Settings (Eastern time, as the data is stamped) ----
RANGE_START = "09:30"
RANGE_END = "09:59"
WATCH_START = "10:00"
WATCH_END = "11:00"
SHOW_START = "09:00"    # chart starts at 8:00 Central
SHOW_END = "12:00"      # chart ends at 11:00 Central
OUT_FOLDER = "charts"

os.makedirs(OUT_FOLDER, exist_ok=True)

bars = pd.read_csv("nq_1m.csv", index_col=0)
bars.index = pd.to_datetime(bars.index, utc=True).tz_convert("America/New_York")

for day, day_bars in bars.groupby(bars.index.date):
    opening = day_bars.between_time(RANGE_START, RANGE_END)
    watch = day_bars.between_time(WATCH_START, WATCH_END)
    shown = day_bars.between_time(SHOW_START, SHOW_END)

    if opening.empty or watch.empty or shown.empty:
        continue

    range_high = opening["High"].max()
    range_low = opening["Low"].min()

    # Find the first breakout (same idea as our backtest)
    breakout_time = None
    breakout_level = None
    for time, bar in watch.iterrows():
        if bar["High"] > range_high:
            breakout_time = time
            breakout_level = range_high
            break
        if bar["Low"] < range_low:
            breakout_time = time
            breakout_level = range_low
            break

    # Show everything on the Central clock
    chicago = shown.index.tz_convert("America/Chicago")

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(chicago, shown["Close"], color="black", linewidth=1, label="Close")
    ax.axhline(range_high, color="green", linestyle="--", label="Range high")
    ax.axhline(range_low, color="red", linestyle="--", label="Range low")
    ax.axvspan(
        opening.index[0].tz_convert("America/Chicago"),
        opening.index[-1].tz_convert("America/Chicago"),
        color="gray",
        alpha=0.2,
        label="Opening range",
    )
    if breakout_time is not None:
        ax.plot(
            breakout_time.tz_convert("America/Chicago"),
            breakout_level,
            "o",
            color="blue",
            markersize=9,
            label="First breakout",
        )

    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=chicago.tz))
    ax.set_title(f"NQ {day}  (times are Central)")
    ax.set_ylabel("Price")
    ax.legend(loc="best")
    fig.tight_layout()

    file_name = os.path.join(OUT_FOLDER, f"{day}.png")
    fig.savefig(file_name, dpi=110)
    plt.close(fig)
    print("Saved", file_name)