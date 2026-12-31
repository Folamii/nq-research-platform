# Broker evaluation worksheet (started 2026-12-06)

Purpose: decide where paper trading, and much later any automation, could happen.
Nothing here needs to be opened or funded today.
Facts below come from public pages read on 2026-12-06. Confirm each one on the
broker's OWN site and write the date you checked. Third-party numbers can be stale.

## Must-haves

1. Trades NQ or micro NQ (MNQ) futures
2. An API I can call from Python
3. A simulator that works through the API
4. Real-time data fee per month: ______
5. Money needed up front (funding minimum): ______
6. API and other monthly fees: ______
7. Anything that blocks me (account type limits, eligibility): ______

## Candidates

### Robinhood
- Futures: NQ and MNQ are offered (multipliers 20 and 2).
- API: an external-agent connection exists. The tools I saw cover account, watchlist,
  market data, equities, options, and crypto. Futures were not listed.
  The agent trades only in a separate, dedicated account funded with its own deposits.
- Paper trading: none seen.
- Verdict for now: not a fit for NQ automation. Re-check if futures tools are added.

### Fidelity
- No public retail API, per a third-party article. Unofficial tools exist but are not
  sanctioned; avoid them.
- Verdict for now: not a fit.

### Interactive Brokers (IBKR)
- API requires a funded, opened IBKR Pro account.
- Paper account is opened from Account Management after the live account is approved
  and funded.
- The API talks to Trader Workstation or IB Gateway, which must be running on my PC.
- CHECK: futures permissions for NQ/MNQ, CME real-time data fee per month,
  funding minimum, commissions.

### TradeStation
- API supports stocks, options, and futures.
- The simulator API is only for customers with a funded account.
- CHECK: funding minimum, commissions, data fees, futures permissions.
- Platform software is free with an active brokerage account ($99.99/month without one).
- Service-fee page shows margin/risk liquidation $75 and broker-assisted trade $25 under
  EQUITIES accounts. CHECK whether futures has its own versions of these.
- Inactivity fee ($10/month) applies unless minimum activity is met. CHECK the activity
  threshold: hover the "?" next to "Inactivity fee" on the pricing page.
  
### Tradovate (NinjaTrader group)
- Free simulated trading is included in all plans; a demo API environment exists.
- Third parties report: live API needs an API Access add-on (about $25/month), a
  $1,000 minimum balance, and a separate CME license that can cost hundreds per month.
  Prop-firm accounts cannot use the API.
- CHECK all of these on Tradovate's own "API Access" article.

## Update 2026-12-23: read on the brokers' own pages

### tastytrade (new, and the best place to practice orders)
- Has a free practice copy of its system ("sandbox") that takes futures orders from code. Its sign-up tool makes a
  pretend user and a pretend funded account. The page doesn't mention needing a real account.
- Wiped every 24 hours. Quote snapshots don't work there. Futures fills and stop orders are not confirmed, so test them first.
- Use: checking that orders are sent, changed and cancelled correctly. Not for judging profit.
- Sources: developer.tastytrade.com/docs/sandbox and tastytrade.com/api

### Tradovate
- CONFIRMED: API needs a live account with at least $1,000, plus the $25/month API add-on. Prop-firm accounts can't use it.
- CORRECTION: the free simulated trading is a two-week trial. After that, trading needs a funded live account.
- Still to check: whether the separate CME data license applies.
- Sources: support.tradovate.com, "Tradovate API Access" and "Free Trial of Tradovate"

### NinjaTrader
- Has an official connection for AI assistants, with separate Demo and Live addresses. Its documents call it a beta.
- The page doesn't say whether Demo needs a funded account. CHECK before relying on it.
- Source: docs.ninjatrader.com/mcp

### Interactive Brokers
- Live prices need a funded account: $500, plus the data fee. CME top-of-book is listed at $1.55/month for non-professionals.
- Source: interactivebrokers.com, market data pricing and API requirements

None of this changes the decision rules at the bottom. Nothing needs to be opened or funded today.

## Comparison (fill in from each broker's own pages)

| Question                      | IBKR | TradeStation | Tradovate |
|-------------------------------|------|--------------|-----------|
| Trades NQ and MNQ?            |      |              |           |
| Python-friendly API?          |      |              |           |
| Simulator works via API?      |      |              |           |
| Funding needed for sim/API?   |      |              |           |
| Monthly API fee               |      |              |           |
| Monthly real-time data fee    |      |              |           |
| Date checked                  |      |              |           |

## Decision rules (written before I look at any new results)

1. I do not open or fund any account just to get paper trading until the forward test
   has at least ____ trades (suggested: 50) and is not clearly losing after costs.
2. First stage is ALERT-ONLY: the script tells me what the frozen rules say, and I
   decide by hand. No API needed.
3. Paper trading comes before any real money, for at least 4 weeks.
4. Total monthly cost of data, API, and platform must be an amount I would happily
   pay even if the strategy never works: ______
5. No broker gets chosen because of an ad, a promotion, or a sign-up bonus.