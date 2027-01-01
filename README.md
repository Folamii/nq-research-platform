# NQ Research Platform

Python tools for testing trading rules on Nasdaq-100 futures (NQ) with one-minute prices, and for running
the rules on practice money. No broker is connected, so nothing here can place a real order.

Updated December 31, 2026. Results change daily; research_log.md has the full history.

## Where things stand

- About 50 trading ideas have been tested here and in a companion stock-fund project. Most failed.
- One NQ rule passed its tests: **buy the weak close**. It has clear weak spots (below) and is on practice money only.
- The original idea, a 30-minute opening-range breakout, is losing in its forward test.
- No rule here has earned real money. No rule changes and no new strategies until March 31, 2027.

## Results

| Rule | Prices tested | Result | Verdict |
|---|---|---|---|
| Buy the weak close | June 2010 to 2019 | 304 trades, +65.3% | Passed 5 of 5 marks |
| Buy the weak close, final exam | 2020 to October 2026 | 256 trades, +62.4% | Passed 7 of 7 marks |
| Unusual move (all-day rule) | June 2010 to 2015 | -5.6% | Failed all 4 marks |
| Opening-range breakout, with a 20% stop | 2016 to 2019 | -5.8% | Lost money |
| Opening-range breakout, forward test | December 7 to 29, 2026 | 14 trades, 2 wins, -323.2 points | Losing, small sample |
| 16 setups from trading videos | Mostly NQ, June 2010 to October 2026 | Most near zero before costs, losing after | None passed |

Percentages are of the index price, after 1 point of cost a trade, with no borrowing.

**Buy the weak close:** at 2:55 pm Central, if NQ is in the bottom fifth of its range for the day, buy and hold
overnight. Otherwise stay out. It never shorts.

**Its weak spots**

- Without its best 5% of trades, the 2020 to 2026 gain falls from +62.4% to +6.7%.
- Worst losing stretch: 24.3%, ending in 2022. The rule has no stop.
- Holding NQ every night made more (about +113%), with a 46.8% worst stretch.
- The same rule on four stock funds since April 2021 has a lead too small to rule out luck.

## Practice bots

Practice money only. Balances are from December 31, 2026.

| Bot | Rule | Start | Now | Status |
|---|---|---|---|---|
| nq_bot.py | Opening-range breakout | $15,000 | $14,841.50 | Turned off December 28 |
| allday_bot.py | Unusual move | $25,000 | $24,721.83 | Running, 2 trades |
| weak_close_bot.py | Buy the weak close | $100,000 | $99,012.00 | Running, 1 trade |

- The all-day rule failed its test. Its bot still runs to collect data.
- The first weak-close trade missed a daily check when prices stopped arriving, so it is left out when judging the rule.
- **Stand-in prices:** Yahoo stopped sending one-minute futures prices on December 30, 2026. nq_prices.py now uses the
  QQQ fund, scaled to the futures price, until they return. On 33 days with both, the weak-close decision was the same
  every time. standin_days.csv lists the days that used QQQ.

### Running them

    python run_bots.py            start every bot and keep them going
    python run_bots.py --status   see what is running

To stop everything, create a file named STOP in this folder. Delete it before starting again.
To turn nq_bot.py back on, delete MORNING_BOT_OFF.txt.

run_bots.py also starts the stock-fund bots if a folder named qqq-trading sits next to this one. That folder is not
part of this project's files.

## Daily routine

daily_routine.py runs at 3:30 pm Central on weekdays from Windows Task Scheduler. In order, it runs:

1. update_nq.py: adds new prices to nq_1m.csv and saves a dated backup
2. forward_test.py: runs the frozen breakout rules on mornings after 2026-12-04
3. hypothesis_tracker.py: scores the dated guesses in hypotheses.md
4. data_check.py: looks for gaps and jumps in the prices
5. gates.py: checks the breakout rule against seven pass marks
6. The three bots' safety tests, then dashboard.py

Then it makes sure the bots are on. Notes go in logs/.

**Known issue:** while Yahoo's futures prices are off, the routine stops at step 1. It still checks that the bots are on.

## Frozen forward-test rules (do not change)

30-minute opening range (9:30-9:59 Eastern), watch until 11:00 Eastern, 50-point stop, 1-point cost.
Changing these means starting a NEW test.

## Data

- **nq_1m.csv:** 47,211 one-minute bars, November 6 to December 29, 2026, from Yahoo.
- **Official CME prices, June 2010 to October 2026:** bought from Databento, used for the long tests.
- **Free Nasdaq-100 index prices, 2016 to 2019:** close to NQ, but not the futures themselves.

Price files are not tracked by Git, so the long tests can't be rerun from a fresh copy without getting the prices first.

## Main files

- **research_log.md:** every test, what came back and what it changed
- **ideas.md, archive_test_plan.md and the other plan files:** rules and pass marks
- **backtest.py:** shared functions: load_bars, run_orb, summarize
- **ideas.py:** the rules from ideas.md
- **weak_close_test.py, final_exam.py:** the two tests the weak-close rule passed
- **free_test.py:** gets CME prices from Databento (needs your own account and key) and tests the all-day rule on them
- **nq_prices.py:** one-minute prices for the bots, with the QQQ stand-in
- **execution.py, live.py:** an order system for real trading. Not connected to any broker, and tested only against a pretend one
- **go_live_checklist.md, playbook.md:** what must be true before real money
- **test_*.py:** safety tests. Run one with, for example, `python test_weak_close_bot.py`

## House rules

- Write the rule and its pass marks down before seeing any result. Run the test once. Don't tune it afterward.
- Never run a script that overwrites nq_1m.csv with a shorter download.
- Check any surprising data against a second source before trusting it.
- Small samples are anecdotes: do not trade on fewer than about 100 trades.

## Rebuilding the environment (Windows)

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

Scripts that use the CME price files also need `pip install databento pyarrow`.

This is a research project, not financial advice.
