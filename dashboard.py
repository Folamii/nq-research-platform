import html
import os
from datetime import date, datetime

import pandas as pd

import theme

from backtest import load_bars, run_orb, summarize

# ---- The frozen rules: these must match forward_test.py exactly ----
STOP_POINTS = 50
COST_POINTS = 1.0
RANGE_START = "09:30"
RANGE_END = "09:59"
WATCH_START = "10:00"
WATCH_END = "11:00"
FREEZE_AFTER = date(2026, 12, 4)
POINT_VALUE = 20
TRADES_NEEDED = 100        # from go_live_checklist.md
OUTPUT_FILE = "dashboard.html"

RULES_TEXT = (f"stop {STOP_POINTS}, cost {COST_POINTS}, "
              f"range {RANGE_START}-{RANGE_END}, watch {WATCH_START}-{WATCH_END}, "
              f"after {FREEZE_AFTER}")


CSS = """
:root{--night:#1a1046;--deep:#120a35;--line:#5a49ad;--ink:#f0ecff;--soft:#cbc2f2;--gold:#ffc857;--win:#4fe3e0;--loss:#ff7d9b}
*{box-sizing:border-box}html{background:var(--deep)}
body{margin:0;color:var(--ink);font:400 16px/1.55 Bahnschrift,"DIN Alternate","Segoe UI",sans-serif;
 background:radial-gradient(1000px 760px at 96% 40px,#c22fa8 0,transparent 68%),radial-gradient(1100px 760px at 0 260px,#2f55f0 0,transparent 70%),radial-gradient(900px 700px at 100% 1500px,#4a24b8 0,transparent 70%),radial-gradient(900px 700px at 0 2300px,#1f3fae 0,transparent 70%),linear-gradient(#2a1670,var(--deep) 1300px) no-repeat}
.wrap{max-width:1240px;margin:auto;padding:26px 28px 60px}
.top{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;color:var(--soft)}
.top strong{color:var(--ink);font-weight:600}a{color:var(--win)}
h1{font-size:clamp(32px,5.2vw,62px);line-height:1.04;font-weight:300;letter-spacing:-.02em;max-width:19ch;margin:44px 0 12px;text-wrap:balance}
h2{font-size:23px;font-weight:400;margin:0 0 4px}p{margin:0;max-width:72ch}.soft{color:var(--soft)}
.win{color:var(--win)}.loss{color:var(--loss)}.gold{color:var(--gold)}
.scope{overflow-x:auto;margin-top:22px}.scope svg{display:block;width:100%;min-width:680px;height:auto}
.day path{fill:none;stroke:var(--soft);stroke-width:1.5;opacity:.3}.day.w path{stroke:var(--win)}.day.l path{stroke:var(--loss)}.day .extra{display:none}
.day.on path{stroke-width:4;opacity:1}.day.on.f path{stroke:var(--ink)}.day.on .extra{display:block}
svg text{fill:var(--soft);font-size:14px}
.days{display:flex;gap:6px;flex-wrap:wrap;margin:14px 0 10px}
.days button{font:inherit;color:var(--ink);background:none;border:0;border-bottom:3px solid var(--line);padding:6px 10px;cursor:pointer;text-align:left;min-width:84px;line-height:1.3}
.days button span{display:block;font-variant-numeric:tabular-nums}.days button.w{border-color:var(--win)}.days button.l{border-color:var(--loss)}
.days button[aria-pressed=true]{background:var(--panel)}.days button:hover{background:var(--panel)}
:focus-visible{outline:2px solid var(--gold);outline-offset:2px}#story{min-height:3.1em}
section{margin-top:58px}.cells{display:grid;grid-template-columns:repeat(50,1fr);gap:4px;margin:16px 0 12px}
.cells i{height:26px;border:1px solid var(--line);border-radius:2px}.cells .w{background:var(--win);border-color:var(--win)}.cells .l{background:var(--loss);border-color:var(--loss)}
.pair{display:grid;grid-template-columns:1.15fr 1fr;gap:56px}
.gate{display:grid;grid-template-columns:20px 1fr auto;gap:2px 12px;padding:11px 0;border-top:1px solid var(--line)}
.gate b{font-weight:600}.gate .soft{grid-column:2/4;font-size:14px}.ring{width:14px;height:14px;border-radius:50%;border:2px solid var(--loss);margin-top:5px}
.ring.ok{background:var(--win);border-color:var(--win)}.ring.you{border-color:var(--gold)}
table{border-collapse:collapse;width:100%;margin-top:12px;font-variant-numeric:tabular-nums}th{font-weight:400;color:var(--soft)}
th,td{text-align:left;padding:8px 12px 8px 0;border-top:1px solid var(--line)}th:last-child,td:last-child{text-align:right;padding-right:0}
details{margin-top:14px;border-top:1px solid var(--line);padding-top:12px}summary{cursor:pointer;font-size:18px}
pre{white-space:pre-wrap;font:inherit;font-size:15px;color:var(--soft);max-width:80ch}
@media(max-width:860px){.pair{grid-template-columns:1fr;gap:44px}.cells{grid-template-columns:repeat(20,1fr)}.wrap{padding:20px 16px 40px}}
""" + theme.SKIN


