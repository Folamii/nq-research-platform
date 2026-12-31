"""Draws the pages for nq_bot.py and allday_bot.py. Display only: nothing here can affect a trade."""
import html
import json
import os
from datetime import datetime

import pandas as pd

import theme

CSS = """
:root{--deep:#120a35;--line:#5a49ad;--ink:#f0ecff;--soft:#cbc2f2;--gold:#ffc857;--win:#4fe3e0;--loss:#ff7d9b}
*{box-sizing:border-box}html{background:var(--deep)}
body{margin:0;color:var(--ink);font:400 16px/1.55 Bahnschrift,"DIN Alternate","Segoe UI",sans-serif;
 background:radial-gradient(1000px 760px at 96% 40px,#c22fa8 0,transparent 68%),radial-gradient(1100px 760px at 0 260px,#2f55f0 0,transparent 70%),radial-gradient(900px 700px at 100% 1400px,#4a24b8 0,transparent 70%),linear-gradient(#2a1670,var(--deep) 1300px) no-repeat}
.wrap{max-width:1240px;margin:auto;padding:26px 28px 60px}
a{color:var(--win)}h1{font-size:clamp(32px,5.2vw,62px);line-height:1.04;font-weight:300;letter-spacing:-.02em;max-width:20ch;margin:44px 0 12px;text-wrap:balance}
h2{font-size:23px;font-weight:400;margin:0 0 4px}p{margin:0;max-width:72ch}.soft{color:var(--soft)}.win{color:var(--win)}.loss{color:var(--loss)}
.stopped{border:2px solid var(--loss);padding:14px 18px;margin-top:24px;max-width:none}
.scope{overflow-x:auto;margin-top:22px}svg{display:block;width:100%;min-width:640px;height:auto}svg text{fill:var(--soft);font-size:14px}
section{margin-top:56px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:56px}
.big{font-size:44px;font-weight:300;line-height:1.1;font-variant-numeric:tabular-nums;margin:6px 0}
.room{height:14px;border:1px solid var(--line);margin:14px 0 8px;max-width:460px}.room i{display:block;height:100%;background:var(--loss)}
table{border-collapse:collapse;width:100%;margin-top:12px;font-variant-numeric:tabular-nums}th{font-weight:400;color:var(--soft)}
th,td{text-align:left;padding:8px 12px 8px 0;border-top:1px solid var(--line)}th:last-child,td:last-child{text-align:right;padding-right:0}
ul{list-style:none;margin:12px 0 0;padding:0}li{border-top:1px solid var(--line);padding:7px 0}.tbl{overflow-x:auto}
nav{display:flex;flex-wrap:wrap;gap:0 40px;border-bottom:1px solid var(--line)}
nav a{color:var(--soft);text-decoration:none;padding:10px 0 12px;margin-bottom:-1px;border-bottom:3px solid transparent}nav a:hover{color:var(--ink)}
nav a:focus-visible{outline:2px solid var(--gold);outline-offset:4px}nav b{font-weight:400;margin-left:10px;font-variant-numeric:tabular-nums}
nav a.on{color:var(--ink);border-image:linear-gradient(90deg,var(--accent),#ffc857) 1}.news{margin-top:14px;max-width:none;color:var(--soft)}
svg .count{font-size:92px;font-weight:300;fill:var(--ink);font-variant-numeric:tabular-nums;letter-spacing:-.02em}svg .say{font-size:19px;fill:var(--ink)}
.stale{display:none;background:#4b1237;border-left:6px solid var(--loss);padding:16px 20px;margin-top:22px;max-width:none}.stale code{font:inherit;color:var(--gold)}
.record{display:flex;flex-wrap:wrap;gap:8px 48px;margin:10px 0 4px}.record span{color:var(--soft)}.record b{font-size:25px;font-weight:300;color:var(--ink);margin-right:8px}
@media(max-width:860px){.pair{grid-template-columns:1fr;gap:44px}.wrap{padding:20px 16px 40px}}
""" + theme.SKIN


