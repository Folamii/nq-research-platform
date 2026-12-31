"""
THE 7 GATES - does the strategy deserve money? Every gate must say PASS.
Run:  python gates.py        Writes gates.csv and adds a line to gates_history.csv.
"""
import os
from datetime import date, datetime

import numpy as np
import pandas as pd

import nq_bot
from backtest import load_bars, run_orb

FREEZE_AFTER = date(2026, 12, 4)      # only later mornings are truly unseen
TRADES_NEEDED = 100
RUNS = 5000


def day_of(trades):
    return pd.to_datetime(trades["entry_time_CT"]).dt.date


def with_settings(bars, **changes):
    """Replay with a few bot settings changed, then put them back."""
    old = {k: getattr(nq_bot, k) for k in changes}
    try:
        for k, v in changes.items():
            setattr(nq_bot, k, v)
        return nq_bot.replay(bars, risk_limits=False)[0]
    finally:
        for k, v in old.items():
            setattr(nq_bot, k, v)


def random_entries(bars, days, rng):
    """Same days, same stop, same exit time and costs, but a random minute and direction."""
    menu = []
    for d in days:
        w = bars[bars.index.date == d].between_time(nq_bot.WATCH_START, nq_bot.WATCH_END)
        o, h, l, c = (w[x].to_numpy() for x in ("Open", "High", "Low", "Close"))
        options = []
        for i in range(len(w) - 1):
            for sign in (1, -1):
                worst = (o[i] - l[i:]) if sign == 1 else (h[i:] - o[i])
                hit = (worst >= nq_bot.STOP_POINTS).any()
                points = -nq_bot.STOP_POINTS if hit else (c[-1] - o[i]) * sign
                options.append(points - 2 * nq_bot.SLIP_POINTS)
        menu.append(np.array(options) * nq_bot.POINT_VALUE - nq_bot.FEES_ROUND_TRIP)
    return sum(rng.choice(m, RUNS) for m in menu)


def run(bars, seed=7):
    rng = np.random.default_rng(seed)
    rows = []
    add = lambda gate, result, detail: rows.append({"gate": gate, "result": result, "detail": detail})
    verdict = lambda ok: "PASS" if ok else "FAIL"

    trades = nq_bot.replay(bars, risk_limits=False)[0]
    pnl = trades["pnl"].to_numpy()
    unseen = trades[day_of(trades) > FREEZE_AFTER]

    # 1. Reason
    add("1. Reason", "NEEDS YOU", "Write in playbook.md who loses when this wins, and why they keep doing it")

    # 2. Costs, doubled
    double = with_settings(bars, FEES_ROUND_TRIP=2 * nq_bot.FEES_ROUND_TRIP, SLIP_POINTS=2 * nq_bot.SLIP_POINTS)
    add("2. Double costs", verdict(double["pnl"].sum() > 0),
        f"${double['pnl'].sum():+,.0f} with fees and slippage doubled ({len(double)} trades)")

    # 3. Unseen data
    add("3. Unseen data", verdict(unseen["pnl"].sum() > 0),
        f"${unseen['pnl'].sum():+,.0f} on {len(unseen)} trades after {FREEZE_AFTER}")

    # 4. Nearby settings. These only check for a cliff; never switch to the best one.
    near = {"stop 40": {"STOP_POINTS": 40.0}, "stop 60": {"STOP_POINTS": 60.0},
            "exit 10:45": {"WATCH_END": "10:45"},
            "range 25 min": {"RANGE_END": "09:54", "WATCH_START": "09:55", "NEEDED_OPEN_BARS": 23}}
    results = {k: with_settings(bars, **v)["pnl"].sum() for k, v in near.items()}
    add("4. Nearby settings", verdict(min(results.values()) > 0),
        ", ".join(f"{k}: ${v:+,.0f}" for k, v in results.items()))

    # 5. Luck: redraw the trades many times and look at the bad runs
    draws = rng.choice(pnl, (RUNS, TRADES_NEEDED)).cumsum(axis=1)
    path = np.hstack([np.zeros((RUNS, 1)), draws])
    falls = (np.maximum.accumulate(path, axis=1) - path).max(axis=1)
    worst, limit = np.percentile(falls, 95), nq_bot.START_BALANCE * nq_bot.KILL_DRAWDOWN
    loses = (draws[:, -1] <= 0).mean() * 100
    add("5. Luck check", verdict(worst < limit and loses < 5),
        f"1 run in 20 falls ${worst:,.0f} or more (limit ${limit:,.0f}); {loses:.0f}% of 100-trade runs lose money")

    # 6. Better than random entries and than simply buying
    days = sorted(set(day_of(trades)))
    beat = (random_entries(bars, days, rng) < pnl.sum()).mean() * 100
    hold = 0.0
    for d in days:
        w = bars[bars.index.date == d].between_time(nq_bot.WATCH_START, nq_bot.WATCH_END)
        hold += ((w["Close"].iloc[-1] - w["Open"].iloc[0] - 2 * nq_bot.SLIP_POINTS) * nq_bot.POINT_VALUE
                 - nq_bot.FEES_ROUND_TRIP)
    add("6. Beats random", verdict(beat >= 95 and pnl.sum() > hold),
        f"Better than {beat:.0f}% of random entries (needs 95%); just buying made ${hold:+,.0f}, this made ${pnl.sum():+,.0f}")

    # 7. Enough trades
    add("7. Enough trades", verdict(len(unseen) >= TRADES_NEEDED),
        f"{len(unseen)} of {TRADES_NEEDED} unseen trades")
    return pd.DataFrame(rows), trades


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    bars = load_bars("nq_1m.csv")
    gates, trades = run(bars)
    gates.to_csv("gates.csv", index=False)
    passed = int((gates["result"] == "PASS").sum())
    for g in gates.itertuples():
        print(f"{g.gate:<20} {g.result:<10} {g.detail}")
    print(f"\nPassed {passed} of 7.", "Not ready for real money." if passed < 7 else "Next: 4 weeks of paper trading.")

    # Compare with the older backtest, which can't see a stop hit in the entry minute
    old = run_orb(bars)
    old = old[old["side"].isin(["long", "short"])]
    unsure = trades["note"].str.contains("entry minute", na=False).sum()
    print(f"\nOld backtest: {old['points'].sum():+.1f} points on {len(old)} trades")
    print(f"Paper bot:    {trades['points'].sum() - len(trades) * nq_bot.FEES_ROUND_TRIP / nq_bot.POINT_VALUE:+.1f} "
          f"points on {len(trades)} trades, with stricter fills ({unsure} trades where the entry minute was unclear)")

    row = pd.DataFrame([{"run_time": datetime.now().strftime("%Y-%m-%d %H:%M"), "strategy": nq_bot.STRATEGY,
                         "passed": passed, "trades": len(trades), "pnl": round(trades["pnl"].sum(), 2)}])
    row.to_csv("gates_history.csv", mode="a", header=not os.path.exists("gates_history.csv"), index=False)


if __name__ == "__main__":
    main()
