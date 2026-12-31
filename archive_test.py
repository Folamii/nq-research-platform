"""
ARCHIVE TEST - runs archive_test_plan.md on NQ mornings from 2008 to 2026.

    python archive_test.py               show what to do next
    python archive_test.py --download    get the NQ prices (after buying the archive)
    python archive_test.py --build       test 2008-2019. Run it as often as you like.
    python archive_test.py --check       test 2020-2026. Works ONCE, ever.

Prices are saved in a folder named nq-archive in your user folder, not in OneDrive.
"""
import getpass
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime

import numpy as np
import pandas as pd

# ---- The rule in archive_test_plan.md ----
STOP_FRACTION = 0.20          # stop = 20% of the morning's opening range
COST = 1.0                    # points per trade
BUILD = (date(2008, 1, 1), date(2019, 12, 31))
CHECK = (date(2020, 1, 1), date(2026, 10, 31))
SEEN = (date(2026, 4, 6), date(2026, 4, 10))      # the free sample week, already looked at
# ---- Pass marks in the plan ----
MIN_TRADES, MIN_GOOD_YEARS, MIN_AVERAGE = 500, 5, 5.0

RULE = f"range 09:30-09:59, watch 10:00-11:00, stop {STOP_FRACTION:.0%} of range, cost {COST}, strict fills"
FOLDER = os.path.join(os.path.expanduser("~"), "nq-archive")
API = "https://marketparquet.com/api/v1/manifest/futures_1min"
YEARS = range(2008, 2027)
MINUTES = 91                  # 09:30 to 11:00
BUILD_FILE, CHECK_FILE, REPORT = "archive_build_result.json", "archive_check_USED.json", "archive_report.html"


# ============================================================================
# PRICES
# ============================================================================
def get(url, headers=None):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "nq-research", **(headers or {})}), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (401, 402, 403) and headers:
                sys.exit("The site refused the key. Check that you copied all of it and that the archive is paid for.")
            if attempt == 4:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 2 ** attempt)
        except OSError:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def nq_rows(data):
    t = pd.read_parquet(io.BytesIO(data))
    t = t[t["symbol"] == "NQ"]
    return t[["timestamp", "open", "high", "low", "close", "volume"]]


def download(folder=FOLDER, api=API, key=None, years=YEARS):
    os.makedirs(folder, exist_ok=True)
    print("Prices will be saved in", folder)
    key = key or getpass.getpass("Paste your MarketParquet key and press Enter (it stays invisible): ").strip()
    headers = {"Authorization": "Bearer " + key}
    for year in years:
        path = os.path.join(folder, f"nq_{year}.parquet")
        if os.path.exists(path):
            print(year, "already downloaded")
            continue
        listing = json.loads(get(f"{api}?start={year}-01-01&end={year}-12-31", headers))
        links = [f["download_url"] for f in listing.get("files") or []]
        if not links:
            sys.exit(f"No files were offered for {year}. The archive may not be active on your account yet.")
        with ThreadPoolExecutor(8) as pool:
            parts = [p for p in pool.map(lambda u: nq_rows(get(u)), links) if len(p)]
        table = pd.concat(parts).drop_duplicates("timestamp").sort_values("timestamp")
        table.to_parquet(path + ".tmp", index=False)
        os.replace(path + ".tmp", path)               # a half-finished year never counts as done
        print(f"{year}: {len(links)} files, {len(table):,} NQ minutes")
    print("All prices are here. Next: python archive_test.py --build")


def mornings(table):
    """Turn minute rows into one block per day: (days, 91 minutes, open/high/low/close). Gaps are NaN."""
    ts = pd.to_datetime(table["timestamp"])
    if ts.dt.tz is not None:
        ts = ts.dt.tz_convert("America/New_York").dt.tz_localize(None)
    slot = (ts.dt.hour * 60 + ts.dt.minute - 570).to_numpy()
    keep = (slot >= 0) & (slot < MINUTES)
    day, slot = ts.dt.normalize().to_numpy()[keep], slot[keep]
    days, row = np.unique(day, return_inverse=True)
    block = np.full((len(days), MINUTES, 4), np.nan)
    block[row, slot] = table[["open", "high", "low", "close"]].to_numpy(float)[keep]
    return [pd.Timestamp(d).date() for d in days], block


