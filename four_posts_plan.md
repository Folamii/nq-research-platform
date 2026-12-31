# Four X posts: rules and pass marks

Written December 24, 2026, 9:15 am, before any result was seen. Posts by Davidd Tech ("7 best indicators", "60,845 backtests", "zero trading skill") and Khairallah AL-Awady ("24/7 autonomous trader").
Prices: daily fund prices from Yahoo to December 23, 2026, judged from 2009 on; NQ one-minute prices from June 2010 to October 2026, made into one-hour candles, all hours.
Every trade is made at the open of the candle AFTER the signal, as the posts say. If a candle touches both stop and target, the stop counts. A gap past the stop fills at the open.
Costs: funds 0.05% a round trip (pairs 0.10%), NQ 1 point. When the NQ contract changes, any trade is closed at the last price of the old contract.

**22. Davidd's full stack.** McGinley Dynamic 14 (buy side: close above it and it is rising; sell side: the reverse), ADX 14 over 25, Supertrend 10 and 3 agrees, RSI 14 on the right side of 50, Bollinger band width (20, 2) above its own 20-candle average. All must be true. Stop 1.5 times ATR 14 from the entry. Exit after a close below the lowest low of the 20 candles before (above the highest high for shorts).
- 22a: daily, long only: QQQ, SPY, IWM, DIA, EFA, EEM, TLT, GLD.
- 22b: NQ, one-hour candles, long and short.

**23. The Quant example.** NQ, one-hour candles, long only. EMA 20 crosses above EMA 50 and that candle's volume is over 1.5 times the average of the 20 candles before. Stop 2 times ATR 14. Out after EMA 20 crosses back below EMA 50, or at 3 times the risk.

**24. Pairs.** SPY-QQQ, SPY-IWM, SPY-DIA, daily. Log price ratio, distance from its 20-day average in 20-day standard deviations. When it passes 2.2, buy the cheap side and short the dear side in equal dollars. Out when it is back at the average, or after 5 days. (The post gives 2.2 and "4 hours to 5 days"; the 20 days is my choice.)

**25. Volatility breakout.** The eight funds, daily, long only. Yesterday's 5-day volatility was in the lowest 15% of its last 30 values, and today closes above the highest high of the 5 days before, on more volume than its 20-day average. Out after 5 days. (The post gives the 15% and 30 days; the rest is my choice.)

**Marks, all five needed:** average trade above zero after costs; score (t) at least 2.5, counting each month once for the funds; beats 99.7% of random entries (same market, side and holding time; for NQ the same stop distance is not copied, only the time held); positive in both 2009-2017 and 2018-2026; still positive when costs double.
Also shown, not marks: the posts' own gates (100 trades, profit factor over 1.1, worst drop under 20%, t over 3).

**Not tested, and why:** the carry sleeve needs crypto funding prices, the catalyst sleeve needs earnings data, and the AI "regime radar" can't be tested fairly on the past, because the AI already knows what happened.
