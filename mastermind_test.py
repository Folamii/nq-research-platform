"""
Adds one filter at a time to "buy the weak close" on NQ. Plan and pass marks: mastermind_plan.md (in qqq-trading), written first.
    python mastermind_test.py          (run it in nq-research; needs vix_daily.csv)
"""
import os
import sys

import numpy as np
import pandas as pd

import final_exam
import free_test
import ideas
import weak_close_test as base

NAMES = {"fear": "A. Fear", "trend": "B. Long trend", "selling": "C. Real selling", "big": "D. Big day"}


def facts(days, vix):
    """For each day, what each filter says at 2:55. Only that day so far and earlier days are used."""
    rows = []
    for d, b, _ in days:
        seen = b[:base.CHECK]
        rows.append((d, seen[-1, 3], seen[:, 1].max() - seen[:, 2].min()))
    f = pd.DataFrame(rows, columns=["date", "price", "range"]).set_index("date")
    f["trend"] = f["price"] - f["price"].rolling(200).mean()
    f["selling"] = f["price"].shift() - f["price"]
    f["big"] = f["range"] - 1.2 * f["range"].rolling(20).mean().shift()
    v = (vix - vix.rolling(252).median()).dropna()
    when = np.searchsorted(v.index.to_numpy(), pd.to_datetime(f.index).to_numpy()) - 1        # the last VIX close BEFORE that day
    f["fear"] = np.where(when >= 0, v.to_numpy()[when], np.nan)
    return f


def nights(days, contract, f):
    t = base.nights(days, contract)
    t = t[t["ok"]].join(f[list(NAMES)], on="date")
    t["any"] = t["points"] / t["price"] * 100
    return t


def paid(h):
    """Percent after costs. The cost is paid on the first night of each hold."""
    new = ~h["date"].isin(set(h["until"]))
    return (h["points"] - np.where(new, base.COST, 0)) / h["price"] * 100


def worst(p):
    path = np.r_[0, p.cumsum()]
    return (np.maximum.accumulate(path) - path).max()


def compare(t, on):
    """`on` marks the nights the filter allows; nights where it can't be known yet are left out of both sides."""
    known = on.notna()
    t, on = t[known], on[known].astype(bool)
    weak = t["place"] < base.LIMIT
    old, new, skip = t[weak], t[weak & on], t[weak & ~on]
    a, b, c = paid(old), paid(new), paid(skip)
    yearly = [(b[[d.year == y for d in new["date"]]].mean(), c[[d.year == y for d in skip["date"]]].mean()) for y in sorted({d.year for d in old["date"]})]
    extra = b - t["any"].mean()
    return dict(nights=len(b), kept=len(b) / len(a), old=a.mean(), new=b.mean(), skip=c.mean(), any=t["any"].mean(), total_old=a.sum(), total=b.sum(),
                score=extra.mean() / b.std() * np.sqrt(len(b)), years=sum(x > (y if np.isfinite(y) else -1e9) for x, y in yearly), of=len(yearly),
                rest=np.sort(b)[:int(len(b) * .95)].sum(), worst_old=worst(a), worst=worst(b), wins=(b > 0).mean())


def marks(s):
    return [s["new"] >= s["old"] + .05, s["kept"] >= .5, s["score"] >= 2.7, s["years"] >= 7, s["rest"] > 0, s["worst"] <= s["worst_old"]]


def show(name, s, m):
    print(f"\n{name}: {'PASSED step 1' if all(m) else 'did not pass'} ({sum(m)} of 6: {' '.join('yes' if x else 'NO' for x in m)})")
    print(f"  Keeps {s['nights']} nights ({s['kept']:.0%}). Average night {s['new']:+.3f}% against {s['old']:+.3f}% for the base, {s['skip']:+.3f}% skipped, {s['any']:+.3f}% any night.")
    print(f"  Total {s['total']:+.1f}% against {s['total_old']:+.1f}%. Score over an ordinary night {s['score']:.2f}. Better in {s['years']} of {s['of']} years.")
    print(f"  Without its best 5%: {s['rest']:+.1f}%. Worst stretch {s['worst']:.1f}% against {s['worst_old']:.1f}%.")


def main():
    vix = pd.read_csv("vix_daily.csv", parse_dates=["DATE"]).set_index("DATE")["CLOSE"]
    early, late = base.load(), final_exam.load()
    f = facts(early[0] + late[0], vix)
    t = nights(*early, f)
    flags = lambda x, k: (x[k] > 0).where(x[k].notna()).astype(object)
    passed = []
    print("STEP 1: 2010 to 2019")
    for k, name in NAMES.items():
        s = compare(t, flags(t, k))
        m = marks(s)
        show(name, s, m)
        passed += [k] if all(m) else []
    if len(passed) > 1:
        both = lambda x: x[passed].gt(0).all(axis=1).where(x[passed].notna().all(axis=1)).astype(object)
        s = compare(t, both(t))
        show("E. " + " + ".join(passed), s, marks(s))
        passed = ["both"] if all(marks(s)) else passed
    if not passed:
        return print("\nNothing passed step 1. The base rule stays as it is, and step 2 is not run.")
    print("\nSTEP 2: 2020 to October 2026")
    t = nights(*late, f)
    for k in passed:
        s = compare(t, both(t) if k == "both" else flags(t, k))
        show(NAMES.get(k, "Combination"), s, marks(s))
        print("  STEP 2", "PASSED" if s["new"] > s["old"] and s["new"] > s["any"] else "FAILED")


if __name__ == "__main__":
    os.chdir(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
    main()