# Runs in the browser: the countdown, the moving "now" line, and a warning when the page has gone stale.
# The morning page only warns after 8:23 on weekdays, because that bot is meant to be off overnight.
SCRIPT = """
<script>
(function(){
 var P=__DATA__,$=function(i){return document.getElementById(i)};
 function central(){var o={};new Intl.DateTimeFormat('en-US',{timeZone:'America/Chicago',weekday:'short',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'})
  .formatToParts(new Date()).forEach(function(p){o[p.type]=p.value});return{day:o.weekday,s:+o.hour*3600+ +o.minute*60+ +o.second}}
 function clock(n){var h=Math.floor(n/3600),m=Math.floor(n%3600/60),s=n%60,z=function(v){return(v<10?'0':'')+v};return h?h+':'+z(m)+':'+z(s):m+':'+z(s)}
 function tick(){
  var t=central(),work=t.day!='Sat'&&t.day!='Sun',c=$('count'),y=$('say'),n=$('now'),next=null,i;
  if(c){for(i=0;work&&i<P.events.length&&!next;i++)if(t.s<P.events[i][0]*60)next=P.events[i];
   if(P.over||!next){c.textContent='';y.textContent=P.after}else{c.textContent=clock(next[0]*60-t.s);y.textContent=next[1]}}
  if(n){var m=t.s/60-510,on=work&&!P.over&&m>=0&&m<=P.span,x=P.left+m/P.span*(P.right-P.left);n.style.display=on?'':'none';
   if(on){$('line').setAttribute('d','M'+x+',30V406');$('here').setAttribute('x',x-8);var w=$('wait');
    if(w){var a=+w.dataset.from;w.setAttribute('x',a);w.setAttribute('width',Math.max(0,x-a))}}}
  var age=(Date.now()-P.drawn)/60000,b=$('stale');
  if((P.span>90||work&&t.s>=503*60)&&age>(P.over?600:3)){b.style.display='block';$('since').textContent=new Date(P.drawn).toLocaleString('en-US',{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})}else b.style.display='none'
 }
 tick();setInterval(tick,1000)})();
</script>"""


def script(span, events, after, over, right=1096):
    data = {"span": span, "left": 8, "right": right, "events": events, "after": after, "over": bool(over),
            "drawn": int(datetime.now().timestamp() * 1000)}
    return SCRIPT.replace("__DATA__", json.dumps(data).replace("<", "\\u003c"))


STALE = ("<p class='stale' id='stale'><b>This page stopped updating <span id='since'></span>.</b> The bot is probably off. "
         "In a VS Code terminal, type <code>python run_bots.py</code> and press Enter. This page fixes itself within a minute.</p>")
NOW = ("<g id='now' style='display:none'><path id='line' stroke='var(--gold)' stroke-width='2'/>"
       "<text id='here' y='398' text-anchor='end' style='fill:var(--gold)'>now</text></g>")


def saved(path, key):
    """A number from the other bot's file, or None if it isn't there or is being written."""
    try:
        with open(path, encoding="utf-8") as f:
            return float(json.load(f)[key])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def nav(here, morning=None, allday=None, weak=None):
    """The shared menu, with this page's own balance."""
    return theme.menu(here, {"Morning bot": morning, "All-day bot": allday, "Weak-close bot": weak}.get(here))


def record(trades, start_balance):
    """Win count, average, and the account's path, once there is something to show."""
    if trades is None or len(trades) == 0:
        return ""
    r = trades["pnl"].astype(float)
    out = (f"<div class='record'><span><b>{int((r > 0).sum())} of {len(r)}</b>won</span><span><b>{money(r.mean())}</b>average trade</span>"
           f"<span><b>{money(r.max())}</b>best</span><span><b>{money(r.min())}</b>worst</span></div>")
    if len(r) < 2:
        return out
    path = [start_balance] + list(start_balance + r.cumsum())
    hi, lo = max(path), min(path)
    y = lambda v: 14 + (hi - v) / ((hi - lo) or 1) * 112
    pts = " ".join(f"{8 + i / (len(path) - 1) * 1088:.1f},{y(v):.1f}" for i, v in enumerate(path))
    return (out + f"<div class='scope'><svg viewBox='0 0 1200 150' role='img' aria-label='Practice balance after each trade'>"
            f"<path d='M8,{y(start_balance):.1f}H1096' stroke='var(--soft)' stroke-dasharray='3 6'/><polyline points='{pts}' fill='none' stroke='var(--win)' stroke-width='3' stroke-linejoin='round'/>"
            f"<text x='1104' y='{y(path[-1]) + 5:.1f}'>{money(path[-1])}</text></svg></div>")


