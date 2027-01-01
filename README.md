# NQ Research Platform

A Python project that tests trading rules on Nasdaq-100 futures (NQ) and runs them automatically on practice money.
The goal is to find out honestly whether a rule works, so most of the effort goes into testing, data checks and reliability.

**Built with:** Python, pandas, NumPy, yfinance, Databento, Git, Windows Task Scheduler

## What it does

- **Collects data:** downloads one-minute prices each weekday, keeps dated backups and checks for gaps and jumps
- **Tests ideas:** runs each rule on years of price history, with trading costs included
- **Runs practice bots:** three programs trade pretend money on a schedule, with limits on losses
- **Recovers from problems:** a launcher restarts a bot that crashes or freezes, and a backup price source takes over when the main one fails
- **Reports:** builds web pages showing each bot's balance, trades and price history

No broker is connected, so nothing here can place a real order.

## How ideas are tested

1. Write the rule and its pass marks down before seeing any result.
2. Test on older prices first, and keep recent years sealed.
3. Run the sealed years once. No changes and no second try.
4. Compare with random trades, to see whether luck explains the result.

## Results

| Rule | Prices | Result | Verdict |
|---|---|---|---|
| Opening-range breakout | 2016 to 2019 | -5.8% | Lost money |
| Unusual move | 2016 to 2019 | +32.1%, nearly all from 2018 | Needed more testing |
| Unusual move, second test | June 2010 to 2015 | -5.6% | Failed all 4 marks |
| Buy the weak close | June 2010 to 2019 | +65.3%, 304 trades | Passed 5 of 5 marks |
| Buy the weak close, sealed years | 2020 to October 2026 | +62.4%, 256 trades | Passed 7 of 7 marks |

Percentages are of the index price, after 1 point of cost a trade, with no borrowing.

**Limits of the best result:** without its best 5% of trades, +62.4% falls to +6.7%. Its worst losing stretch was 24.3%.
Holding NQ every night made more, with a deeper worst stretch of 46.8%. It stays on practice money.

## Example: handling a data failure

On December 30, 2026, the free source stopped sending one-minute futures prices. The bots now use the QQQ fund, which
tracks the same index, scaled to the futures price. On 33 days with both prices, the weak-close rule made the same
decision every time. The bots return to futures prices when they come back, and days that used the backup are recorded.

## Where to look first

| File | What it shows |
|---|---|
| run_bots.py | Starting, watching and restarting several programs |
| nq_prices.py | Switching to a backup data source safely |
| weak_close_bot.py | A complete practice bot |
| execution.py | An order system designed for lost messages and crashes, run only against a pretend broker |
| test_execution.py | 5,000 random sessions full of simulated failures |
| ideas.md, archive_test_plan.md | Rules and pass marks written before testing |

## Running it

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python test_execution.py
    python test_weak_close_bot.py

Seven of the ten test files need no price data. test_allday_bot.py, test_ideas.py and test_nq_bot.py need nq_1m.csv,
which isn't included. The long history tests use CME prices from Databento, also not included, and need
`pip install databento pyarrow`. The launcher can also run bots from a separate stock project that isn't part of this repository.

## How it was built

I built this with AI tools. Claude wrote much of the code, and ChatGPT and Grok reviewed parts of the design and results.

This is a research project, not financial advice.
