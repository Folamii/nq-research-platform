import base64
import html
import io
import os
from datetime import date, datetime

import matplotlib
matplotlib.use("Agg")   # draw into memory instead of opening windows
import matplotlib.pyplot as plt
import pandas as pd

from backtest import load_bars, run_orb, summarize

# ---- The frozen rules: these must match forward_test.py exactly ----
STOP_POINTS = 50
COST_POINTS = 1.0
RANGE_START = "09:30"
RANGE_END = "09:59"
WATCH_START = "10:00"
WATCH_END = "11:00"
FREEZE_AFTER = date(2026, 12, 4)
POINT_VALUE = 20
TRADES_NEEDED = 100        # from go_live_checklist.md
OUTPUT_FILE = "dashboard.html"

RULES_TEXT = (f"stop {STOP_POINTS}, cost {COST_POINTS}, "
              f"range {RANGE_START}-{RANGE_END}, watch {WATCH_START}-{WATCH_END}, "
              f"after {FREEZE_AFTER}")

CSS = """
body { font-family: 'Segoe UI', Arial, sans-serif; margin: 0; background: #f4f5f7; color: #1d1f23; }
header { background: #1d1f23; color: white; padding: 18px 28px; }
header h1 { margin: 0 0 4px 0; font-size: 22px; }
header p { margin: 0; color: #b9bdc6; font-size: 13px; }
main { max-width: 980px; margin: 0 auto; padding: 18px; }
section { background: white; border-radius: 10px; padding: 16px 20px; margin-bottom: 18px;
          box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
h2 { margin-top: 0; font-size: 17px; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px; margin: 12px 0; }
.card { flex: 1 1 130px; background: #f4f5f7; border-radius: 8px; padding: 10px 12px; }
.label { font-size: 12px; color: #6b7280; }
.value { font-size: 20px; font-weight: 600; margin-top: 2px; }
.muted { color: #6b7280; font-size: 13px; }
.warn { color: #b42318; font-weight: 600; }
.ok { color: #067647; }
.bar { background: #e5e7eb; border-radius: 6px; height: 12px; overflow: hidden; }
.bar div { background: #2563eb; height: 12px; }
table { border-collapse: collapse; font-size: 13px; margin: 10px 0; }
th, td { padding: 4px 10px; text-align: right; border-bottom: 1px solid #e5e7eb; }
img { max-width: 100%; }
pre { white-space: pre-wrap; font-size: 12px; background: #f4f5f7; padding: 10px; border-radius: 8px; }
"""


def card(label, value):
    return f"<div class='card'><div class='label'>{label}</div><div class='value'>{value}</div></div>"


def money(amount):
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.0f}"


def equity_chart(points, title):
    """Draw cumulative points as a chart and return it as an <img> tag."""
    if len(points) == 0:
        return "<p class='muted'>No trades yet.</p>"
    cumulative = pd.Series(points).cumsum()
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(range(1, len(cumulative) + 1), cumulative.values, marker="o", color="black")
    ax.axhline(0, color="gray", linewidth=0.8)
    ax.set_title(title)
    ax.set_xlabel("Trade number")
    ax.set_ylabel("Cumulative points")
    fig.tight_layout()
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=100)
    plt.close(fig)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"<img src='data:image/png;base64,{encoded}' alt='equity chart'>"


# ---- Run the frozen rules on all data ----
bars = load_bars("nq_1m.csv")
table = run_orb(bars, stop_points=STOP_POINTS, cost_points=COST_POINTS,
                range_start=RANGE_START, range_end=RANGE_END,
                watch_start=WATCH_START, watch_end=WATCH_END)

forward = table[table["date"] > FREEZE_AFTER]
history = table[table["date"] <= FREEZE_AFTER]
forward_stats = summarize(forward)
history_stats = summarize(history)

