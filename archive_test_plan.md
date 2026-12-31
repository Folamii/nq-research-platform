# Archive test plan (written 2026-12-11, BEFORE any archive results)

## The rule being tested (scaled version; the forward test keeps its exact frozen rules)
- Opening range: 09:30 to 09:59 Eastern. Watch 10:00 to 11:00 Eastern. First break only.
- Stop: 20% of that morning's opening-range size, in points. (Fixed here; not tuned.)
- Cost: 1.0 point per trade. Reported also at 0.5, 2 and 3 as information only.
- Exit: the 11:00 bar's close if the stop was not hit.
- Skip mornings with incomplete bars. A morning where one minute breaks both sides is skipped.

## Data
- Vendor archive, NQ 1-minute, ratio-adjusted, Eastern time, 2008 to 2026.

## Split
- BUILD period: 2008-01-01 to 2019-12-31. I may explore here, including variants.
- CHECK period: 2020-01-01 to 2026-10-31, EXCLUDING 2026-04-06 to 2026-04-10 (already seen).
  I run the final rule on the CHECK period exactly ONCE.
- If I change the rule after any exploration, I rewrite this file with a new date
  BEFORE touching the check period.

## Pass criteria (decided now)
1. At least 500 trades in the check period (suggested: 500).
2. Total points positive after costs.
3. Positive in at least 5 of 7 of the calendar years in the check period (suggested: 5 of 7).
4. Still positive after removing the best 5% of trades.
5. Average trade at least 5 points after costs (suggested: 5).

## If it fails
The rule is dropped or redesigned. A check period can only be used once, so a redesigned
rule can only be judged on the live forward test. I do not re-run until it passes.

## Added 2026-12-23, before buying the archive or seeing any results
- archive_test.py runs this plan. The rule, dates and pass criteria above are unchanged.
- Pass or fail uses strict fills: if the stop is touched in the same minute as the entry, it counts as
  hit, and a jump past the entry or stop price fills at the worse price. backtest.py misses this.
  The result with the old, easier fills is shown for information only.
- The program allows the CHECK period to be used once and records it in archive_check_USED.json.

## FINAL EXAM (written 2026-12-23, before any 2020 to 2026 price was bought or opened for it)
The one-time CHECK now goes to idea 6, "buy the weak close". The opening breakout above lost on 2016 to 2019, so it
does not get the check. Don't run archive_test.py --check.

**Rule:** exactly as in ideas.md, idea 6, and weak_close_test.py. Nothing was changed after its 2010 to 2019 result.
**Prices:** official CME prices from Databento, 2020-01-01 to 2026-10-31, without 2026-04-06 to 2026-04-10.
**Cost:** 1 point per trade. **Run:** python final_exam.py. It can be taken once.

**It must pass all seven:**
1. At least 150 trades. (Was 500. This rule trades about 32 times a year, so 500 can't be reached in seven years.)
2. Makes money in total after costs.
3. Makes money in at least 5 of 7 calendar years.
4. Still makes money without its best 5% of trades.
5. Average trade of at least 5 points after costs.
6. New: score of 1.5 or higher, counting each night held.
7. New: beats at least 90% of 10,000 tries that hold random nights.

**How fair is this exam?** Worked out beforehand from 2010 to 2019 prices only (marks 2, 3, 4, 6 and 7):
- If the rule has no real edge, it would still pass about 1 time in 10.
- If the edge is as strong as before, it would pass only about 5 times in 10. At half strength, about 3 in 10.
So a pass is good evidence but not proof, and a fail doesn't prove the rule is useless. It is dropped all the same.
Others have published results for similar rules through 2026, so these years aren't completely unknown.

**If it passes:** practice trading comes next, not real money. **If it fails:** idea 6 is dropped. No second try.
