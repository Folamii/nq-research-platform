import os

import pandas as pd
import yfinance as yf

# ---- The frozen rules (same as forward_test.py) ----
STOP_POINTS = 50
RANGE_START = "09:30"
RANGE_END = "09:59"
WATCH_END = "11:00"
NEEDED_BARS = 28           # a full 30-minute window has 30 bars; allow 2 missing
POINT_VALUE_NQ = 20
POINT_VALUE_MNQ = 2

os.makedirs("alerts", exist_ok=True)

now_ny = pd.Timestamp.now(tz="America/New_York")
today = now_ny.date()

bars = yf.Ticker("NQ=F").history(period="2d", interval="1m")
if bars.empty:
    raise SystemExit("No bars came back. Try again in a minute.")
bars.index = bars.index.tz_convert("America/New_York")

newest = bars.index[-1]
minutes_behind = round((now_ny - newest).total_seconds() / 60, 1)

todays_bars = bars[bars.index.date == today]
window = todays_bars.between_time(RANGE_START, RANGE_END)
last_needed = pd.Timestamp(f"{today} {RANGE_END}", tz="America/New_York")

if now_ny.time() < pd.Timestamp("10:00").time():
    lines = ["Too early: the opening range finishes at 10:00 Eastern (9:00 Central)."]
elif len(window) < NEEDED_BARS:
    lines = [f"Not enough bars ({len(window)} of 30). Data may be delayed or missing.",
             "Do not use any levels from this run."]
elif newest < last_needed:
    lines = [f"The range is not final: the newest bar is {newest:%H:%M} Eastern.",
             "Wait a minute or two and run again."]
else:
    range_high = window["High"].max()
    range_low = window["Low"].min()
    lines = [
        f"NQ opening range alert for {today}",
        f"Generated {now_ny:%H:%M} Eastern; newest bar is {minutes_behind} minutes old",
        "",
        f"Range high: {range_high:.2f}",
        f"Range low:  {range_low:.2f}",
        f"Range size: {range_high - range_low:.1f} points",
        "",
        "Frozen rule (it is only reported here, not recommended):",
        f"  Long if price trades above {range_high:.2f}; short if below {range_low:.2f}.",
        f"  First break only. Stop {STOP_POINTS} points from that level.",
        f"  Flat by {WATCH_END} Eastern (10:00 Central). At most one trade.",
        f"  Risk if stopped: about ${STOP_POINTS * POINT_VALUE_NQ:,} per NQ or "
        f"${STOP_POINTS * POINT_VALUE_MNQ:,} per MNQ, plus costs.",
    ]
    if minutes_behind > 5:
        lines.append(f"WARNING: data is {minutes_behind} minutes behind; do not rely on this.")

text = "\n".join(lines)
print(text)

with open(os.path.join("alerts", f"alert_{today}.txt"), "w", encoding="utf-8") as f:
    f.write(text + "\n")