# ---- Check that the rules still match the forward log ----
lock_class = "ok"
lock_message = "Rules match the forward log."
if os.path.exists("forward_log.csv"):
    log = pd.read_csv("forward_log.csv")
    if log["rules"].iloc[-1] != RULES_TEXT:
        lock_class = "warn"
        lock_message = "WARNING: these rules differ from the last forward-log entry."
else:
    lock_message = "No forward log yet."

# ---- Data health ----
last_bar = bars.index[-1]
days_old = (date.today() - last_bar.date()).days
file_time = datetime.fromtimestamp(os.path.getmtime("nq_1m.csv")).strftime("%Y-%m-%d %H:%M")
incomplete = int((table["side"] == "incomplete").sum())

health_note = "<p class='ok'>Data looks current.</p>"
if days_old > 4:
    health_note = "<p class='warn'>WARNING: the newest bar is more than 4 days old. Check update_nq.py.</p>"

# ---- Build the pieces of the page ----
n_forward = forward_stats["trades"]
progress = min(100, n_forward / TRADES_NEEDED * 100)

forward_cards = "".join([
    card("Mornings counted", len(forward)),
    card("Trades", n_forward),
    card("Win rate", f"{forward_stats['win_rate']}%"),
    card("Total points", forward_stats["total_points"]),
    card("Dollars (1 NQ)", money(forward_stats["total_points"] * POINT_VALUE)),
    card("Worst losing streak", forward_stats["worst_streak"]),
])

if len(forward) > 0:
    forward_table = forward[["date", "side", "entry_time_CT", "exit", "points"]].to_html(
        index=False, border=0)
else:
    forward_table = (f"<p class='muted'>No forward mornings yet. The first one is the first "
                     f"complete trading morning after {FREEZE_AFTER}.</p>")

forward_points = forward[forward["side"].isin(["long", "short"])]["points"].tolist()
history_points = history[history["side"].isin(["long", "short"])]["points"].tolist()

health_cards = "".join([
    card("Data runs through", str(last_bar.date())),
    card("Data file updated", file_time),
    card("Days since last bar", days_old),
    card("Incomplete mornings", incomplete),
])

history_cards = "".join([
    card("Trades", history_stats["trades"]),
    card("Win rate", f"{history_stats['win_rate']}%"),
    card("Total points", history_stats["total_points"]),
    card("Worst losing streak", history_stats["worst_streak"]),
])

hypotheses = ""
if os.path.exists("hypotheses.md"):
    with open("hypotheses.md", encoding="utf-8") as f:
        hypotheses = html.escape(f.read())

generated = datetime.now().strftime("%Y-%m-%d %H:%M")

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="600">
<title>NQ Research Dashboard</title>
<style>{CSS}</style>
</head>
<body>
<header>
  <h1>NQ Research Dashboard</h1>
  <p>Generated {generated}. Research only: nothing here places orders.</p>
</header>
<main>

<section>
  <h2>Forward test (the evidence that counts)</h2>
  <p class="muted">Frozen rules: {RULES_TEXT}</p>
  <p class="{lock_class}">{lock_message}</p>
  <div class="cards">{forward_cards}</div>
  <p class="muted">Progress toward the {TRADES_NEEDED} forward trades in your go-live checklist: {n_forward} of {TRADES_NEEDED}</p>
  <div class="bar"><div style="width: {progress}%"></div></div>
  {forward_table}
  {equity_chart(forward_points, "Forward test: cumulative points")}
</section>

<section>
  <h2>Data health</h2>
  <div class="cards">{health_cards}</div>
  {health_note}
</section>

<section>
  <h2>Historical sample (used to design the rules, so it proves nothing)</h2>
  <div class="cards">{history_cards}</div>
  {equity_chart(history_points, "Historical sample: cumulative points")}
</section>

<section>
  <h2>Hypotheses (tested only on mornings after the date written)</h2>
  <pre>{hypotheses}</pre>
</section>

</main>
</body>
</html>
"""

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(page)

print("Dashboard written to", os.path.abspath(OUTPUT_FILE))