def pts(value):
    return f"{value:+,.0f}" if abs(value) >= 100 else f"{value:+,.1f}"


def tone(row):
    """w = winning day, l = losing day, f = no trade."""
    return "f" if row.side not in ("long", "short") else "w" if row.points > 0 else "l"


# ---- Run the frozen rules on all data ----
bars = load_bars("nq_1m.csv")
table = run_orb(bars, stop_points=STOP_POINTS, cost_points=COST_POINTS,
                range_start=RANGE_START, range_end=RANGE_END,
                watch_start=WATCH_START, watch_end=WATCH_END)
forward = table[table["date"] > FREEZE_AFTER]
history = table[table["date"] <= FREEZE_AFTER]
stats, old = summarize(forward), summarize(history)

# ---- Check that the rules still match the forward log ----
rules_ok, rules_note = True, "The rules still match the forward log."
if os.path.exists("forward_log.csv"):
    if pd.read_csv("forward_log.csv")["rules"].iloc[-1] != RULES_TEXT:
        rules_ok, rules_note = False, "Warning: the rules differ from the last forward-log entry."
else:
    rules_note = "There is no forward log yet."

# ---- Centerpiece: each morning drawn against its own opening range ----
W, H, LEFT, RIGHT = 1200, 540, 8, 1192
TOP, BOTTOM = 1.4, -0.4          # the range itself runs from 0 to 1; widened below to fit every line


def px(minute):
    return LEFT + minute / 90 * (RIGHT - LEFT)


def py(level):
    return 34 + (TOP - min(TOP, max(BOTTOM, level))) / (TOP - BOTTOM) * (H - 70)


shapes, buttons, stories = [], [], []
session = bars.between_time(RANGE_START, WATCH_END)
shown = forward.tail(14)
for d in shown["date"]:
    day = session[session.index.date == d]
    opening = day.between_time(RANGE_START, RANGE_END)
    if len(opening) and opening["High"].max() > opening["Low"].min():
        level = (day["Close"] - opening["Low"].min()) / (opening["High"].max() - opening["Low"].min())
        TOP, BOTTOM = min(4, max(TOP, level.max() + .12)), max(-3, min(BOTTOM, level.min() - .12))
