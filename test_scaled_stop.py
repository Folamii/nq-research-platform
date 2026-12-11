from archive import load_archive_bars
from backtest import run_orb

bars = load_archive_bars("archive_sample/intraday_sample/by_date/futures_1min", symbol="NQ")

fixed = run_orb(bars, stop_points=50, cost_points=1.0)
scaled = run_orb(bars, stop_points=None, cost_points=1.0, stop_range_fraction=0.2)

print("Fixed 50-point stop:")
print(fixed.to_string(index=False))
print()
print("Stop = 20% of the opening range:")
print(scaled.to_string(index=False))