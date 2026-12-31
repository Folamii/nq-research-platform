"""
BACKUP IDEAS - five other strategies, tested on 2008 to 2019 only. See ideas.md.

    python ideas.py        run all five (after python archive_test.py --download)

It never opens 2020-2026. Those years are saved for the one-time check of a single final rule.
"""
import os
from datetime import date

import numpy as np
import pandas as pd

import archive_test as a

FIRST, LAST = date(2008, 1, 1), date(2019, 12, 31)
COST = 1.0                 # points for each trade, in and out
DISASTER = 0.01            # emergency stop 1% away, for ideas 1 and 5
MOVE_STOP = 0.0025         # stop for the unusual-move idea: 0.25%, about 70 points today
DAY = 390                  # minutes from 9:30 to 16:00 Eastern
T_NEEDED = 2.6             # stricter than the usual 2.0, because five ideas get five chances to be lucky
YEARS_NEEDED = 8           # of 12


def trade(b, start, end, side, stop, target=None):
    """Enter at the open of minute `start`, leave by the close of minute `end - 1`. Returns points.
    If one minute touches both the stop and the target, the stop counts."""
    entry = b[start, 0]
    for m in range(start, end):
        o, h, l, c = b[m]
        if (l if side > 0 else -h) <= (stop if side > 0 else -stop):
            out = o if (o - stop) * side < 0 and m > start else stop     # a jump past the stop fills worse
            return (out - entry) * side - COST
        if target is not None and (h if side > 0 else -l) >= (target if side > 0 else -target):
            return (target - entry) * side - COST
    return (b[end - 1, 3] - entry) * side - COST


def last_half_hour(b, prev, past):
    """If the market is up from yesterday's close to 10:00, buy at 15:30. If down, short. Out at 16:00."""
    side = np.sign(b[29, 3] - prev)
    if side == 0:
        return []
    return [trade(b, 360, DAY, side, b[360, 0] * (1 - side * DISASTER))]


def unusual_day(b, prev, past, skip=(), stop=MOVE_STOP):
    """The all-day rule, minute by minute. Works on a whole day or on the minutes so far, so the
    practice bot (allday_bot.py) and this test always agree. Returns (finished trades, open trade, band)."""
    done, pos, band = [], None, []
    if len(past) < 14 or len(b) == 0:
        return done, pos, band
    high, low = max(b[0, 0], prev), min(b[0, 0], prev)

    def close(m, price, why):
        done.append({**pos, "out": m, "exit": price, "why": why, "points": (price - pos["entry"]) * pos["side"] - COST})

    for m in range(30, len(b) + 1):
        if m % 30 == 0:
            now = b[m - 1, 3]
            if m == DAY:
                if pos:
                    close(m, now, "Day over")
                    pos = None
                break
            normal = np.mean([p[m - 1] for p in past[-14:]])
            up, down = high * (1 + normal), low * (1 - normal)
            band.append((m, up, down))
            want = 1 if now > up else -1 if now < down else 0
            if m < len(b):                                  # act at the open of the next minute
                if pos and want != pos["side"]:
                    close(m, b[m, 0], "Back to normal")
                    pos = None
                if want and not pos and m not in skip:
                    pos = {"side": want, "in": m, "entry": b[m, 0], "stop": b[m, 0] * (1 - want * stop)}
        if m < len(b) and pos:
            o, h, l, c = b[m]
            if (l <= pos["stop"]) if pos["side"] > 0 else (h >= pos["stop"]):
                worse = min(o, pos["stop"]) if pos["side"] > 0 else max(o, pos["stop"])
                close(m, worse if m > pos["in"] else pos["stop"], "Hit its stop")
                pos = None
    return done, pos, band


def unusual_move(b, prev, past):
    """Every half hour from 10:00, join a move that is bigger than normal for that time of day.
    Leave when it stops being unusual, at a 0.25% stop, or at 16:00."""
    return [t["points"] for t in unusual_day(b, prev, past)[0]]


def unusual_move_wide(b, prev, past):
    """The same, with a 1% stop. Grok called 0.25% too tight for NQ; this lets the data decide."""
    return [t["points"] for t in unusual_day(b, prev, past, stop=DISASTER)[0]]


def follow_the_gap(b, prev, past):
    """If NQ opens 0.5% or more away from yesterday's close, trade in that direction from 9:31.
    Stop halfway back to yesterday's close. Out at 11:00."""
    gap = b[0, 0] - prev
    if abs(gap) < prev * 0.005:
        return []
    side = np.sign(gap)
    stop = prev + gap / 2
    if (b[1, 0] - stop) * side <= 0:
        return []
    return [trade(b, 1, 90, side, stop)]


def failed_breakout(b, prev, past):
    """After 10:00, price breaks the 9:30-9:59 range but a minute closes back inside by 10:45.
    Trade back across the range. Stop at the furthest point of the failed break. Out at 11:30."""
    high, low = b[:30, 1].max(), b[:30, 2].min()
    side, extreme = 0, 0.0
    for m in range(30, 75):
        o, h, l, c = b[m]
        if side == 0:
            if h > high and l < low:
                return []
            side, extreme = (-1, h) if h > high else (1, l) if l < low else (0, 0.0)
        elif side < 0:
            extreme = max(extreme, h)
        else:
            extreme = min(extreme, l)
        if side and low < c < high:
            target = low if side < 0 else high
            entry = b[m + 1, 0]
            if (target - entry) * side <= 0 or (entry - extreme) * side <= 0:
                return []
            return [trade(b, m + 1, 120, side, extreme, target)]
    return []