for number, row in enumerate(shown.itertuples()):
    day = session[session.index.date == row.date]
    opening = day.between_time(RANGE_START, RANGE_END)
    if opening.empty or row.side == "incomplete":
        continue
    low, size = opening["Low"].min(), opening["High"].max() - opening["Low"].min()
    size = size or 1
    minute = [(t.hour * 60 + t.minute) - 570 for t in day.index]
    line = "M" + " L".join(f"{px(m):.1f},{py((c - low) / size):.1f}" for m, c in zip(minute, day["Close"]))
    extra, name = "", f"{row.date:%A, %B} {row.date.day}"
    story = f"{name}: price never left the range, so there was no trade."
    if row.side == "skipped":
        story = f"{name}: one minute broke both sides, so the day was skipped."
    if row.side in ("long", "short"):
        sign = 1 if row.side == "long" else -1
        hour, mins = map(int, row.entry_time_CT.split(":"))
        start, edge = (hour + 1) * 60 + mins - 570, 1.0 if sign == 1 else 0.0
        stop, end = edge - sign * STOP_POINTS / size, 90
        if row.exit == "stop":
            later = day[[m > start for m in minute]]
            hit = later["Low"] <= low + stop * size if sign == 1 else later["High"] >= low + stop * size
            if hit.any():
                first = hit.idxmax()
                end = first.hour * 60 + first.minute - 570
        out = edge + sign * (row.points + COST_POINTS) / size
        color = "var(--win)" if row.points > 0 else "var(--loss)"
        extra = (f"<line x1='{px(start):.1f}' x2='{RIGHT}' y1='{py(stop):.1f}' y2='{py(stop):.1f}' stroke='var(--loss)' stroke-dasharray='3 6'/>"
                 f"<text x='{RIGHT}' y='{py(stop) + (18 if sign == 1 else -8):.1f}' text-anchor='end'>stop</text>"
                 f"<circle cx='{px(start):.1f}' cy='{py(edge):.1f}' r='7' fill='var(--night)' stroke='var(--ink)' stroke-width='3'/>"
                 f"<circle cx='{px(end):.1f}' cy='{py(out):.1f}' r='7' fill='{color}'/>")
        how = "hit its stop" if row.exit == "stop" else "was closed at 10:00"
        story = (f"{name}: went {row.side} at {hour}:{mins:02d}, then {how}. "
                 f"Result: {pts(row.points)} points. The range was {size:,.0f} points tall.")
    t = tone(row)
    shapes.append(f"<g class='day {t}' data-n='{number}'><path d='{line}'/><g class='extra'>{extra}</g></g>")
    buttons.append(f"<button class='{t}' data-n='{number}' data-story='{html.escape(story, True)}' aria-pressed='false'>"
                   f"{row.date:%b} {row.date.day}<span>{pts(row.points) if t != 'f' else 'no trade'}</span></button>")

if shapes:
    scope = f"""<div class="scope"><svg viewBox="0 0 {W} {H}" role="img" aria-label="Recent mornings drawn against their opening range">
<defs><linearGradient id="g"><stop stop-color="var(--accent)"/><stop offset="1" stop-color="var(--accent)"/></linearGradient><linearGradient id="fade"><stop stop-color="var(--accent)" stop-opacity=".28"/><stop offset="1" stop-color="var(--accent)" stop-opacity="0"/></linearGradient></defs>
<rect x="{px(0)}" y="{py(1):.1f}" width="{px(30) - px(0):.1f}" height="{py(0) - py(1):.1f}" fill="url(#g)" opacity=".5"/>
<rect x="{px(30)}" y="{py(1):.1f}" width="{RIGHT - px(30):.1f}" height="{py(0) - py(1):.1f}" fill="url(#fade)"/>
<path d="M{LEFT},{py(1):.1f}H{RIGHT}M{LEFT},{py(0):.1f}H{RIGHT}" stroke="var(--gold)" stroke-width="2"/>
<path d="M{px(30)},30V{H - 34}" stroke="var(--soft)" opacity=".5"/>
<text x="{LEFT}" y="20">The opening range forms</text><text x="{px(30) + 8:.0f}" y="20">The bot trades the first break</text>
<text x="{px(15):.0f}" y="{py(1) - 9:.1f}" text-anchor="middle">range high</text><text x="{px(15):.0f}" y="{py(0) + 21:.1f}" text-anchor="middle">range low</text>
{''.join(shapes)}
<text x="{LEFT}" y="{H - 8}">8:30 am</text><text x="{px(30) + 8:.0f}" y="{H - 8}">9:00</text><text x="{px(60):.0f}" y="{H - 8}" text-anchor="middle">9:30</text><text x="{RIGHT}" y="{H - 8}" text-anchor="end">10:00 Central</text>
</svg></div><div class="days">{''.join(buttons)}</div><p id="story" aria-live="polite"></p>"""
else:
    scope = "<p class='soft'>The first new morning will appear here after the daily routine runs.</p>"

