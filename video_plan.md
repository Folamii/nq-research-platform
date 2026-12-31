# Strategies from two YouTube videos: rules and pass marks

Written December 23, 2026, before any result was seen. The rules will not be changed after the results.

## Video 1: Fit Mom Trader, levels on NQ futures
Tested on the official 1-minute NQ prices we already have, June 2010 to October 2026. Times are New York.

**The range** is the high and low of the first hour. The middle is halfway between them. Decisions use finished 5-minute candles, and a trade starts at the next minute's opening price.

1. **Failed breakout, New York.** Range 9:30-10:30. Price goes outside the range, then a candle closes back inside within 30 minutes. Trade back toward the middle. Stop: just past the farthest point outside. Target: the middle.
2. **Trend continuation, New York.** The hour closed above its open and in the top half of its range (or the reverse). Price returns to the middle, with the average price since 9:30 (VWAP) within 15% of the range from the middle, and a candle touches the middle and closes back on the trend's side. Trade with the trend. Stop: just past the lowest point (highest for a short) of the last 3 candles. Target: the edge of the range.
3. **Failed breakout, Tokyo.** Setup 1 on the 6:00-8:00 pm range, traded 8:00 pm to midnight.
4. **Trend continuation, Tokyo.** Setup 2 on that range, with VWAP from 6:00 pm.

One trade per setup per session. New York entries stop at 3:00 pm and everything closes by 3:55 pm. Tokyo trades close by 2:00 am. If one minute touches both stop and target, it counts as a loss. Cost: 1 NQ point per round trip. Every trade risks the same dollar amount, as in the video, so results are in "R": 1 R is the amount risked.

**Not tested, because the video leaves them to judgment:** supply and demand zones, volume profile levels, "aggressive" candles, news days, and gold (we have no gold prices).

### Pass marks. A setup must meet all five
1. Average result after costs is above zero.
2. Score (t) of at least 2.5.
3. Beats 98.75% of random entries with the same days, directions, stops and targets. The bar is higher than our usual 95% because four setups are tested at once.
4. Positive in 2021-2026 and in at least two of the three periods 2010-2015, 2016-2020, 2021-2026.
5. Still positive if costs double.

## Video 2: Ross Cameron, first pullback on hot stocks
A 55-minute beginners' class. It gives no exact numbers, so these are our reading of it. Prices: Alpaca's free history, 2016 on.

- **Stocks:** each day, the 5 biggest risers at the open: up at least 10% from yesterday's close, price $2 to $50, at least $1 million a day traded on average, and unusually busy (first 5 minutes at least 5% of a normal day's volume).
- **Entry:** between 9:35 and 11:30, on 1-minute candles. At least 3 candles in a row with rising highs and a rise of at least 2%, then a pause of 1 to 5 candles that gives back no more than half. Buy when price passes the high of the rise. Only the first two pullbacks per stock per day.
- **Exit:** stop at the low of the pause. Target twice the risk. Out by noon.
- **Costs:** 0.25% to get in and 0.25% to get out. Small fast stocks are expensive to trade. No short selling.

### Pass marks. All five
1. Average result after costs is above zero.
2. Score (t) of at least 2.5, counting each day once.
3. Beats 95% of random entries in the same stocks on the same mornings.
4. Positive in 2021-2026 and in 2016-2020.
5. Still positive if costs double.

**A pass means a practice bot, not real money.**
