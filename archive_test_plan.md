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
1. At least ____ trades in the check period (suggested: 500).
2. Total points positive after costs.
3. Positive in at least ____ of the calendar years in the check period (suggested: 5 of 7).
4. Still positive after removing the best 5% of trades.
5. Average trade at least ____ points after costs (suggested: 5).

## If it fails
The rule is dropped or redesigned. A check period can only be used once, so a redesigned
rule can only be judged on the live forward test. I do not re-run until it passes.