# ---- Headline, progress and running total ----
n, total = stats["trades"], float(stats["total_points"])
trades = forward[forward["side"].isin(["long", "short"])]
if n == 0:
    headline = "The forward test is waiting for its first trade."
else:
    word = "down" if total < 0 else "up"
    headline = (f"{n} trade{'s' if n != 1 else ''} in, the breakout is "
                f"<span class='{'loss' if total < 0 else 'win'}'>{word} {abs(total):,.0f} points.</span>")
cells = "".join(f"<i class='{'w' if p > 0 else 'l'}'></i>" for p in trades["points"][:TRADES_NEEDED])
cells += "<i></i>" * max(0, TRADES_NEEDED - n)
wins = int((trades["points"] > 0).sum())


def total_line(points):
    """A running total, always with its zero line so a loss can't be mistaken for a gain."""
    if len(points) == 0:
        return "<p class='soft'>No trades yet.</p>"
    run = [0.0]
    for p in points:
        run.append(run[-1] + p)
    lo, hi = min(run), max(run)
    x = lambda i: 4 + i / (len(run) - 1) * 470
    y = lambda v: 16 + (hi - v) / ((hi - lo) or 1) * 208
    line = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(run))
    color = "var(--win)" if run[-1] > 0 else "var(--loss)"
    zero = "" if abs(y(run[-1]) - y(0)) < 18 else f"<text x='484' y='{y(0) + 5:.1f}'>zero</text>"
    return (f"<svg viewBox='0 0 560 240' width='100%' role='img' aria-label='Running total, now {run[-1]:+,.1f} points'>"
            f"<path d='M4,{y(0):.1f}H474' stroke='var(--soft)' stroke-dasharray='3 6'/>{zero}"
            f"<polyline points='{line}' fill='none' stroke='{color}' stroke-width='3' stroke-linejoin='round'/>"
            f"<circle cx='{x(len(run) - 1):.1f}' cy='{y(run[-1]):.1f}' r='6' fill='{color}'/>"
            f"<text x='484' y='{y(run[-1]) + 5:.1f}' style='fill:{color}'>{pts(run[-1])}</text></svg>")


# ---- The 7 gates ----
if os.path.exists("gates.csv"):
    gates = pd.read_csv("gates.csv")
    passed = int((gates["result"] == "PASS").sum())
    gate_title = f"{passed} of {len(gates)} strategy gates passed"
    looks = {"PASS": ("ok", "Passed"), "FAIL": ("", "Failed")}
    gate_rows = ""
    for g in gates.itertuples():
        ring, label = looks.get(g.result, ("you", "Needs you"))
        gate_rows += (f"<div class='gate'><span class='ring {ring}'></span><b>{html.escape(g.gate.split('. ', 1)[-1])}</b>"
                      f"<span>{label}</span><span class='soft'>{html.escape(str(g.detail))}</span></div>")
    gate_rows += "<p class='soft' style='margin-top:12px'>The gates use stricter fills than the totals on this page.</p>"
else:
    gate_title, gate_rows = "Strategy gates", "<p class='soft'>Run python gates.py to fill this in.</p>"

# ---- Table, data health, notes ----
rows = ""
for r in forward.iloc[::-1].itertuples():
    t = tone(r)
    end = {"stop": "Hit its stop", "time": "Closed at 10:00"}.get(r.exit, "")
    side = {"long": "Long", "short": "Short", "none": "No breakout", "skipped": "Both sides broke",
            "incomplete": "Missing prices"}.get(r.side, r.side)
    result = f"<span class='{'win' if t == 'w' else 'loss'}'>{r.points:+,.2f}</span>" if t != "f" else "0"
    rows += f"<tr><td>{r.date:%a %b} {r.date.day}</td><td>{side}</td><td>{r.entry_time_CT}</td><td>{end}</td><td>{result}</td></tr>"
