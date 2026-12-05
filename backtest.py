import pandas as pd

POINT_VALUE = 20


def load_bars(path="nq_1m.csv"):
    """Read the saved 1-minute bars and convert timestamps to New York time."""
    bars = pd.read_csv(path, index_col=0)
    bars.index = pd.to_datetime(bars.index, utc=True).tz_convert("America/New_York")
    return bars


def run_orb(bars, stop_points=50, cost_points=1.0,
            range_start="09:30", range_end="09:59",
            watch_start="10:00", watch_end="11:00"):
    """Test the opening range breakout on every day. Returns one row per day."""
    # A stop of None means "no stop": we use a distance too big to ever hit.
    if stop_points is None:
        stop_distance = 1000000
    else:
        stop_distance = stop_points

    results = []

    for day, day_bars in bars.groupby(bars.index.date):
        opening = day_bars.between_time(range_start, range_end)
        watch = day_bars.between_time(watch_start, watch_end)

        if opening.empty or watch.empty:
            continue

        range_high = opening["High"].max()
        range_low = opening["Low"].min()

        # Find the first breakout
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

        # Manage the trade: stop loss or exit at the end of the watch period
        points = 0.0
        exit_reason = ""

        if side in ("long", "short"):
            later = watch[watch.index > entry_time]
            exit_price = watch["Close"].iloc[-1]
            exit_reason = "time"

            for time, bar in later.iterrows():
                if side == "long" and bar["Low"] <= entry_price - stop_distance:
                    exit_price = entry_price - stop_distance
                    exit_reason = "stop"
                    break
                if side == "short" and bar["High"] >= entry_price + stop_distance:
                    exit_price = entry_price + stop_distance
                    exit_reason = "stop"
                    break

            if side == "long":
                points = exit_price - entry_price
            else:
                points = entry_price - exit_price

            points = points - cost_points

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

    return pd.DataFrame(results)


def summarize(trades_table):
    """Turn the day-by-day table into a dictionary of statistics."""
    trades = trades_table[trades_table["side"].isin(["long", "short"])]
    count = len(trades)

    if count == 0:
        return {"trades": 0, "win_rate": 0, "avg_win": 0, "avg_loss": 0,
                "total_points": 0, "total_ex_best": 0, "worst_streak": 0}

    winners = trades[trades["points"] > 0]
    losers = trades[trades["points"] <= 0]

    streak = 0
    worst_streak = 0
    for p in trades["points"]:
        if p <= 0:
            streak = streak + 1
            if streak > worst_streak:
                worst_streak = streak
        else:
            streak = 0

    total = trades["points"].sum()

    return {
        "trades": count,
        "win_rate": round(len(winners) / count * 100, 1),
        "avg_win": round(winners["points"].mean(), 1) if len(winners) > 0 else 0,
        "avg_loss": round(losers["points"].mean(), 1) if len(losers) > 0 else 0,
        "total_points": round(total, 1),
        "total_ex_best": round(total - trades["points"].max(), 1),
        "worst_streak": worst_streak,
    }