def money(v):
    return f"{'-' if v < 0 else ''}${abs(v):,.2f}"


def headline(a, d, last_trade, price, point_value):
    """One plain sentence about what the bot is doing, and a smaller one under it."""
    p = d.get("position")
    if a["halted"]:
        return "The bot has <span class='loss'>stopped itself.</span>", "Read the message below before starting it again."
    if p:
        text = f"{'Long' if p['side'] == 'long' else 'Short'} from {p['entry']:,.2f}."
        under = f"{p['qty']} micro contract, stop at {p['stop']:,.2f}. It closes by 10:00 at the latest."
        if price:
            now = (price - p["entry"]) * (1 if p["side"] == "long" else -1) * point_value * p["qty"]
            text = text[:-1] + f", <span class='{'win' if now > 0 else 'loss'}'>{'up' if now > 0 else 'down'} {money(abs(now))}.</span>"
            under += " The result is before costs and uses delayed prices."
        return text, under
    if d.get("phase") == "done" and last_trade is not None:
        v = last_trade["pnl"]
        how = {"stop": "The trade hit its stop.", "time": "The trade was closed at 10:00."}.get(last_trade["exit_reason"], "The trade was closed by your STOP file.")
        return (f"Done for today, <span class='{'win' if v > 0 else 'loss'}'>{'up' if v > 0 else 'down'} {money(abs(v))}.</span>", how)
    if d.get("phase") == "done":
        return "No trade today.", html.escape(d["result"].replace("No trade: ", "").strip().capitalize()) + "."
    if d.get("phase") == "watch":
        return "Watching for a breakout.", "It buys if price breaks above the range and shorts if it breaks below. First break only."
    if d.get("open_bars"):
        return "Building the opening range.", f"{d['open_bars']} of 30 minutes in. Trading can start at 9:00."
    return "Waiting for the market to open.", "The opening range forms from 8:30 to 9:00. The bot can trade from 9:00 to 10:00."