def load(first, last, folder=FOLDER):
    days, blocks = [], []
    for year in range(first.year, last.year + 1):
        path = os.path.join(folder, f"nq_{year}.parquet")
        if not os.path.exists(path):
            sys.exit(f"The prices for {year} are missing. Run: python archive_test.py --download")
        d, b = mornings(pd.read_parquet(path))
        days += d
        blocks.append(b)
    return days, np.concatenate(blocks)


# ============================================================================
# THE STRATEGY
# ============================================================================
def one_day(b, fraction, cost, strict=True, fixed=None):
    """One morning. Returns (side, points, range size). strict=False copies backtest.py exactly."""
    op, wa = b[:30], b[30:]
    op, wa = op[~np.isnan(op[:, 3])], wa[~np.isnan(wa[:, 3])]
    if len(op) < 28 or len(wa) < 58:
        return "incomplete", 0.0, 0.0
    high, low = op[:, 1].max(), op[:, 2].min()
    size = high - low
    hits = np.nonzero((wa[:, 1] > high) | (wa[:, 2] < low))[0]
    if not len(hits):
        return "none", 0.0, size
    i = hits[0]
    if wa[i, 1] > high and wa[i, 2] < low:
        return "skipped", 0.0, size
    s = 1 if wa[i, 1] > high else -1
    entry = high if s == 1 else low
    if strict:
        entry = max(entry, wa[i, 0]) if s == 1 else min(entry, wa[i, 0])
    stop = entry - s * (fixed or fraction * size)
    against = wa[:, 2] if s == 1 else wa[:, 1]              # the worst price of each minute
    later = np.nonzero((against[i if strict else i + 1:] - stop) * s <= 0)[0]
    out = wa[-1, 3]
    if len(later):
        j = later[0] + (i if strict else i + 1)
        out = stop
        if strict and j > i:                                # a jump past the stop fills worse
            out = min(stop, wa[j, 0]) if s == 1 else max(stop, wa[j, 0])
    return "long" if s == 1 else "short", (out - entry) * s - cost, size


def run(days, block, fraction=STOP_FRACTION, cost=COST, strict=True, fixed=None):
    rows = [(d, *one_day(b, fraction, cost, strict, fixed)) for d, b in zip(days, block) if d.weekday() < 5]
    return pd.DataFrame(rows, columns=["date", "side", "points", "range"])


def random_score(days, block, table, runs=2000):
    """How often do random entries, with the same stop, exit and cost, do worse than the rule?"""
    rng = np.random.default_rng(7)
    index = {d: i for i, d in enumerate(days)}
    total = np.zeros(runs)
    for r in table[table["side"].isin(["long", "short"])].itertuples():
        wa = block[index[r.date]][30:]
        wa = wa[~np.isnan(wa[:, 3])]
        stop, menu = STOP_FRACTION * r.range, []
        for i in range(len(wa) - 1):
            e = wa[i, 0]
            menu.append((-stop if wa[i:, 2].min() <= e - stop else wa[-1, 3] - e) - COST)
            menu.append((-stop if wa[i:, 1].max() >= e + stop else e - wa[-1, 3]) - COST)
        total += rng.choice(menu, runs)
    mine = table["points"].sum()
    return float((total < mine).mean() * 100)