IDEAS = {"1. Last half hour": last_half_hour, "2. Unusual move": unusual_move,
         "3. Follow the gap": follow_the_gap, "4. Failed breakout": failed_breakout,
         "5. Unusual move, wide stop": unusual_move_wide}


def full_days(folder=a.FOLDER):
    """(date, prices, yesterday's 16:00 close) for each complete day. Short or patchy days are skipped."""
    days, closes, last = [], {}, None
    for year in range(FIRST.year, LAST.year + 1):
        path = os.path.join(folder, f"nq_{year}.parquet")
        if not os.path.exists(path):
            raise SystemExit(f"The prices for {year} are missing. Run: python archive_test.py --download")
        table = pd.read_parquet(path)
        ts = pd.to_datetime(table["timestamp"])
        if ts.dt.tz is not None:
            ts = ts.dt.tz_convert("America/New_York").dt.tz_localize(None)
        slot = (ts.dt.hour * 60 + ts.dt.minute - 570).to_numpy()
        keep = (slot >= 0) & (slot < DAY)
        names, row = np.unique(ts.dt.normalize().to_numpy()[keep], return_inverse=True)
        block = np.full((len(names), DAY, 4), np.nan)
        block[row, slot[keep]] = table[["open", "high", "low", "close"]].to_numpy(float)[keep]
        for name, b in zip(names, block):
            d = pd.Timestamp(name).date()
            if not FIRST <= d <= LAST or d.weekday() > 4:
                continue
            have = ~np.isnan(b[:, 3])
            if have.sum() >= 380 and have[0] and have[-1]:
                for m in np.nonzero(~have)[0]:          # a minute with no trades: price stood still
                    b[m] = b[m - 1, 3]
                if last and (d - last[0]).days <= 5:
                    days.append((d, b, last[1]))
                last = (d, b[-1, 3])
            else:
                last = None                             # don't measure a gap across a missing day
    return days


def results(days):
    out, past = {k: [] for k in IDEAS}, []
    for d, b, prev in days:
        for name, rule in IDEAS.items():
            out[name] += [(d, p, p / b[0, 0] * 100) for p in rule(b, prev, past)]
        past = past[-13:] + [np.abs(b[:, 3] / b[0, 0] - 1)]
    return {k: pd.DataFrame(v, columns=["date", "points", "percent"]) for k, v in out.items()}


def grade(t):
    """Judged in percent, because NQ was about four times smaller in 2008 than in 2019."""
    if len(t) < 100:
        return {"trades": len(t), "pass": False, "why": "too few trades"}
    daily = t.groupby("date")["percent"].sum()          # trades on one day move together: count them once
    yearly = t.groupby(pd.to_datetime(t["date"]).dt.year)["percent"].sum()
    halves = [t.loc[[d.year <= 2013 for d in t["date"]], "percent"].sum(),
              t.loc[[d.year > 2013 for d in t["date"]], "percent"].sum()]
    score = daily.mean() / (daily.std(ddof=1) / np.sqrt(len(daily)))
    g = {"trades": len(t), "wins": (t["points"] > 0).mean() * 100, "average": t["percent"].mean(),
         "points": t["points"].mean(), "t": score, "years": int((yearly > 0).sum()), "of": len(yearly),
         "best_gone": np.sort(t["percent"])[: int(len(t) * .95)].sum()}
    why = []
    if score < T_NEEDED: why.append(f"could be luck (score {score:.1f}, needs {T_NEEDED})")
    if g["years"] < YEARS_NEEDED: why.append(f"good in only {g['years']} of {len(yearly)} years")
    if min(halves) <= 0: why.append("lost money in one half of the period")
    g.update({"pass": not why, "why": "; ".join(why) or "passed all three marks"})
    return g


def main(folder=a.FOLDER, save="ideas_results.csv"):
    if os.path.dirname(os.path.abspath(__file__)) and save == "ideas_results.csv":
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
    days = full_days(folder)
    print(f"{len(days):,} full trading days, {days[0][0]} to {days[-1][0]}\n")
    rows = []
    for name, t in results(days).items():
        g = grade(t)
        rows.append({"idea": name, **g})
        print(f"{'PASS' if g['pass'] else 'FAIL'}  {name}: {g['why']}")
        if "t" in g:
            print(f"      {g['trades']:,} trades, {g['wins']:.0f}% won, average {g['average']:+.3f}% "
                  f"({g['points']:+.2f} points). Without its best 5%: {g['best_gone']:+.0f}%")
    pd.DataFrame(rows).to_csv(save, index=False)
    winners = [r["idea"] for r in rows if r["pass"]]
    print("\nPassed:", ", ".join(winners) if winners else "none. That is a real answer, not a broken test.")
    print("Next: bring this to Claude. Pick at most one rule and write it in archive_test_plan.md BEFORE using the one check.")
    return rows


if __name__ == "__main__":
    main()
