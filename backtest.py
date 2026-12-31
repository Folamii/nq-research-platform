import pandas as pd

POINT_VALUE = 20
COMPLETENESS = 0.95    # a window needs at least this share of its one-minute bars


def load_bars(path="nq_1m.csv"):
    """Read the saved 1-minute bars and convert timestamps to New York time."""
    bars = pd.read_csv(path, index_col=0)
    bars.index = pd.to_datetime(bars.index, utc=True).tz_convert("America/New_York")
    return bars


def load_event_dates(path="events.csv"):
    """Read the list of event days. Returns a set of dates (empty if no file)."""
    try:
        events = pd.read_csv(path)
    except FileNotFoundError:
        return set()
    return set(pd.to_datetime(events["date"]).dt.date)


def minutes_in_window(start, end):
    """How many one-minute bars a full window holds (both ends included)."""
    start_hour, start_minute = start.split(":")
    end_hour, end_minute = end.split(":")
    start_total = int(start_hour) * 60 + int(start_minute)
    end_total = int(end_hour) * 60 + int(end_minute)
    return end_total - start_total + 1


def run_orb(bars, stop_points=50, cost_points=1.0,
            range_start="09:30", range_end="09:59",
            watch_start="10:00", watch_end="11:00",
            require_complete=True, stop_range_fraction=None):
    """Test the opening range breakout on every day. Returns one row per day."""
    # A stop of None means "no stop": we use a distance too big to ever hit.
    if stop_points is None:
        base_stop = 1000000
    else:
        base_stop = stop_points

    # How many bars each window must have to count as complete
    needed_open = round(minutes_in_window(range_start, range_end) * COMPLETENESS)
    needed_watch = round(minutes_in_window(watch_start, watch_end) * COMPLETENESS)

    results = []

    for day, day_bars in bars.groupby(bars.index.date):
        opening = day_bars.between_time(range_start, range_end)
        watch = day_bars.between_time(watch_start, watch_end)

        if opening.empty and watch.empty:
            continue    # no session in these windows (weekend or holiday)

        # Label mornings with too few bars instead of trading on partial data
        too_few = len(opening) < needed_open or len(watch) < needed_watch
        if require_complete and too_few:
            results.append({
                "date": day,
                "side": "incomplete",
                "entry_time_CT": "",
                "exit": "",
                "points": 0.0,
            })
            continue

        if opening.empty or watch.empty:
            continue

        range_high = opening["High"].max()
        range_low = opening["Low"].min()

        # A stop sized as a share of this morning's opening range, if requested
        if stop_range_fraction is not None:
            stop_distance = stop_range_fraction * (range_high - range_low)
        else:
            stop_distance = base_stop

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