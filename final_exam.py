"""
FINAL EXAM - idea 6, "buy the weak close", on 2020 to October 2026. It can be taken ONCE.

    python final_exam.py

It downloads the newer NQ prices from Databento (shows the price first, buys nothing unless you type yes),
then runs the exact rule from weak_close_test.py. The marks were written in archive_test_plan.md beforehand.
Running it again only shows the saved result.
"""
import json
import os
from datetime import date

import numpy as np
import pandas as pd

import free_test
import ideas
import weak_close_test as rule

FOLDER, RESULT = "exam_prices", "final_exam_RESULT.json"
FIRST, LAST = date(2020, 1, 1), date(2026, 10, 31)
YEARS = {y: (f"{y}-01-01", f"{y + 1}-01-01" if y < 2026 else "2026-11-01") for y in range(2020, 2027)}
SEEN = (date(2026, 4, 6), date(2026, 4, 10))            # the sample week that was already looked at


def tidy(df):
    ts = df.index.tz_convert("America/New_York").tz_localize(None)
    t = pd.DataFrame({"timestamp": ts, **{c: df[c].to_numpy(float) for c in ("open", "high", "low", "close")},
                      "volume": df["volume"].to_numpy(), "contract": df["instrument_id"].to_numpy()})
    return t[(ts >= pd.Timestamp(FIRST)) & (ts < pd.Timestamp(LAST) + pd.Timedelta(days=1))]


def download(client=None, ask=input, say=print):
    free_test.FOLDER, free_test.YEARS, free_test.tidy = FOLDER, YEARS, tidy
    return free_test.download(client, ask, say)


def load():
    ideas.FIRST, ideas.LAST = FIRST, LAST
    days, contract = ideas.full_days(FOLDER), {}
    for y in YEARS:
        c = pd.read_parquet(os.path.join(FOLDER, f"nq_{y}.parquet"), columns=["timestamp", "contract"])
        c = c[(c["timestamp"].dt.hour >= 10) & (c["timestamp"].dt.hour < 16)]
        contract.update(c.groupby(c["timestamp"].dt.date)["contract"].last().to_dict())
    return days, contract


def trades(h):
    """Back-to-back nights are one trade."""
    g = h.groupby(h["new"].cumsum())
    cost = rule.COST
    return pd.DataFrame({"start": g["date"].first(), "percent": g["percent"].sum(), "points": g["points"].sum() - cost})


def judge(t, h, seed=1):
    k = trades(h)
    by = h.groupby([d.year for d in h["date"]])["percent"].sum().reindex(range(2020, 2027), fill_value=0.0)
    _, score, beats, usual, _ = rule.judge(t, h, seed)
    rest = np.sort(k["percent"])[: int(np.floor(len(k) * .95))].sum()
    marks = {"At least 150 trades": len(k) >= 150,
             "Made money in total": k["percent"].sum() > 0,
             "Made money in at least 5 of 7 years": int((by > 0).sum()) >= 5,
             "Still made money without its best 5% of trades": rest > 0,
             "Average trade of at least 5 points": k["points"].mean() >= 5,
             "Score of 1.5 or higher": score >= 1.5,
             "Beat at least 90% of random nights": beats >= 90}
    path = np.r_[0, h["percent"].cumsum()]
    return {"trades": len(k), "nights": len(h), "years": {str(y): round(float(v), 2) for y, v in by.items()},
            "total": round(float(k["percent"].sum()), 2), "score": round(float(score), 2), "beats": round(float(beats), 1),
            "night": round(float(h["percent"].mean()), 4), "any_night": round(float(usual), 4), "points": round(float(k["points"].mean()), 1),
            "without_best": round(float(rest), 1), "worst_stretch": round(float((np.maximum.accumulate(path) - path).max()), 1),
            "worst_night": round(float(h["percent"].min()), 1), "deepest_dip": round(float((h["dip"] / h["price"]).min() * 100), 1),
            "marks": {n: bool(ok) for n, ok in marks.items()}, "passed": bool(all(marks.values()))}


def show(r, say=print):
    say(f"\nFINAL EXAM: buy the weak close, 2020 to October 2026. {r['trades']} trades, {r['nights']} nights held.\n")
    for y, v in r["years"].items():
        say(f"   {y}: {v:+.1f}%")
    say(f"   Total {r['total']:+.1f}%, score {r['score']:.2f}, average trade {r['points']:+.1f} points")
    say(f"   Average night held {r['night']:+.3f}%, any night {r['any_night']:+.3f}%. Beat {r['beats']:.1f}% of random tries.\n")
    for n, ok in r["marks"].items():
        say(f"   {'PASS' if ok else 'FAIL'}  {n}")
    say(f"\n   Without its best 5% of trades {r['without_best']:+.1f}%. Worst losing stretch {r['worst_stretch']}%, worst night {r['worst_night']}%, deepest dip {r['deepest_dip']}%.")
    say("\n" + ("IT PASSED. The next step is practice trading, not real money. Bring this to Claude." if r["passed"]
                else "IT DID NOT PASS. The rule is dropped, as written in archive_test_plan.md. Bring this to Claude."))


def exam(say=print):
    t = rule.nights(*load())
    inside = lambda c: t[c].between(*SEEN)
    t.loc[inside("date") | inside("until"), "ok"] = False
    r = judge(*rule.held(t))
    with open(RESULT + ".tmp", "w", encoding="utf-8") as f:
        json.dump(r, f, indent=1)
    os.replace(RESULT + ".tmp", RESULT)                 # saved before it is shown
    show(r, say)
    return r


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if os.path.exists(RESULT):
        print("The final exam was already taken. This is the saved result.")
        with open(RESULT, encoding="utf-8") as f:
            return show(json.load(f))
    if download():
        exam()


if __name__ == "__main__":
    main()