def judge(table):
    p = table.loc[table["side"].isin(["long", "short"]), "points"].to_numpy()
    t = table[table["side"].isin(["long", "short"])]
    years = t.groupby(pd.to_datetime(t["date"]).dt.year)["points"].agg(["count", "sum", "mean"])
    trimmed = np.sort(p)[: len(p) - int(np.ceil(len(p) * .05))].sum() if len(p) else 0.0
    good = int((years["sum"] > 0).sum())
    marks = [("Enough trades", len(p) >= MIN_TRADES, f"{len(p)} (needs {MIN_TRADES})"),
             ("Makes money after costs", p.sum() > 0, f"{p.sum():+,.1f} points"),
             ("Good in most years", good >= MIN_GOOD_YEARS, f"{good} of {len(years)} years (needs {MIN_GOOD_YEARS})"),
             ("Still good without its best 5%", trimmed > 0, f"{trimmed:+,.1f} points"),
             ("Average trade is big enough", len(p) > 0 and p.mean() >= MIN_AVERAGE,
              f"{p.mean() if len(p) else 0:+.2f} points (needs {MIN_AVERAGE:.0f})")]
    return p, years, marks


# ============================================================================
# REPORT
# ============================================================================
def report(name, days, block, final):
    table = run(days, block)
    p, years, marks = judge(table)
    if not final:       # the plan's pass marks belong to 2020-2026; older prices were much smaller
        marks = [m for m in marks if m[0] in ("Makes money after costs", "Still good without its best 5%")]
    passed = all(ok for _, ok, _ in marks)
    beat = random_score(days, block, table)
    wins = (p > 0).mean() * 100 if len(p) else 0
    curve = np.concatenate([[0], p.cumsum()])
    drop = (np.maximum.accumulate(curve) - curve).max()
    error = p.std(ddof=1) / np.sqrt(len(p)) if len(p) > 1 else 0
    old = run(days, block, strict=False)["points"].sum()
    costs = {c: run(days, block, cost=c)["points"].sum() for c in (0.5, 2.0, 3.0)}
    side = table["side"].value_counts()

    print(f"\n{name}\nRule: {RULE}\n")
    for m, ok, detail in marks:
        print(f"  {'PASS' if ok else 'FAIL'}  {m}: {detail}")
    facts = [("Trades", f"{len(p):,}"), ("Win rate", f"{wins:.0f}%"),
             ("Average trade", f"{p.mean() if len(p) else 0:+.2f} points, give or take {2 * error:.2f}"),
             ("Worst drop from a high", f"{drop:,.0f} points (${drop * 2:,.0f} on 1 micro contract)"),
             ("Better than random entries", f"{beat:.0f}% of the time (95% or more is convincing)"),
             ("With cost 0.5 / 2 / 3 points", " / ".join(f"{v:+,.0f}" for v in costs.values())),
             ("With the old backtest's easy fills", f"{old:+,.0f} points"),
             ("Mornings without a trade", f"{side.get('none', 0)} no breakout, {side.get('skipped', 0)} both sides at once, "
                                          f"{side.get('incomplete', 0)} missing prices or holidays")]
    print()
    for k, v in facts:
        print(f"  {k}: {v}")
    print("\n  Year   Trades   Points   Average")
    for y, r in years.iterrows():
        print(f"  {y}   {int(r['count']):>6}   {r['sum']:>+6,.0f}   {r['mean']:>+7.2f}")
    if final:
        verdict = "PASSED every mark in the plan" if passed else "FAILED the plan"
    else:
        verdict = "Worth checking on 2020-2026" if passed and beat >= 95 else "Not convincing on 2008-2019"
    print("\nRESULT:", verdict)

    W, H = 900, 260
    x = np.linspace(0, W, len(curve))
    lo, hi = curve.min(), curve.max()
    y = lambda v: 10 + (hi - v) / ((hi - lo) or 1) * (H - 20)
    line = " ".join(f"{a:.1f},{y(b):.1f}" for a, b in zip(x, curve))
    row = lambda cells, tag="td": "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>"
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Archive test</title><style>
body{{font:15px/1.5 "Segoe UI",Arial,sans-serif;max-width:940px;margin:auto;padding:24px;color:#1d1f23}}
h1{{font-size:24px;margin:0}}h2{{font-size:17px;margin:28px 0 6px}}p{{margin:4px 0}}.v{{font-size:20px;font-weight:600}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}td,th{{text-align:left;padding:5px 10px;border-bottom:1px solid #e1e4e8}}
svg{{width:100%;height:auto;border:1px solid #e1e4e8}}</style>
<h1>{name}</h1><p>{RULE}. Made {datetime.now():%Y-%m-%d %H:%M}.</p><p class="v">{verdict}</p>
<h2>Marks</h2><table>{''.join(row(['Pass' if ok else 'Fail', m, d]) for m, ok, d in marks)}</table>
<h2>Running total in points</h2><svg viewBox="0 0 {W} {H}" role="img" aria-label="Running total, ending at {curve[-1]:+,.0f} points">
<line x1="0" x2="{W}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="#999" stroke-dasharray="4 4"/>
<polyline points="{line}" fill="none" stroke="#2563eb" stroke-width="2"/></svg>
<p>From {lo:+,.0f} at its lowest to {hi:+,.0f} at its highest. The dashed line is zero.</p>
<h2>Details</h2><table>{''.join(row(x) for x in facts)}</table>
<h2>By year</h2><table>{row(['Year', 'Trades', 'Points', 'Average'], 'th')}{''.join(row([i, int(r['count']), f"{r['sum']:+,.0f}", f"{r['mean']:+.2f}"]) for i, r in years.iterrows())}</table></html>""")
    print("Full report:", os.path.abspath(REPORT))
    return {"when": datetime.now().strftime("%Y-%m-%d %H:%M"), "rule": RULE, "result": verdict,
            "trades": len(p), "points": round(float(p.sum()), 1), "better_than_random": round(beat, 1)}


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def build(folder=FOLDER):
    days, block = load(*BUILD, folder)
    save(BUILD_FILE, report("BUILD period, 2008 to 2019", days, block, final=False))


def check(folder=FOLDER, ask=input):
    if os.path.exists(CHECK_FILE):
        with open(CHECK_FILE, encoding="utf-8") as f:
            print("The one check was already used:\n", f.read())
        return print("A new idea now has to prove itself on live practice mornings. See archive_test_plan.md.")
    if not os.path.exists(BUILD_FILE):
        return print("Run the build test first: python archive_test.py --build")
    with open(BUILD_FILE, encoding="utf-8") as f:
        b = json.load(f)
    if b["rule"] != RULE:
        return print("The rule changed since the build test. Run --build again and update the plan first.")
    days, block = load(*CHECK, folder)                # find missing files before using up the one try
    keep = [i for i, d in enumerate(days) if CHECK[0] <= d <= CHECK[1] and not SEEN[0] <= d <= SEEN[1]]
    print("Build result was:", b["result"])
    print("This can only be done once. If the build result was not convincing, change the idea first.")
    if ask("Type USE MY ONE CHECK to go ahead: ").strip() != "USE MY ONE CHECK":
        return print("Stopped. Your one check is still unused.")
    save(CHECK_FILE, {"when": datetime.now().strftime("%Y-%m-%d %H:%M"), "rule": RULE, "result": "started"})
    save(CHECK_FILE, report("CHECK period, 2020 to October 2026", [days[i] for i in keep], block[keep], final=True))


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if "--download" in sys.argv:
        download()
    elif "--build" in sys.argv:
        build()
    elif "--check" in sys.argv:
        check()
    else:
        have = [y for y in YEARS if os.path.exists(os.path.join(FOLDER, f"nq_{y}.parquet"))]
        print(f"Prices: {len(have)} of {len(YEARS)} years downloaded")
        print("Build test (2008-2019):", "done" if os.path.exists(BUILD_FILE) else "not run")
        print("One-time check (2020-2026):", "USED" if os.path.exists(CHECK_FILE) else "not used")
        print("Next:", "buy the archive at marketparquet.com, then python archive_test.py --download"
              if len(have) < len(YEARS) else "python archive_test.py --build" if not os.path.exists(BUILD_FILE)
              else "read archive_report.html before deciding on --check")


if __name__ == "__main__":
    main()
