import pandas as pd


def compute_day_features(bars):
    """Measure a few things about each morning. Returns one row per day."""
    rows = []
    previous_close = None

    for day, day_bars in bars.groupby(bars.index.date):
        opening = day_bars.between_time("09:30", "09:59")
        premarket = day_bars.between_time("04:00", "09:29")
        cash_close = day_bars.between_time("15:59", "15:59")

        if not opening.empty and not premarket.empty:
            range_high = opening["High"].max()
            range_low = opening["Low"].min()
            range_size = range_high - range_low
            open_price = opening["Open"].iloc[0]
            last_close = opening["Close"].iloc[-1]

            if range_size > 0:
                range_position = (last_close - range_low) / range_size
            else:
                range_position = 0.5

            row = {
                "date": day,
                "range_size": round(range_size, 2),
                "pre_range": round(premarket["High"].max() - premarket["Low"].min(), 2),
                "range_position": round(range_position, 2),
            }

            if previous_close is not None:
                row["gap"] = round(open_price - previous_close, 2)
            else:
                row["gap"] = None

            rows.append(row)

        # Remember today's 3:59 pm close for tomorrow's gap
        if not cash_close.empty:
            previous_close = cash_close["Close"].iloc[-1]

    return pd.DataFrame(rows)