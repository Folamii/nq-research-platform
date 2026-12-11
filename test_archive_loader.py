from archive import load_archive_bars
from backtest import run_orb, summarize

bars = load_archive_bars("archive_sample/intraday_sample/by_date/futures_1min", symbol="NQ")

print("Bars:", len(bars))
print("First:", bars.index[0])
print("Last: ", bars.index[-1])
print()

table = run_orb(bars, stop_points=50, cost_points=1.0)
print(table.to_string(index=False))
print()
print(summarize(table))