def chart(d, bars, trade):
    W, H, L, R = 1200, 440, 8, 1096
    x = lambda m: L + m / 90 * (R - L)
    frame = (f"<path d='M{x(30):.0f},30V{H - 34}' stroke='var(--soft)' opacity='.5'/>"
             f"<text x='{L}' y='20'>The opening range forms</text><text x='{x(30) + 8:.0f}' y='20'>The bot trades the first break</text>"
             f"<text x='{L}' y='{H - 8}'>8:30 am</text><text x='{x(30) + 8:.0f}' y='{H - 8}'>9:00</text>"
             f"<text x='{x(60):.0f}' y='{H - 8}' text-anchor='middle'>9:30</text><text x='{R}' y='{H - 8}' text-anchor='end'>10:00 Central</text>")
    start = (f"<div class='scope'><svg viewBox='0 0 {W} {H}' role='img' aria-label='This morning, minute by minute'>"
             "<defs><linearGradient id='g'><stop stop-color='var(--accent)'/><stop offset='1' stop-color='var(--accent)'/></linearGradient>"
             "<linearGradient id='f'><stop stop-color='var(--accent)' stop-opacity='.28'/><stop offset='1' stop-color='var(--accent)' stop-opacity='0'/></linearGradient></defs>")
    day = None if bars is None or len(bars) == 0 else bars.between_time("09:30", "11:00")
    if day is None or day.empty or not d.get("range_high"):
        return (start + f"<rect x='{L}' y='150' width='{x(30) - L:.0f}' height='130' fill='url(#g)' opacity='.25'/>{frame}"
                f"<text class='count' id='count' x='{x(60):.0f}' y='222' text-anchor='middle'></text><text class='say' id='say' x='{x(60):.0f}' y='264' text-anchor='middle'></text>"
                f"{NOW}</svg></div>")
    p = d.get("position")
    marks = [d["range_high"], d["range_low"]] + ([p["entry"], p["stop"]] if p else []) + (
        [trade["entry_price"], trade["stop"], trade["exit_price"]] if trade is not None else [])
    hi, lo = max(day["High"].max(), *marks), min(day["Low"].min(), *marks)
    y = lambda v: 40 + (hi - v) / ((hi - lo) or 1) * (H - 90)
    at = lambda t: x((t.hour * 60 + t.minute) - 570)
    line = " ".join(f"{at(t):.1f},{y(c):.1f}" for t, c in zip(day.index, day["Close"]))
    top, low = y(d["range_high"]), y(d["range_low"])
    out = (f"<rect x='{L}' y='{top:.1f}' width='{x(30) - L:.1f}' height='{low - top:.1f}' fill='url(#g)' opacity='.5'/>"
           f"<rect x='{x(30):.1f}' y='{top:.1f}' width='{R - x(30):.1f}' height='{low - top:.1f}' fill='url(#f)'/>"
           f"<path d='M{L},{top:.1f}H{R}M{L},{low:.1f}H{R}' stroke='var(--gold)' stroke-width='2'/>"
           f"<text x='{R + 8}' y='{top + 5:.1f}'>{d['range_high']:,.2f}</text><text x='{R + 8}' y='{low + 5:.1f}'>{d['range_low']:,.2f}</text>"
           f"<polyline points='{line}' fill='none' stroke='var(--ink)' stroke-width='3' stroke-linejoin='round'/>")
    tag = None
    if p:
        tag = (pd.Timestamp(p["time"]), p["entry"], p["stop"])
    elif trade is not None:
        tag = (pd.Timestamp(trade["entry_time_CT"], tz="America/Chicago").tz_convert("America/New_York"), trade["entry_price"], trade["stop"])
    if tag:
        t, entry, stop = tag
        out += (f"<path d='M{at(t):.1f},{y(stop):.1f}H{R}' stroke='var(--loss)' stroke-width='2' stroke-dasharray='3 6'/>"
                f"<text x='{R}' y='{y(stop) - 8:.1f}' text-anchor='end'>stop {stop:,.2f}</text>"
                f"<circle cx='{at(t):.1f}' cy='{y(entry):.1f}' r='8' fill='var(--deep)' stroke='var(--ink)' stroke-width='3'/>")
    if trade is not None:
        t = pd.Timestamp(trade["exit_time_CT"], tz="America/Chicago").tz_convert("America/New_York")
        out += f"<circle cx='{at(t):.1f}' cy='{y(trade['exit_price']):.1f}' r='8' fill='var(--{'win' if trade['pnl'] > 0 else 'loss'})'/>"
    else:
        out += f"<circle cx='{at(day.index[-1]):.1f}' cy='{y(day['Close'].iloc[-1]):.1f}' r='6' fill='var(--ink)'/>"
    if trade is None and d.get("phase") != "done":          # what hasn't arrived yet, because free prices run late
        out += f"<rect id='wait' data-from='{at(day.index[-1]):.1f}' y='30' width='0' height='{H - 64}' fill='var(--gold)' opacity='.09'/>"
    return start + out + frame + NOW + "</svg></div>"


