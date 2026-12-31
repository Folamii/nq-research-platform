# Master strategy: how it is built, tweaked and judged

Written December 24, 2026, 9:35 am, before any result was seen. Two research agents, ChatGPT and Grok helped. All of them suggested the same shape: a slow core, with dip buying using the idle cash. None expects more total profit than holding SPY; the goal is most of the growth with much smaller drops.

**Practice years, for tweaking: 2006 to 2015. Exam years, used once: 2016 to December 23, 2026.**
Honest limit: some exam years were already seen for the two dip rules and for dual momentum, and everybody knows roughly what markets did. The only clean tests are the replacement funds below and the future.

Decisions at the close, earning from the next day. Cost 0.05% a round trip (0.025% on each dollar bought or sold). No borrowing, never short. Idle cash earns what BIL earns (SHY before May 2007). Dividends included, taxes not.

## Cores (each with three settings; the middle one is used)
1. **Hold** (plain): SPY at 60, 70 or 80%, reset monthly.
2. **Trend** (Faber; Tudor Jones and Weinstein use close cousins): SPY when its month-end close is above its 8, 10 or 12-month average, otherwise cash.
3. **Five markets** (Faber): 20% each in SPY, EFA, IEF, GLD and VNQ, each only when above its 8, 10 or 12-month average.
4. **Dual momentum** (Antonacci): the better of SPY and EFA over 6, 9 or 12 months if it beat cash, otherwise AGG. Monthly.
5. **Permanent** (Browne; close to Dalio's idea): SPY, TLT, GLD and cash, 25% each, reset every 1, 3 or 12 months.
6. **Sector leaders** (Faber, O'Neil's idea of buying leaders): the 3 strongest of 9 US sectors over 3, 6 or 12 months, only while SPY is above its 10-month average. Monthly.
7. **Turtles** (Dennis): SPY, QQQ, EFA, EEM, TLT, IEF, GLD, VNQ, one eighth each. In above the highest close of 20, 55 or 100 days, out below the lowest close of 10, 20 or 50 days.
8. **Steady risk** (Thorp's sizing idea): SPY at 10, 12.5 or 15% divided by its 20-day yearly volatility, at most 100%, reset on the last trading day of each week.

## What idle cash does (three choices)
None; **weak close** (QQQ, SPY, IWM, DIA closing in the bottom 20% of the day's range, held to the next close); **dip buyer** (RSI(2) under 10 above the 200-day average, out above the 5-day average). The idle cash is split evenly between the funds with a signal.

## Tweaking, on 2006 to 2015 only
- Each core and cash choice is scored by the AVERAGE of its three settings, so one lucky setting can't win. Score: yearly growth, if the worst drop is 20% or less.
- Each core keeps its best cash choice. Then every equal mix of 1, 2 or 3 cores is tried (92 mixes).
- **The winner is the mix with the highest yearly growth among those with a worst drop of 20% or less.** It is written to master_winner.json before the exam.

## Exam, 2016 to 2026, once
1. Better return for its bumpiness (Sharpe, above cash) than holding SPY.
2. Worst drop at most two thirds of SPY's.
3. More growth than a SPY-and-cash mix with the same average bumpiness.
4. Mark 1 also holds with double costs.
5. Replacement funds, March 2007 to 2026 (DBC only has the 12 months it needs from then; date corrected before any result): MDY for SPY, EWJ for EFA, LQD for IEF and AGG, DBC for GLD, XLU for VNQ, IEF for TLT, XLK for QQQ, EWH for EEM; the four dip funds become MDY, XLK, XLF, XLI. Better Sharpe than holding MDY. (Sector leaders keeps its sectors, with MDY as its trend check.)

**All five: it earns a practice bot.** A sixth check decides whether the evidence is strong: in 5,000 block reshuffles of the exam years (21-day blocks), its Sharpe beats SPY's at least 95% of the time. Without that, it is "promising, not proven", and not a reason to use real money.
Also shown: total growth against SPY, results by year, and where the winner ranks among all 92 mixes in the exam years. If the tweaking found something real, it should rank near the top.

---
# Addendum, written December 24, 2026, after the exam and before this second test
The master mix failed (2 of 5). One part, **Steady risk with the weak close**, had the best Sharpe of the three (0.81 against SPY's 0.71). It was noticed AFTER seeing the exam, so the exam can't count for it. A fresh test, run once, no changes to its settings (12.5%, 20 days, bottom 20%):

**Funds never used to choose it, 2016 to December 23, 2026:** MDY, EWJ, EWG, EWU, EWC, EWA, EWH and VNQ, XLF, XLE, XLK, XLV (12 funds). Each alone: the core is that fund at 12.5% divided by its 20-day volatility, weekly; the idle cash buys the same fund after its weak close. (MDY, EWJ, EWH and the sector funds played small parts in the earlier tests.)
**Marks, all needed:** (1) better Sharpe than holding the same fund in at least 9 of 12; (2) more growth than a fund-and-cash mix with the same bumpiness in at least 9 of 12; (3) worst drop at most two thirds of the fund's, on average; (4) mark 1 still in at least 9 of 12 with double costs; (5) the weak-close part helps: better Sharpe than steady risk with plain idle cash in at least 9 of 12.
If it passes: a practice bot, labelled as a new idea. If not: no bot.
