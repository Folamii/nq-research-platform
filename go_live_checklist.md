# Go-live checklist (written 2026-12-06)

No real money until ALL of these are true:

1. The frozen forward test has at least 100 trades, positive after costs,
   and still positive with the best trade removed.
2. Its worst drawdown is an amount I could lose without it changing my life.
3. At least 4 weeks of paper trading, with fills close to what the backtest assumed.
4. Hard limits exist in the code: one position at a time, a daily loss limit,
   flat by 11:00 Eastern, no overnight positions, and a kill switch.
5. First real trades use micro contracts only, and every trade is reviewed by hand
   for the first month.
6. The money is money I can afford to lose entirely.

Changing these numbers after seeing results means I am rationalizing.

## Decision by Kennedy, 2026-12-23
The paper-trading step (item 3) is removed. The new flow is:
Data -> Signal -> Risk Control -> Human Approval -> Live Execution (live.py).
live.py does not check items 1 and 3. On this date the strategy had 11 forward trades (-193 points)
and had passed 0 of the 7 gates.
