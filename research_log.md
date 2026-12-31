# Research log

Newest first. What was tested or looked up, what came back, and what it changes.

## 2026-12-24: the "master strategy": tweaked, examined, DID NOT PASS (2 of 5)
Two research agents, ChatGPT and Grok helped with the design. Rules in master_plan.md, saved first. Run: python master_test.py tweak, then exam.
Eight cores from well-known investors (Faber, Antonacci, Browne, the Turtles, Thorp's sizing and others), three uses of idle cash, 92 mixes,
tweaked on 2006-2015 only. A third agent rebuilt the winner from the written rules and got the same numbers.
**Winner:** one third each of Trend (10 months), Sector leaders (6 months) and Steady risk (12.5%), the last two with the weak close on idle cash.

| | A year | Worst drop | Sharpe |
|---|---|---|---|
| Practice years 2006-2015: master | +10.8% | 18% | 0.71 |
| Practice years: holding SPY | +7.2% | 55% | 0.39 |
| **Exam 2016-2026: master** | **+10.8%** | **18%** | **0.67** |
| Exam: holding SPY | +14.2% | 34% | 0.71 |
| Exam: 75% SPY and 25% cash | +11.4% | 26% | 0.71 |

It met the marks for smaller drops and for replacement funds, and missed the other three. A plain SPY-and-cash mix grew more, with bigger drops.
Among the 92 mixes it ranked 15th by growth and 39th by Sharpe in the exam, so the tweaking carried over only partly.

**Second test, one part alone** (Steady risk with the weak close, noticed after the exam): 12 other funds, 2016-2026. DID NOT PASS, 1 of 5.
It beat holding the fund on Sharpe in only 5 of 12. Average +8.0% a year against +9.8% for holding, worst drop 29% against 43%.
**The weak-close rule alone on those 12 funds (weak_12.py, description only):** ahead of ordinary nights on 7 of 12, but the average day's lead was
-0.01% after costs (t = -0.3). Technology (XLK) was far ahead, +0.29% against +0.09%. So the rule may be a technology-fund effect, or luck.
2016-2026 is now used up for all of these ideas. No bot was built. See weak_12.py for the weak-close rule alone on those funds.

## 2026-12-24: four more X posts (Davidd Tech, Khairallah AL-Awady): five setups tested, NONE PASSED
Rules and marks saved in four_posts_plan.md first. Run: python four_posts_test.py

| Setup | Trades | After costs | Random entries | Score | Marks |
|---|---|---|---|---|---|
| 22a. Davidd's 7-indicator stack, 8 funds, daily | 300 | +0.82% | +1.40% | 1.54 | 3 of 5 |
| 22b. The same stack, NQ one-hour, both sides | 2,147 | -0.03% | -0.01% | -1.25 | 0 of 5 |
| 23. EMA 20/50 cross with volume, NQ one-hour | 369 | +0.09% | +0.07% | 1.28 | 3 of 5 |
| 24. Pairs (SPY with QQQ, IWM, DIA) | 444 | +0.01% | -0.11% | 1.36 | 1 of 5 |
| 25. Volatility breakout, 8 funds, daily | 439 | -0.03% | +0.15% | -1.04 | 0 of 5 |

22a made money, but less than buying the same funds on random days and holding as long: rising markets did the work.
Not tested: the carry and catalyst sleeves (no data) and the AI "regime radar" (an AI already knows the past, so a past test would flatter it).

**The posts' checklist on our own rules, 2009 to 2026** (python gates_check.py). At our cost of 0.05% a round trip:

| Rule | Trades | Profit factor | Worst drop | t of the account | Beats holding |
|---|---|---|---|---|---|
| Weak close, QQQ | 653 | 1.61 | 17% | 3.8 | No |
| Weak close, four funds | 2,669 | 1.41 | 13% | 3.2 | No |
| Dip buyer, four funds | 610 | 1.84 | 15% | 2.3 | No |

These years include ones used to choose the weak-close rule, so its t is flattering. On untouched years since April 2021 its lead was t = 0.3.
**Costs decide it:** at the post's crypto-style 0.2% a round trip, the weak-close average on four funds falls from +0.18% to +0.03% a trade, and from
+212% to +15% in all. These funds cost far less than that to trade, but the real cost must be measured before real money.

**Used:** the Trading desk page now flags a 4% loss in a day, a 6% loss in a week and 30 trades that lost money together, and shows a
real-money checklist (3 months, 20 trades, no mistakes). The desk only warns; it can't switch a bot off.

## 2026-12-24: the "6 prompts" post (Davidd Tech on X): ONE of four strategies PASSED, and our own rule survived its Strategy Killer
Rules and marks saved in six_prompts_plan.md first. Daily prices from Yahoo to December 23, 2026 (long_daily.csv in qqq-trading).
Run: python six_prompts_test.py

| Strategy | Result | Marks |
|---|---|---|
| **18. Dip Buyer** (RSI(2) under 10 above the 200-day average; QQQ, SPY, IWM, DIA, 2009-2026) | 610 trades, 71% won, +0.39% a trade after costs, score 2.62 | **5 of 5** |
| 19. Range Breaker (30-minute opening range, NQ 2010-2026) | 4,061 trades, +0.00 R after costs | 1 of 5 |
| 20. Squeeze Hunter (8 funds, 2009-2026) | 219 trades, -0.06% a trade | 0 of 5 |
| 21. Momentum Switch (SPY, EFA, AGG, 2008-2026) | +7.9% a year against +11.3% for SPY; worst drop 20% against 46% | 1 of 5 |

**Dip Buyer, checked with separately written code:** same 610 trades. It survived RSI 8 and 12, averages 20% longer and shorter, EFA and EEM,
and losing its 5 best trades in each fund. With double costs the average is +0.34%, score 2.27. Losing years: 2011, 2018, 2020, 2022.
**But it is not a second edge.** Average night since 2009: both rules +0.264%, only the weak close +0.164%, only the dip +0.057%, neither +0.031%.
Practice bot: dip_bot.py in qqq-trading. About 34 trades a year.

**Strategy Killer on the weak-close rule: 0 fails of 5.** QQQ 2010-2026: +0.205% a night against +0.075%. Double costs +0.164%. Limits of 16% and
24% both held. Never-tested years, April 2021 to December 2026: QQQ +0.163% against +0.064%, SPY +0.109% against +0.053%, IWM +0.099% against
+0.027%, DIA +0.076% against +0.040%, EFA and EEM ahead too. Without its 5 best trades: +0.184%.
- **But that lead is too small to rule out luck.** Comparing same nights only, April 2021 to December 2026: QQQ +0.10% a night (t = 0.9, about 2 is
  needed), four funds together +0.02% (t = 0.3). "0 fails" means it did not break, not that the edge is proven.
- Since 2010 it made +316% with a 17% worst drop. Holding QQQ made +1,587% with a 35% worst drop.
- The post's switch-off at 10% below the peak would have ended it in September 2011, at +21%.

## 2026-12-24: the "trading desk" post (Joying.eth on X)
Mostly a way to organize a bot. Its two trading ideas were tested on NQ, June 2010 to October 2026, with rules saved first in desk_plan.md.
Run: python desk_test.py
- **Scanner signal** (3 candles one way, crossing the 20-candle average, double volume): 0 of 5 marks on 15-minute candles (5,967 trades,
  -0.10 R after costs) and on 1-hour candles (1,802 trades, -0.00 R).
- **A 2-ATR stop on the weak-close rule: made it worse.** 2010-2019: +63.0% against +65.3%, worst stretch 13.5% against 14.1%.
  2020-Oct 2026: +44.4% against +62.4%, worst stretch 30.8% against 24.3%. The rule buys weakness, so a stop often sells before the bounce.
- **Used from the post:** the pre-check, the risk check and the daily journal, as desk_bot.py in qqq-trading. It only watches.
- **Not used:** typing YES for every order. The bots are automatic and use practice money.

## 2026-12-23: five more video setups: NONE PASSED (16 video strategies tried in all)
Rules and marks saved in batch3_plan.md first. NQ, June 2010 to October 2026, 1 point of cost. Run: python batch3_test.py

| Setup | Trades | Wins | Before costs | After costs | Marks |
|---|---|---|---|---|---|
| 11. Session sweep (Umar Punjabi) | 1,218 | 33% | -0.00 R | -0.25 R | 0 of 5 |
| 12. Pullback to broken resistance (The Trading Channel) | 1,634 | 34% | +0.01 R | -0.11 R | 0 of 5 |
| 13. Open, change of character, gap (Craig Percoco, Brad Goh) | 2,526 | 22% | -0.12 R | -0.38 R | 0 of 5 |
| 14. Trend line bounce with stochastic (Data Trader) | 1,397 | 33% | -0.03 R | -0.21 R | 0 of 5 |
| 15. Trend line break (Data Trader, Tori Trades) | 2,283 | 34% | +0.01 R | -0.07 R | 0 of 5 |

**The pattern across the NQ setups:** close to break-even before costs, so costs turn them into losses. A target of twice the risk that is
hit one time in three is what luck alone gives.

## 2026-12-23: first pullback on hot stocks (Ross Cameron video): DID NOT PASS
Rules saved in video_plan.md first. 5,867 US stocks from Alpaca, 8,726 trades on 2,153 mornings, February 2016 to December 2026. Won 31.5%.
Average trade -0.15% before costs, -0.65% after. Random entries in the same stocks did better (+0.12% before costs). 0 of 5 marks.
2016-2020 -0.50%, 2021 on -0.71%. If every same-minute doubt had gone our way it would still be -0.56%. No bot was built.
The full result is in qqq-trading/hot_stocks_RESULT.json.

## 2026-12-23: three more video setups: NONE PASSED (ten tried so far)
Rules and marks saved in retest_plan.md first. Run: python retest_test.py

| Setup | Trades | Wins | After costs | Marks met |
|---|---|---|---|---|
| 8. Yesterday's high or low, break and retest (Jdub Trades) | 970 | 32% | -0.25 R | 0 of 5 |
| 9. Opening range, break and retest (Jdub Trades) | 2,217 | 34% | -0.15 R | 0 of 5 |
| 10. "Little Rizzy" on daily QQQ, SPY, IWM, DIA (Marci Silfrain) | 717 | 34% | -0.26% a trade | 0 of 5 |

- 8 and 9 on NQ, June 2010 to October 2026. Setup 8 was slightly ahead in 2021-2026 (+0.05 R) after losing for ten years. Not enough to count.
- 10 is a fixed-rule reading of a pattern she draws by eye. A random entry with the same distances did better.
- Not tested: a Hindi video (Booming Bulls) that teaches reversals and false breakouts, already covered by setup 1, and eight beginner
  videos in the Jdub Trades playlist that weren't read.

## 2026-12-23: the "mastermind" round: NO FILTER improved the weak-close rule enough
A researcher, a skeptic, ChatGPT and Grok helped choose four filters. Plan and marks saved in qqq-trading/mastermind_plan.md first.
Run once on 2010 to 2019: python mastermind_test.py (VIX prices from a public GitHub dataset).

| Filter | Nights kept | Average night | Base rule | Marks met |
|---|---|---|---|---|
| A. Fear (VIX above its yearly middle) | 189 | +0.243% | +0.178% | 4 of 6 |
| B. Above the 200-day average | 277 | +0.063% | +0.166% | 1 of 6 |
| C. Down from yesterday | 329 | +0.180% | +0.178% | 2 of 6 |
| D. Unusually big day | 155 | +0.237% | +0.168% | 4 of 6 |

- A and D looked better per night, but on few nights, so luck can explain it. Both made less in total.
- B, the favorite of ChatGPT and Grok, removed the rule's best nights: the skipped ones averaged +0.588%.
- 2020-2026 was not opened for any filter. No second round on these prices. The base rule stays as it is.
- The skeptic's estimate: proving an edge of 0.2% a night takes about 260 trades. Practice trading checks the bots, not the edge.

## 2026-12-23: 9 and 15 EMA scalp (The Trade Room video): DID NOT PASS
Rules saved in ema_plan.md first. 6,301 trades on NQ, June 2010 to October 2026. Won 35%. +0.04 R before costs, -0.15 R after,
-0.02 R in 2021-2026. 0 of 5 marks. Worse than random entries. Dropped, no bot. Seven video setups tried, none passed.

## 2026-12-23: two ICT setups (source used in a TikTok bot tutorial): NEITHER PASSED
Rules and marks were saved in ict_plan.md first. Run once on NQ, June 2010 to October 2026, 1 point of cost. Run: python ict_test.py

| Setup | Trades | Wins | Before costs | After costs | Beats random | Marks met |
|---|---|---|---|---|---|---|
| Silver Bullet | 3,419 | 33% | -0.01 R | -0.17 R | 5% | 0 of 5 |
| 2022 model | 1,174 | 40% | +0.01 R | -0.04 R | 98% (needed 99.2%) | 0 of 5 |

Both also lost after costs in 2021-2026 (-0.06 and -0.05 R). These are our fixed-rule readings; ICT leaves much to judgment.
**Verdict:** dropped. No bot was built. Six video setups tried today, none passed.

## 2026-12-23: four "levels" setups from a YouTube video (Fit Mom Trader): NONE PASSED
Rules and marks were saved in video_plan.md first. Run once on NQ, June 2010 to October 2026, 1 point of cost per trade.
Run: python levels_test.py. Results are in R: 1 R is the amount risked on a trade.

| Setup | Trades | Wins | Before costs | After costs | Beats random | Marks met |
|---|---|---|---|---|---|---|
| Failed breakout, New York | 3,256 | 31% | -0.02 R | -0.22 R | 100% | 1 of 5 |
| Trend continuation, New York | 1,668 | 31% | -0.11 R | -0.34 R | 8% | 0 of 5 |
| Failed breakout, Tokyo | 2,432 | 34% | -0.02 R | -0.35 R | 98% | 0 of 5 |
| Trend continuation, Tokyo | 1,358 | 35% | +0.04 R | -0.33 R | 98% | 0 of 5 |

- All four also lost after costs in 2021-2026, the best years: -0.01, -0.15, -0.14 and -0.05 R.
- The failed breakout beats random entries but earns about nothing before costs, so it can't pay for its trades.
- The video says her best setup wins about 70%. Written as fixed rules, none won more than 35%.
- Not covered: her supply and demand zones, volume profile, and judgment. This tests the rules, not her own trading.

**Verdict:** dropped. No bot was built.

## 2026-12-23: practice trading for idea 6 starts (weak_close_bot.py)
- Practice money only, $100,000 pretend account, one micro contract. No broker connection.
- Free prices are about 11 minutes late, so it learns the 2:55 answer around 3:07 and takes the next price after that.
  On the old prices, trading at 3:07 instead of 2:56 gave +66.2% against +70.4% (2010-2019) and +61.4% against +65.5%
  (2020-2026), using the version of the test that keeps days after short sessions. So the delay costs a little, not much.
- Each trade also records the 2:56 price, so the real cost of the delay can be seen.
- It never buys on the Thursday or Friday when the contract changes (third Friday of March, June, September, December).
- At the tests' prices it matched the tested rule trade for trade on 45 made-up days.
- Expect 30 to 40 trades a year, so judging it takes many months.

## 2026-12-23: could idea 6 trade a QQQ fund instead of NQ futures?
Asked by Kennedy. ChatGPT and Grok both said QQQ or QQQM could work and TQQQ (3 times leverage) is a poor fit.
- **For:** both track the same index, and shares can be bought in small amounts. $5,000 a trade would have had a worst
  stretch of about $1,200 on the 2020-2026 NQ result. One micro contract had about $13,500.
- **Update, same day:** tested on QQQ and it passed. That work lives in the qqq-trading folder. Yahoo's stock prices are
  live, unlike its futures prices, so the earlier worry about late prices was wrong.
- QQQM is the cheaper twin (0.15% a year against 0.18%, according to both AIs; not checked on the fund's own page).
- Holding the fund all the time made more in these years, with a much deeper worst stretch.

## 2026-12-23: FINAL EXAM, idea 6 PASSED all seven marks on 2020 to October 2026
Rule and marks were saved in archive_test_plan.md before the prices were bought ($8.81). Taken once. 256 trades, 314 nights.

| 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (to Oct) | Total | Score |
|---|---|---|---|---|---|---|---|---|
| +26.3 | +6.3 | -13.2 | +12.3 | +2.8 | +15.9 | +12.1 | +62.4% | 2.07 |

- An average night held made +0.199%, against +0.073% for any night. It beat 95.0% of random tries (needed 90%).
- Checked with separately written code, which also kept 9 nights that follow a short or patchy day: +65.5%, score 2.15.
- At 4 points of cost instead of 1, that second version still made +60.2%.

**The weak spots**
- **Without its best 5% of trades, only +6.7%.** Most of the profit came from about a dozen big rebounds.
- **Worst losing stretch 24.3%** (27.3% in the second version), ending in 2022. It was 14.1% before 2020.
  On one micro contract at about 27,800, that is roughly $13,500. Staying inside the 15% limit takes about $90,000.
- 2022 lost 13.2%. It buys into falling markets, with no stop.
- Holding NQ every night made more (about +113% against +65%) but with a 46.8% worst stretch. The rule was in the market
  about one night in five.
- By the estimate in the plan, a rule with no edge would still pass about 1 time in 10. Seven rules were tried.

**Next, as written beforehand:** practice trading. Not real money. 2020 to 2026 is now used up for every rule.

## 2026-12-23: idea 6, buy the weak close, PASSED all five marks on June 2010 to 2019
Rule and marks were saved in ideas.md first, then the test was run once. Official CME prices, 1 point of cost per trade.
304 trades, 368 nights held. Run: python weak_close_test.py

| 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | Total | Score |
|---|---|---|---|---|---|---|---|---|---|---|---|
| +4.8 | +9.1 | +2.8 | +10.0 | +5.2 | -7.0 | +10.9 | +7.2 | +15.8 | +6.5 | +65.3% | 2.73 |

- An average night held made +0.178%, against +0.053% for any night. It beat 99.3% of random tries.
- Without its best 10 nights: +28.5%. So it isn't a one-year or a ten-night story.

**Reasons for caution**
- It is the seventh rule tried. Trying many makes a lucky pass more likely, though 2.73 also clears the stricter 2.6 bar.
- Others had already published good results over these years, so this confirms their work on NQ. It isn't a new discovery.
- It was a rising market. This rule fell 55% on QQQ in 2000-2001 in someone else's test.
- **Size:** the worst losing stretch was 14.1%, about $7,800 on one micro contract today. Staying inside the 15% limit
  takes an account of about $52,000. It has no stop, and one hold dipped 7.1%, about $3,900 today.
- It holds overnight, which also needs the higher overnight margin.

**Next:** the one-time check on 2020 to October 2026, with marks written in archive_test_plan.md first.
Not ready for real money.

## 2026-12-23: the all-day rule FAILED on June 2010 to 2015
**Data:** official CME prices from Databento, bought by Kennedy for $11.49 (free credit is used first). 1,330 full days.
The four marks were written in ideas.md before anyone saw these prices. It failed all four.

| 2010 (from June) | 2011 | 2012 | 2013 | 2014 | 2015 | Total | Score |
|---|---|---|---|---|---|---|---|
| -8.9% | -4.2% | +4.2% | -0.8% | -0.8% | +4.9% | -5.6% | -0.39 |

At a lower cost of 0.6 points a trade it would have made +11.6%. That line was labelled "for information only"
beforehand, so it doesn't change the result. It does show that costs decide this rule, which means the edge is thin at best.

**Decision, as written beforehand:** idea 2 is dropped as a candidate for real money.
No other idea has been run on 2010 to 2015. 2020 to 2026 is still unopened.

## 2026-12-23: all six rules on 2016 to 2019

**Data:** free Nasdaq-100 minute prices (HistData, with Dukascopy as a second source), from a public GitHub
collection (Darthh/Nasdaq-QQQ-Options-Data). 970 usable days, no broken prices, busiest minute 8:30 Central as
it should be. These are index-tracking prices, not real NQ futures, so treat results as close, not exact.
Nothing from 2020 or later was opened. The one-time check stays unused.

Rules exactly as written beforehand, 1 point of cost per trade. Totals are percent of the index price, no borrowing.

| Rule | Total, 4 years | Score |
|---|---|---|
| Opening breakout (the morning bot's idea, 20% stop) | -5.8% | -0.86 |
| 1. Last half hour | -14.6% | -2.03 |
| **2. Unusual move (the all-day bot)** | **+32.1%** | **+2.48** |
| 3. Follow the gap | -6.4% | -0.73 |
| 4. Failed breakout | -4.4% | -0.73 |
| 5. Unusual move, wide stop | +31.2% | +2.22 |

**The catch.** Idea 2 by year: 2016 +0.4, 2017 +0.4, 2018 +31.0, 2019 +0.3. Without its best 10 days: +8.3%.

**Follow-up suggested by Grok, run once:** split days by how jumpy the 20 days before had been.
- Jumpier half: +31.1%, score 2.90. Calmer half: 0.0%.
- Leave out 2018, and the jumpier half drops to +4.3%, score 0.79. That is too weak to count.
- So "it works in jumpy markets" is still mostly "it worked in 2018". No jumpiness filter was added to the bot.

**Verdict:** not proven. It misses the 2.6 score, and four years can't meet the "8 of 12 years" rule.
It stays the only rule worth more testing. The opening breakout has now lost on old and recent data.

**What would decide it:** 2008 to 2015, which has jumpy years besides 2018 (2008, 2011, 2015).
Drop idea 2 if it isn't ahead there after costs, or if it still depends on one year.

## 2026-12-23: second opinions
- **ChatGPT:** one year making nearly all the profit is a serious red flag, but test further before dropping it.
- **Grok:** harsher. It calls the result one unusual year, not an edge, and would drop it if other years don't hold up.
- **ChatGPT on the launcher:** a program can be "on" and still be frozen. Fixed the same day: run_bots.py restarts
  a bot whose files stop changing for 10 minutes.
- **ChatGPT, for later:** before real money, alarm at once if the broker's position and the bot's record disagree.

## 2026-12-23: has anyone else repeated the published version of idea 2?
An independent repeat (GitHub, PazSheimy) got 19.8% a year in the original period, then 4.8% a year in 2024 to 2026.
Faded, not dead. Expect less than the paper shows.

## 2026-12-23: overnight trading
Not added. See ideas.md.

## Dec 28, 2026: Jason Jets' TikToks (double Bollinger, zone recovery)
The linked video ("How I create algos") is a tour of a tool, Quant IDE, with no rule in it. Two of his other videos name one: double Bollinger entry with zone recovery exit. He gives no settings, so the published 20-day, 1 and 2 deviation bands were used. Plan: jets_plan.md. Test: jets_test.py.
- Entry on QQQ, SPY, IWM, DIA, since the 1990s/2000: FAILED, 1 of 5 marks. -0.1% a year against 8.9% for holding. Days held did worse than other days in both halves (t -2.6).
- Zone recovery: wins 97% to 100% of trades, but 139 of 839 needed a position over 10 times the first, and every fund had a trade that was down more than 10 times its first position. Closing prices exaggerate the largest sizes. Needs short selling. Not for a $1,000 account.
- Bitcoin breakout: rules not given, not tested.

## Dec 28, 2026: turn of the month: DID NOT PASS (2 of 5)
Plan, test and result: turn_plan.md, turn_test.py, turn_RESULT.txt in qqq-trading. Published rule, not tuned: hold the last trading day of the month and the first three of the next.
- QQQ, SPY, IWM, DIA together: the lead over other days was +0.068% a day before 2009 and +0.016% since (t 0.4). It beat 60% of random windows, about the same as luck.
- Since 2009: 2.4% a year, worst drop 14%; holding 14.8%, worst drop 35%. No bot.

## Dec 28, 2026: Grok's review, and "weak close on big days": PASSED 5 of 5 on prices not used to find it
Plan, tests and results in qqq-trading: wide_plan.md, wide_test.py, wide_RESULT.txt. Grok's other checks: grok_checks.py, grok_RESULT.txt (diagnosis only).
- Rule: the weak-close rule, but only when the day's range is above its own 20-day average.
- Lead a day: our four funds before 2009 +0.213% (t 3.2); 19 other stock funds since 2009 +0.089% (t 2.9), since 2018 +0.064% (t 1.4).
- Cost still decides it: at 0.15% a round trip, the other funds have lost a little per trade since 2018. Checked with separately written code.
- Holding 44% in the four funds and 56% in cash matched the plain weak-close rule since 2009 (6.7% a year, drop 16%; rule 6.5%, 13%).
- No lead on calm days (VIX below its yearly middle), and a trend filter still makes the rule worse. Buying strong closes: slightly worse than ordinary nights.
- At real costs of 0.10%, 0.15% and 0.20% the plain rule made 4.6%, 2.7% and 0.8% a year since 2009.

## Dec 28, 2026: ChatGPT and Grok ran our test kit, and the 2:55 question is answered
Both got our exact numbers, rewrote the rules separately and matched every trade. Both say DROP all three rules. Plan, test, result in qqq-trading: timing_plan.md, timing_test.py, timing_RESULT.txt.
- **ChatGPT's "biggest mistake" (the tests use the finished day, the bots decide 5 minutes before):** tested with one-minute prices, 2016 to 2026, at 0.10% cost.
  Weak close 4.6% a year both ways. Dip buyer 2.6% against 2.7% for the bot's way. Big days 3.3% against 2.4%. No rule lost more than the 1 point set in the plan, but Big days came close.
  The bot's decision differs on 6.7%, 1.2% and 2.8% of fund-days.
- **Best 10 nights removed, 2009 to 2026, 0.10% cost:** weak close 4.6% falls to 1.5%, dip 2.9% to 1.0%, big days 3.9% to 1.2%. In 2000 to 2008 weak close and big days turn negative.
- **All three beat about 99% or more of 2,000 random rules** at 0.10% cost, but none beat the 44% mix since 2009 (weak close was ahead in 20% of resamples, dip 2%, big days 12%). All three beat it in 2000 to 2008; Grok said big days didn't, which is wrong.
- **Correction, dividends:** the kit said its prices leave dividends out. They are included. ChatGPT's dividend objection came from that wrong label.
- **Correction, cost:** the gap between buying and selling price at the check was typically 0.002% to 0.005% (150 days since 2024). The 0.072% on the first Alpaca order is mostly not that gap; one order can't say more. 0.10% to 0.15% may be too harsh.
- **At 0.02% cost, 2016 to 2026, the bot's way:** weak close 7.8% a year (drop 11%) against 6.5% (16%) for the 44% mix, but ahead in only 64% of resamples. Luck is not ruled out. Dip and big days stay behind the mix. Calculated after seeing the gaps, so a clue and not a test.

## Dec 28, 2026: Dual Momentum on nine funds: DID NOT PASS (0 of 5, all three versions)
Rules came from an AI prompt Kennedy pasted. Plan, test, result in qqq-trading: momentum_plan.md, momentum_test.py, momentum_RESULT.txt. Nov 2005 to Dec 2026, 0.15% a round trip.
- Best 1, 2, 3: 6.0%, 7.5%, 7.9% a year, worst drop 38% to 39%. Holding SPY 10.8%, 55%. All nine in equal parts 9.0%, 46%.
- Worked until 2015 (Best 3 10.1% against SPY 7.2%), not since (5.9% against 14.2%). 2022: -26% to -29%, SPY -18.2%.
- Picked no better than luck: beat 36%, 58% and 58% of 1,000 random picks. Cost is not the reason: free trading adds about 0.5 points.
- SPY above its 10-month average, otherwise cash: 8.1%, drop 26%. Otherwise TLT: 9.1%, drop 39%, and -35.3% in 2022. Checked with separate code. No bot.

## Dec 28, 2026: interest on idle cash, and taxes (interest_plan.md, interest_test.py, interest_RESULT.txt)
Interest: 3-month Treasury bill minus 0.8 points. At 0.05% cost:
- Since 2009: weak close 6.6% a year, 7.5% with interest, 6.3% after example taxes (12% federal, 4.5% Oklahoma). 44% mix 6.7%, 7.3%, 7.0%.
- Since April 2021: weak close 5.3%, 7.7%, 6.4%. Mix 4.9%, 6.5%, 6.1%.
- The mark in the plan (ahead after both, in both periods) was NOT met. Interest helps the rules a bit more than the mix; taxes take it back.

The Morning bot is off since Dec 28, 2026 (Kennedy's choice). Delete MORNING_BOT_OFF.txt in nq-research to turn it on.

## Dec 31, 2026: QQQ stands in for futures prices
Yahoo stopped sending minute prices for index futures about 10:15 CT on Dec 30 (daily and stock prices still work). Kennedy chose to keep both futures bots collecting data. nq_prices.py now uses QQQ, scaled to the futures price, until they return.
- Checked on 33 days with both (Nov 6 to Dec 28, 2026): the weak-close decision was the same on all 33 (7 weak days). The place in the day's range differed by 0.3 points in the middle case, 14 at most.
- standin_days.csv lists the days that used QQQ. The Weak-close trade bought on Dec 29 missed its Dec 30 check, so leave it out when judging the rule.
- The daily routine's forward test still needs real futures prices and stops without them.
