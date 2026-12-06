# NQ Research Platform

Python tools for researching an opening-range breakout idea on NQ futures,
using 1-minute bars. Research only: nothing here places orders.

## Daily routine (after 3:00 pm Central, once the morning is complete)

1. python update_nq.py       adds the new day to nq_1m.csv and makes a dated backup
2. python forward_test.py    runs the frozen rules on mornings after 2026-12-04
3. python data_check.py      checks the new day's data for gaps and jumps

## Frozen forward-test rules (do not change)

30-minute opening range (9:30-9:59 Eastern), watch until 11:00 Eastern,
50-point stop, 1-point cost. Changing these means starting a NEW test.

## Main files

- backtest.py       reusable functions: load_bars, run_orb, summarize
- features.py       day features: range size, premarket range, gap, range position
- compare_stops.py  tests several stop sizes
- split_test.py     build period vs check period
- equity_report.py  equity curve, drawdown, and run_log.csv
- event_report.py   results with and without days listed in events.csv
- hypotheses.md     dated guesses, tested only on mornings after the date written

## House rules

- Never run a script that overwrites nq_1m.csv with a shorter download.
- Data files are not tracked by Git; backups/ holds dated copies.
- Check any surprising data against a second source before trusting it.
- Small samples are anecdotes: do not trade on fewer than about 100 trades.

## Rebuilding the environment

python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt