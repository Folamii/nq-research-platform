# NQ bot playbook (written 2026-12-23)

**Mandate:** one opening-range breakout trade per morning on micro NQ (MNQ),
never risking more than 1% of the account.

## What the bot does each weekday (Central time)
1. 8:55 am: starts and announces MODE: PAPER.
2. 8:30-8:59 prices set the opening range.
3. 9:00-10:00: buys the first break above the range, or shorts the first break below it.
4. Sets a stop 50 points away and never moves it.
5. Closes the trade at 10:00 am at the latest. One trade a day, nothing overnight.

Free prices arrive about 11 minutes late, so everything shows up on screen about 11 minutes late.

## Safety limits (in the code)
| Limit | Setting |
|---|---|
| Risk per trade | 1% of the account |
| Daily loss | no new trades after -3% |
| Kill switch | everything stops at 15% below the account's high |
| Size | 1 micro contract |
| Old signals | skipped if more than 20 minutes old |
| Missing data | no trade if opening bars are missing |
| Emergency stop | a file named STOP in this folder |

A 50-point stop risks $100 per micro contract plus fees, so the 1% limit needs an account of at
least about $10,150. The practice account starts at $15,000.

## The 7 gates (python gates.py)
Claude recommends passing every gate before using real money. live.py shows the score but doesn't enforce it.
1. Reason: who loses when this wins? **To write:** ______
2. Still profitable with costs doubled
3. Profitable on unseen mornings (after 2026-12-04)
4. Nearby settings also work
5. Bad luck alone stays inside the 15% limit
6. Beats random entries and simply buying
7. At least 100 unseen trades

First result, 2026-12-23: **0 of 7 passed.**

## Adjusted from the TikTok checklist
- 100 trades needed, not 30. This keeps go_live_checklist.md, which was written before the results.
- CPI (7:30 am Central) and Fed decisions (1:00 pm Central) fall outside the trading hour,
  so there is no news filter. A filter would also change the frozen rules.
- Yearly walk-forward testing and trend filters wait for the multi-year archive. Six weeks is too short.
- Crypto rules (funding, liquidations, exchange keys) don't apply.
- No nightly search through 50 variations. On this little data it would find luck, not an edge.

## Known weakness in the older backtest
backtest.py doesn't check whether the stop was hit in the same minute as the entry. The bot assumes
the worst in that case. forward_test.py stays unchanged because its rules are frozen; use the
bot's numbers to judge profitability.

## Order system (execution.py, built 2026-12-23; ChatGPT reviewed the design, not the finished code)
Not connected to a broker and not used by nq_bot.py yet. It exists so that a broker's paper account
can be added later.
- Both breakout orders wait at the broker from 9:00 am Central, so the breakout price is real.
- The stop goes in right after the fill. If it isn't confirmed, the trade is closed and the bot halts.
- To finish: cancel the stop, confirm it is gone, then close. The other order could reverse the trade.
- After a crash or lost connection, the broker's records decide what is true.
- It never touches a position it didn't open. It stops and asks for Kennedy.
- A halt stays on until Kennedy clears it.
Tested on 20,000 pretend sessions full of failures: all ended with no position and no orders left.
Worst case while online: 24 seconds without a stop. Limits: one contract, and a pretend broker only.

Still needed: a broker paper account, its adapter, live prices, and the correct contract month.

**Fill warning:** entering at the next minute's open instead of the breakout price changes the 29-trade
total from +8 to +603 points. A result that swings this much on one assumption is mostly noise.
Do not switch to the better-looking version; it would be a new test with a new start date.

## Live pipeline (live.py, 2026-12-23)
Kennedy removed the paper-trading step. Flow: Data -> Signal -> Risk Control -> Human Approval -> Live Execution.
- Kennedy fills in risk_limits.json: largest loss per trade, per day and in total. Blank means no trading.
- One micro contract, one trade a day, prices no older than 5 seconds, no chasing.
- Each morning just after 9:00 am Central, Kennedy types the approval shown on screen. No answer means no trade.
- The stop limits a normal loss to about $101.50. A fast market can make it bigger.
- Not connected to any broker. Kennedy opens the account, enters the keys and gives every approval.
- Claude's advice on this date: don't use it with real money yet. The strategy passed 0 of 7 gates.

## Rules for changing anything
- One change at a time, under a new strategy name and a new start date.
- Never pick the best row from the "nearby settings" gate.
- Killed ideas are written down with the gate they failed.
- Going live needs a broker with real-time data, filled-in limits, and Kennedy's approval each morning.
