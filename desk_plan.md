# "Trading desk" post (Joying.eth on X): what we test

Written December 24, 2026, before any result was seen. NQ, June 2010 to October 2026. Costs, "R" and "both touched counts as a loss" are as in video_plan.md.

**16 and 17. The scanner's signal,** on 15-minute and on 1-hour candles. Three candles in a row close up (each closes above its open), price crosses above its 20-candle average during those three, and at least one of them has more than twice the average volume of the 20 candles before the three. Buy at the next price. Stop: 2 average true ranges (14 candles), as in the post. The post gives no exit for winners, so: target twice the risk, or out after 5 days. Sales are the mirror image. One trade at a time.
Pass marks, all five: average above zero after costs; score at least 2.5; beats 99.7% of random entries; positive in 2021-2026 and in at least two of the three periods; still positive if costs double.

**A 2-ATR stop on our "buy the weak close" rule.** When we buy, set a stop 2 average true ranges (14 days, up to that day's check) below the price. It is watched every minute, night and day, and stays where it is until we sell. If price jumps past it, we get the worse price. After a stop we stay out until the next daily check.
It is added only if all of these hold:
1. 2010 to 2019: the total is at least 90% of the total without a stop.
2. 2010 to 2019: the worst losing stretch is at least one fifth smaller.
3. Then the same two on 2020 to October 2026.
