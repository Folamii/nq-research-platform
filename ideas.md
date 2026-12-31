# Backup ideas (written 2026-12-23, before buying the archive or seeing any results)

Tested by ideas.py on 2008 to 2019 only. Times are Central.
Same rules for all five: one NQ contract's prices, 1 point of cost per trade, strict fills, flat by 3:00 pm.

## 1. Last half hour
- **Rule:** if NQ is up from yesterday's 3:00 pm close to 9:00 am, buy at 2:30 pm. If down, short. Out at 3:00 pm.
- **Emergency stop:** 1% away.
- **Who loses:** funds and dealers that must trade in the day's direction before the close, at any price.
- **Evidence:** the strongest here. Published for the S&P 500 (1993-2013) and over 60 futures (1974-2020).
- **Why it could fail:** half an hour is short, so costs matter, and the effect is widely known.

## 2. Unusual move
- **Rule:** every half hour from 9:00 am, compare the move since the open with the average move at that
  time over the last 14 days. Bigger than normal: join it. No longer unusual: leave. Out at 3:00 pm.
- **Stop:** 0.25% away, about 70 points today. (Changed from 1% later the same day, before any archive
  results, so the practice bot can keep its 1% risk limit.) allday_bot.py trades this exact rule.
- **Who loses:** people betting that a strong day will turn around.
- **Evidence:** based on a published S&P 500 strategy (2007-2024). This is a simpler version of it.
- **Why it could fail:** some of its authors work at trading firms, and choppy days cost money.

## 3. Follow the gap
- **Rule:** if NQ opens 0.5% or more away from yesterday's close, trade that direction at 8:31 am.
  Stop halfway back to yesterday's close. Out at 10:00 am.
- **Who loses:** people who automatically bet that gaps get filled.
- **Evidence:** mixed. One study of US indexes (1928-2018) found prices tend to follow the gap.
- **Why it could fail:** other studies find that opening moves reverse.

## 4. Failed breakout
- **Rule:** after 9:00 am, price breaks the 8:30-8:59 range, then a minute closes back inside by 9:45.
  Trade back toward the other side of the range. Stop at the furthest point of the failed break. Out by 10:30 am.
- **Who loses:** breakout traders, including the current bot.
- **Evidence:** the weakest. No study behind it. It was partly suggested by the current rule losing money,
  so it needs the most caution.
- **Why it could fail:** strong days break out more than once and run over it.

## 5. Unusual move, wide stop
- **Rule:** exactly idea 2, but with a 1% stop.
- **Why it's here:** added 2026-12-23, before any archive results. Grok reviewed idea 2 and said a 0.25%
  stop is too tight for NQ. Testing both lets the data decide.
- **Why it could fail:** losses are four times bigger when it's wrong, about $560 on one micro contract today.

## Left out on purpose
The popular 5-minute opening breakout. A 2015-2026 retest on five indexes, NQ included, found it made
about nothing after costs, and a separate NQ test failed on new data.

**Overnight trading (looked into 2026-12-23).** Not added. The best-known pattern, a rise around 1 to 2 am
Central, has been about zero since 2021 according to the New York Fed researchers who found it, NQ included.
In 31 recent nights here, the 1 am hour averaged -1.5 points, give or take 25, and the typical night dipped
326 points below the 3 pm price at its worst ($652 on one micro). Volume was about a tenth of the 9 am hour.
Holding overnight also takes about $4,300 or more in margin per micro contract.

## First results, 2016 to 2019 only (added 2026-12-23, after the rules above were written)
Only ideas 2 and 5 made money: +32.1% (score 2.48) and +31.2% (score 2.22). Nearly all of it came in 2018.
Ideas 1, 3 and 4 lost. None passes. Details in research_log.md. The rules above were not changed.
These four years have now been seen, so only 2008 to 2015 still counts as a fresh look for these ideas.

## Free test of idea 2 on June 2010 to 2015 (marks written 2026-12-23, before seeing any of those prices)
Kennedy asked for a free source instead of the $79 archive. Databento sells the official CME prices and gives new
accounts free credit. It starts in June 2010, so 2008 and 2009 are not covered. Run: python free_test.py
Idea 2 exactly as written, 1 point of cost, first day of each new contract left out. It must pass all four:
1. Makes money in total.
2. Still makes money without its best year.
3. Makes money in at least 4 of the 6 years.
4. Score of 2.0 or higher. One rule is being tested here, not five, so the usual bar applies.
Passing means "keep going", not "ready for real money". Failing means idea 2 is dropped.
The stricter marks below still apply to the full 12 years.

## 6. Buy the weak close (rule and marks written 2026-12-23 at 8:27 am, before running it)
- **Rule:** at 2:55 pm Central, see where NQ sits between the day's low (0) and high (1), using 8:30 am to 2:55 pm prices.
  Below 0.2: buy at 2:56 pm. Hold overnight. At 2:55 pm the next full day, check again: sell at 2:56 pm unless it is
  below 0.2 again. Never short. No trade over a night when the contract changes.
- **Who loses:** people who sell in a rush near the close after a bad day.
- **Evidence:** Pagonidis, "The IBS Effect" (2013). Quantpedia retested it on 2013 to 2026 (December 2026): it still worked,
  but the yearly return fell from 18% to 5% before costs, and shorting strong closes stopped working. So: buy only.
- **Why it could fail:** faded since publication, and it holds overnight in falling markets. A separate QQQ test fell 55% in 2000-2001.
- **Not a fully fresh test:** others have already published good results for QQQ over these years. This checks whether it
  survives on NQ itself, with a price you could really get and with costs.

**Marks. June 2010 to 2019, 1 point of cost per trade. It must pass all five:**
1. Makes money in both halves, 2010-2014 and 2015-2019.
2. Makes money in at least 7 of the 10 years.
3. Still makes money without its best year.
4. Score of 2.0 or higher, counting each night held.
5. Beats at least 95% of 10,000 tries that hold the same number of nights picked at random. The market rose a lot in
   these years, so buying on any night often worked. This shows whether the weak close adds anything.

Also reported, not a mark: the worst losing stretch, and the account size it would need today.

## To pass (decided now)
1. Score of 2.6 or higher. The usual bar is 2.0; five ideas get five chances to be lucky.
2. Good in at least 8 of 12 years.
3. Makes money in both halves, 2008-2013 and 2014-2019.

## Afterwards
- At most ONE rule goes on to the one-time 2020-2026 check, and only after it is written into archive_test_plan.md.
- archive_test.py --check is set up for the current breakout only. Don't run it for a different idea.
- No changing numbers and running again until something passes. A changed rule is a new idea, and gets written here first.
- If none pass, that is a real answer. It costs $79 instead of an account.