def render(a, status, events, bars, trades, gates, start_balance, kill, point_value):
    e, d, now = html.escape, a["day"] or {}, datetime.now()
    today = None
    if trades is not None and len(trades) and d.get("phase") == "done":
        same = trades[trades["entry_time_CT"].astype(str).str.startswith(d["date"])]
        today = same.iloc[-1] if len(same) else None
    price = float(bars["Close"].iloc[-1]) if bars is not None and len(bars) else None
    title, under = headline(a, d, today, price, point_value)
    change, n = a["balance"] - start_balance, 0 if trades is None else len(trades)
    down = 1 - a["balance"] / a["high"]
    rows = ""
    if n:
        for r in trades.tail(20).iloc[::-1].itertuples():
            why = {"stop": "Hit its stop", "time": "Closed at 10:00"}.get(r.exit_reason, "STOP file")
            rows += (f"<tr><td>{pd.Timestamp(r.entry_time_CT):%a %b %d, %H:%M}</td><td>{r.side.capitalize()}</td><td>{r.entry_price:,.2f}</td>"
                     f"<td>{r.exit_price:,.2f}</td><td>{why}</td><td class='{'win' if r.pnl > 0 else 'loss'}'>{money(r.pnl)}</td></tr>")
    table = (f"<div class='tbl'><table><thead><tr><th>Entry</th><th>Trade</th><th>In</th><th>Out</th><th>Exit</th><th>Result</th></tr></thead><tbody>{rows}</tbody></table></div>"
             if rows else "<p class='soft'>The first one will show up here.</p>")
    halt = f"<p class='stopped'><b>{e(a['halted'])}</b><br>After you've checked it, run python nq_bot.py --resume</p>" if a["halted"] else ""
    passed = "" if gates is None else f"{int((gates['result'] == 'PASS').sum())} of {len(gates)} strategy gates passed. "
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="30"><title>NQ Paper Bot</title><style>{CSS}</style></head><body><div class="wrap">
{nav("Morning bot", a["balance"], saved("allday_state.json", "balance"))}
<p class="news">Practice money. {e(status)} Updated {now:%b} {now.day} at {now:%I:%M:%S %p}.</p>{STALE}
<main><h1>{title}</h1><p class="soft">{under}</p>{halt}{chart(d, bars, today)}
<section class="pair"><div><h2>Practice account</h2><p class="big">{money(a['balance'])}</p>
<p><span class="{'win' if change > 0 else 'loss' if change < 0 else 'soft'}">{'+' if change > 0 else ''}{money(change)}</span> since the start, over {n} trade{'s' if n != 1 else ''}.</p>
<div class="room" role="img" aria-label="{down:.1%} below the high, limit {kill:.0%}"><i style="width:{min(100, down / kill * 100):.0f}%"></i></div>
<p class="soft">{down:.1%} below its high. At {kill:.0%} the bot stops itself.</p></div>
<div><h2>What the bot said today</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in events[-8:][::-1])}</ul></div></section>
<section><h2>Practice trades</h2>{record(trades, start_balance)}{table}</section>
<section><p class="soft">{passed}Limits: 1% risk per trade, 3% daily loss, 1 micro contract. To stop the bot, create a file named STOP in this folder.</p></section>
</main></div>{script(90, [[510, "until the opening range starts"], [540, "until the bot can trade"], [600, "until it closes everything"]],
                 "Back at 8:20 on the next trading day", d.get("phase") == "done" or a["halted"])}</body></html>"""



def render_all_day(s, status, view, trades, start_balance, limit_text):
    """The page for allday_bot.py. `view` comes from allday_bot.look()."""
    e, now, pos = html.escape, datetime.now(), view["position"]
    v = view["today"]
    word = lambda x: f"<span class='{'win' if x > 0 else 'loss'}'>{'up' if x > 0 else 'down'} {money(abs(x))}</span>"
    n = len(view["trades"])
    if s["stopped"]:
        title, under = "The bot is stopped.", s["stopped"]
    elif pos:
        title = f"{'Long' if pos['side'] > 0 else 'Short'} from {pos['entry']:,.2f}, {word(view['open'])}."
        under = f"Emergency stop at {pos['stop']:,.2f}. It checks again every half hour and closes by 3:00."
    elif view["phase"] == "before":
        title, under = "Waiting for the market to open.", "It starts checking at 9:00 and trades until 3:00."
    elif view["phase"] == "after":
        title = f"Done for today, {word(v)}." if n else "No trades today."
        under = "It starts again by itself on the next trading day."
    else:
        title, under = "Watching for an unusual move.", "Nothing is out of the ordinary right now. The next check is on the half hour."
    if n and view["phase"] == "during":
        under += f" Today so far: {n} finished trade{'s' if n != 1 else ''}, {word(v)}."

    W, H, L, R = 1200, 440, 8, 1096
    x = lambda m: L + m / 390 * (R - L)
    labels = "".join(f"<text x='{x(m):.0f}' y='{H - 8}' text-anchor='{'start' if m == 0 else 'end' if m == 390 else 'middle'}'>{t}</text>"
                     for m, t in ((0, "8:30 am"), (90, "10:00"), (210, "12:00"), (330, "2:00"), (390, "3:00 Central")))
    p, band = view["closes"], view["band"]
    if not p:
        art = (f"<text class='count' id='count' x='{x(195):.0f}' y='210' text-anchor='middle'></text>"
               f"<text class='say' id='say' x='{x(195):.0f}' y='252' text-anchor='middle'></text>")
    else:
        values = p + [b for m in band for b in m[1:]] + ([pos["stop"]] if pos else [])
        hi, lo = max(values), min(values)
        y = lambda q: 30 + (hi - q) / ((hi - lo) or 1) * (H - 80)
        upper = " ".join(f"{x(m):.1f},{y(u):.1f}" for m, u, d in band)
        lower = " ".join(f"{x(m):.1f},{y(d):.1f}" for m, u, d in reversed(band))
        art = (f"<polygon points='{upper} {lower}' fill='url(#g)' opacity='.32'/>" if len(band) > 1 else "")
        art += f"<polyline points='{' '.join(f'{x(i):.1f},{y(c):.1f}' for i, c in enumerate(p))}' fill='none' stroke='var(--ink)' stroke-width='2.5' stroke-linejoin='round'/>"
        for t in view["trades"]:
            c = "var(--win)" if t["points"] > 0 else "var(--loss)"
            art += (f"<path d='M{x(t['in']):.1f},{y(t['entry']):.1f}L{x(t['out']):.1f},{y(t['exit']):.1f}' stroke='{c}' stroke-width='2' stroke-dasharray='5 5'/>"
                    f"<circle cx='{x(t['in']):.1f}' cy='{y(t['entry']):.1f}' r='6' fill='var(--deep)' stroke='{c}' stroke-width='3'/><circle cx='{x(t['out']):.1f}' cy='{y(t['exit']):.1f}' r='6' fill='{c}'/>")
        if pos:
            art += (f"<path d='M{x(pos['in']):.1f},{y(pos['stop']):.1f}H{R}' stroke='var(--loss)' stroke-width='2' stroke-dasharray='3 6'/><text x='{R}' y='{y(pos['stop']) - 8:.1f}' text-anchor='end'>stop</text>"
                    f"<circle cx='{x(pos['in']):.1f}' cy='{y(pos['entry']):.1f}' r='7' fill='var(--deep)' stroke='var(--ink)' stroke-width='3'/>")
        if view["phase"] == "during":
            art += f"<rect id='wait' data-from='{x(len(p) - 1):.1f}' y='30' width='0' height='{H - 64}' fill='var(--gold)' opacity='.09'/>"
    if view["phase"] != "after":
        art += NOW
    change, down = s["balance"] - start_balance, 1 - s["balance"] / s["high"]
    rows, count = "", 0 if trades is None else len(trades)
    if count:
        for r in trades.tail(30).iloc[::-1].itertuples():
            rows += (f"<tr><td>{e(str(r.date))}</td><td>{e(str(r.entry_time_CT))} to {e(str(r.exit_time_CT))}</td><td>{e(r.side.capitalize())}</td>"
                     f"<td>{r.entry:,.2f}</td><td>{r.exit:,.2f}</td><td>{e(r.why)}</td><td class='{'win' if r.pnl > 0 else 'loss'}'>{money(r.pnl)}</td></tr>")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="30"><title>NQ All-Day Bot</title><style>{CSS}</style></head><body><div class="wrap">
{nav("All-day bot", saved("paper_state.json", "balance"), s["balance"])}
<p class="news">Practice money. {e(status)} Updated {now:%b} {now.day} at {now:%I:%M:%S %p}.</p>{STALE}
<main><h1>{title}</h1><p class="soft">{under}</p>
<div class="scope"><svg viewBox="0 0 {W} {H}" role="img" aria-label="Today's prices with the normal range of movement shaded"><defs><linearGradient id="g"><stop stop-color="var(--accent)"/><stop offset="1" stop-color="var(--accent)"/></linearGradient></defs>{art}{labels}</svg></div>
<p class="soft">The pink area is normal movement for that time of day. The bot joins moves that leave it. The faint gold strip is time the free prices haven't caught up with yet.</p>
<section class="pair"><div><h2>Practice account</h2><p class="big">{money(s['balance'])}</p>
<p><span class="{'win' if change > 0 else 'loss' if change < 0 else 'soft'}">{'+' if change > 0 else ''}{money(change)}</span> since the start, over {count} finished trade{'s' if count != 1 else ''}.</p>
<div class="room" role="img" aria-label="{down:.1%} below the high, limit 15%"><i style="width:{min(100, down / .15 * 100):.0f}%"></i></div><p class="soft">{down:.1%} below its high. At 15% the bot stops itself.</p></div>
<div><h2>Limits</h2><p style="margin-top:12px">{e(limit_text)}</p><p class="soft" style="margin-top:12px">To stop the bot, create a file named STOP in this folder.</p></div></section>
<section><h2>Finished trades</h2>{record(trades, start_balance)}{f"<div class='tbl'><table><thead><tr><th>Day</th><th>Time</th><th>Trade</th><th>In</th><th>Out</th><th>Exit</th><th>Result</th></tr></thead><tbody>{rows}</tbody></table></div>" if rows else "<p class='soft'>Trades are added here at the end of each day.</p>"}</section>
</main></div>{script(390, [[510, "until the market opens"], [540, "until its first check"], [900, "until it closes everything"]],
                 "Starts again on the next trading day", s["stopped"])}</body></html>"""