last_bar = bars.index[-1].tz_convert("America/Chicago")
days_old = (date.today() - last_bar.date()).days
fresh = f"Prices run through {last_bar:%b} {last_bar.day}."
if days_old > 4:
    fresh = f"<span class='loss'>Prices are {days_old} days old. Run python update_nq.py.</span>"
missing = int((table["side"] == "incomplete").sum())
notes = "No notes yet."
if os.path.exists("hypotheses.md"):
    with open("hypotheses.md", encoding="utf-8") as f:
        notes = html.escape(f.read())
now = datetime.now()

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="600"><title>NQ Research Dashboard</title><style>{CSS}</style></head>
<body><div class="wrap">
{theme.menu("Research")}
<div class="top" style="margin-top:14px"><strong>NQ Research Dashboard</strong><span>{fresh} Updated {now:%b} {now.day} at {now:%I:%M %p}.</span></div>
<main>
<h1>{headline}</h1>
<p class="soft">Each line is one real morning, stretched so every opening range is the same height. Pick a day to see its trade.</p>
{scope}
<section><h2>{n} of {TRADES_NEEDED} trades toward a verdict</h2>
<p class="soft">{wins} won and {n - wins} lost. {'It is too early to judge the strategy.' if n < TRADES_NEEDED else 'There are now enough trades to judge it.'}</p>
<div class="cells" role="img" aria-label="{wins} wins and {n - wins} losses out of {TRADES_NEEDED} needed">{cells}</div>
<p class="soft">Rules locked on {FREEZE_AFTER:%b} {FREEZE_AFTER.day}: {STOP_POINTS}-point stop, {COST_POINTS:g}-point cost, closed by 10:00 am. <span class="{'' if rules_ok else 'loss'}">{rules_note}</span></p></section>
<section class="pair"><div><h2>{gate_title}</h2><div style="margin-top:12px">{gate_rows}</div></div>
<div><h2>Running total</h2><p class="soft">Points after costs, forward test only. One NQ point is $20, or $2 on a micro.</p><div style="margin-top:14px">{total_line(trades["points"].tolist())}</div>
<p style="margin-top:14px">Average win {pts(float(stats["avg_win"]))}, average loss {pts(float(stats["avg_loss"]))}. Longest losing streak: {stats["worst_streak"]}.</p></div></section>
<section><h2>Every forward morning</h2>
<table><thead><tr><th>Day</th><th>Trade</th><th>Entry</th><th>Exit</th><th>Points</th></tr></thead><tbody>{rows or "<tr><td colspan='5'>None yet.</td></tr>"}</tbody></table></section>
<section><h2>Background</h2>
<details><summary>Older mornings used to design the rules</summary><p class="soft" style="margin:10px 0">These helped choose the rules, so they prove nothing. {old["trades"]} trades, {old["win_rate"]}% won, {pts(float(old["total_points"]))} points.</p>
<div style="max-width:560px">{total_line(history[history["side"].isin(["long", "short"])]["points"].tolist())}</div></details>
<details><summary>Research notes</summary><pre>{notes}</pre></details>
<details><summary>Data health</summary><p class="soft" style="margin-top:10px">{len(bars):,} one-minute prices. The newest is from {last_bar:%b} {last_bar.day} at {last_bar:%I:%M %p} Central. {missing} morning{'s' if missing != 1 else ''} had missing prices.</p></details></section>
</main></div>
<script>
const days=[...document.querySelectorAll('.days button')],lines=document.querySelectorAll('.day'),story=document.getElementById('story');
function show(b){{days.forEach(x=>x.setAttribute('aria-pressed',x===b));lines.forEach(g=>{{const on=g.dataset.n===b.dataset.n;g.classList.toggle('on',on);if(on)g.parentNode.appendChild(g)}});story.textContent=b.dataset.story}}
days.forEach(b=>b.addEventListener('click',()=>show(b)));if(days.length)show(days[days.length-1]);
</script></body></html>
"""

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(page)
print("Dashboard written to", os.path.abspath(OUTPUT_FILE))