def render_weak_close(s, status, bars, trades, start_balance, point_value, limit_text):
    """The page for weak_close_bot.py: today's price inside its range, with the buying zone at the bottom."""
    e, now, pos = html.escape, datetime.now(), s["position"]
    price = float(bars["Close"].iloc[-1]) if bars is not None and len(bars) else None
    day = None
    if bars is not None and len(bars):
        day = bars[bars.index.date == bars.index[-1].date()].between_time("09:30", "15:59")
        day = None if day.empty else day
    place = None
    if day is not None:
        top, low = float(day["High"].max()), float(day["Low"].min())
        place = (float(day["Close"].iloc[-1]) - low) / (top - low) if top > low else .5
    order = s["order"]
    if s["stopped"]:
        title, under = "The bot is stopped.", s["stopped"]
    elif order:
        title, under = ("Buying at the next price." if order["side"] == "buy" else "Selling at the next price."), s["note"]
    elif pos:
        title, under = f"Holding from {pos['entry']:,.2f}.", "It checks again at 2:55 on the next full day."
        if price:
            v = (price - pos["entry"]) * point_value
            title = f"Holding from {pos['entry']:,.2f}, <span class='{'win' if v > 0 else 'loss'}'>{'up' if v > 0 else 'down'} {money(abs(v))}.</span>"
        under = (s["note"] + " " if s["note"] else "") + under
    elif s["checked"] == str(now.date()):
        title, under = "No trade tonight.", s["note"]
    elif place is not None and day.index[-1].date() == now.date():
        title = f"NQ is {place:.0%} of the way up today's range."
        under = "Below 20% at 2:55 it buys and holds overnight. Until then it only watches."
    else:
        title, under = "Waiting for the 2:55 check.", "It buys only if NQ is near the day's low then, and holds overnight."

    W, H, L, R = 1200, 440, 8, 1096
    x = lambda m: L + m / 390 * (R - L)
    labels = "".join(f"<text x='{x(m):.0f}' y='{H - 8}' text-anchor='{'start' if m == 0 else 'middle'}'>{t}</text>"
                     for m, t in ((0, "8:30 am"), (90, "10:00"), (210, "12:00"), (330, "2:00")))
    labels += (f"<path d='M{x(385):.0f},30V{H - 34}' stroke='var(--gold)' stroke-dasharray='3 6' stroke-width='2'/>"
               f"<text x='{R}' y='{H - 8}' text-anchor='end'>check at 2:55 Central</text>")
    if day is None or day.index[-1].date() != now.date():
        art = (f"<rect x='{L}' y='326' width='{R - L}' height='74' fill='url(#g)' opacity='.3'/><text x='{L + 12}' y='369'>It buys when the day ends down here</text>"
               f"<text class='count' id='count' x='{x(195):.0f}' y='190' text-anchor='middle'></text><text class='say' id='say' x='{x(195):.0f}' y='232' text-anchor='middle'></text>")
    else:
        y = lambda q: 30 + (top - q) / ((top - low) or 1) * 370
        at = lambda t: x(t.hour * 60 + t.minute - 570)
        art = (f"<rect x='{L}' y='{y(low + .2 * (top - low)):.1f}' width='{R - L}' height='74' fill='url(#g)' opacity='.38'/>"
               f"<text x='{R + 8}' y='36'>{top:,.2f}</text><text x='{R + 8}' y='402'>{low:,.2f}</text><text x='{R + 8}' y='{y(low + .1 * (top - low)) + 5:.1f}'>buys here</text>"
               f"<polyline points='{' '.join(f'{at(t):.1f},{y(c):.1f}' for t, c in zip(day.index, day['Close']))}' fill='none' stroke='var(--ink)' stroke-width='2.5' stroke-linejoin='round'/>"
               f"<circle cx='{at(day.index[-1]):.1f}' cy='{y(day['Close'].iloc[-1]):.1f}' r='6' fill='var(--ink)'/>"
               f"<rect id='wait' data-from='{at(day.index[-1]):.1f}' y='30' width='0' height='{H - 64}' fill='var(--gold)' opacity='.09'/>")
    change, down = s["balance"] - start_balance, 1 - s["balance"] / s["high"]
    count, rows, gap = 0 if trades is None else len(trades), "", ""
    if count:
        for r in trades.tail(30).iloc[::-1].itertuples():
            rows += (f"<tr><td>{pd.Timestamp(r.bought_CT):%b %d, %H:%M}</td><td>{pd.Timestamp(r.sold_CT):%b %d, %H:%M}</td><td>{r.entry:,.2f}</td><td>{r.exit:,.2f}</td>"
                     f"<td>{e(str(r.why))}</td><td>{money(r.test_pnl)}</td><td class='{'win' if r.pnl > 0 else 'loss'}'>{money(r.pnl)}</td></tr>")
        d = float((trades["pnl"] - trades["test_pnl"]).sum())
        gap = f"<p class='soft'>Acting late has {'cost' if d < 0 else 'gained'} {money(abs(d))} so far, compared with the 2:56 prices the tests used.</p>"
    table = (f"<div class='tbl'><table><thead><tr><th>Bought</th><th>Sold</th><th>In</th><th>Out</th><th>Why it sold</th><th>At test prices</th><th>Result</th></tr></thead><tbody>{rows}</tbody></table></div>"
             if rows else "<p class='soft'>Expect about 30 to 40 trades a year, so this fills slowly.</p>")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="30"><title>NQ Weak-Close Bot</title><style>{CSS}</style></head><body><div class="wrap">
{nav("Weak-close bot", saved("paper_state.json", "balance"), saved("allday_state.json", "balance"), s["balance"])}
<p class="news">Practice money. {e(status)} Updated {now:%b} {now.day} at {now:%I:%M:%S %p}.</p>{STALE}
<main><h1>{title}</h1><p class="soft">{e(under)}</p>
<div class="scope"><svg viewBox="0 0 {W} {H}" role="img" aria-label="Today's price inside its range, with the buying zone at the bottom"><defs><linearGradient id="g"><stop stop-color="var(--accent)"/><stop offset="1" stop-color="var(--accent)"/></linearGradient></defs>{art}{labels}{NOW}</svg></div>
<section class="pair"><div><h2>Practice account</h2><p class="big">{money(s['balance'])}</p>
<p><span class="{'win' if change > 0 else 'loss' if change < 0 else 'soft'}">{'+' if change > 0 else ''}{money(change)}</span> since the start, over {count} finished trade{'s' if count != 1 else ''}.</p>
<div class="room" role="img" aria-label="{down:.1%} below the high, limit 15%"><i style="width:{min(100, down / .15 * 100):.0f}%"></i></div><p class="soft">{down:.1%} below its high. At 15% the bot stops itself.</p></div>
<div><h2>Limits</h2><p style="margin-top:12px">{e(limit_text)}</p><p class="soft" style="margin-top:12px">To stop the bot, create a file named STOP in this folder.</p></div></section>
<section><h2>Finished trades</h2>{record(trades, start_balance)}{gap}{table}</section>
</main></div>{script(390, [[510, "until the market opens"], [895, "until the daily check"]], "It checks again on the next trading day", s["stopped"])}</body></html>"""
