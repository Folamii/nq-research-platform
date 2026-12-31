"""The look and the menu shared by every page: black and white with a little purple. Display only.
The same file sits in qqq-trading and nq-research. A new page only has to be added to PAGES."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
STOCKS, FUTURES = "qqq-trading", "nq-research"
# name on the menu: (folder, page, file with its balance, group)
PAGES = {"Home": (STOCKS, "home.html", None, ""), "Trading desk": (STOCKS, "desk_dashboard.html", None, ""), "The race": (STOCKS, "race_dashboard.html", "race_state.json", ""),
         "QQQ bot": (STOCKS, "qqq_dashboard.html", "qqq_state.json", "Stocks"), "Alpaca practice": (STOCKS, "alpaca_dashboard.html", "alpaca_state.json", "Stocks"),
         "Four funds": (STOCKS, "four_dashboard.html", "four_state.json", "Stocks"), "Dip buyer": (STOCKS, "dip_dashboard.html", "dip_state.json", "Stocks"), "Big days": (STOCKS, "big_dashboard.html", "big_state.json", "Stocks"),
         "Morning bot": (FUTURES, "bot_dashboard.html", "paper_state.json", "Futures"), "All-day bot": (FUTURES, "allday_dashboard.html", "allday_state.json", "Futures"),
         "Weak-close bot": (FUTURES, "weakclose_dashboard.html", "weakclose_state.json", "Futures"), "Research": (FUTURES, "dashboard.html", None, "Futures")}

SKIN = """
:root{--deep:#000;--night:#000;--panel:#0e0e11;--line:#2e2e35;--ink:#fff;--soft:#a9a9b3;--accent:#8b5cf6;--gold:#a78bfa;--win:#b69cff;--loss:#fff;color-scheme:dark}
:root[data-mode=light]{--deep:#fff;--night:#fff;--panel:#f5f4f8;--line:#d8d7de;--ink:#0b0b0d;--soft:#5b5b66;--accent:#7c3aed;--gold:#6d28d9;--win:#6d28d9;--loss:#0b0b0d;color-scheme:light}
html,body{background:var(--deep)}body{color:var(--ink)}
.stale{background:var(--panel);border-left-color:var(--accent)}
.menu{position:sticky;top:0;z-index:9;display:block;background:var(--deep);border-bottom:1px solid var(--line);padding:0;margin:0}
.menu div{display:flex;flex-wrap:wrap;align-items:center;gap:0 28px}.menu .bots{font-size:15px;gap:0 24px}.menu .bots a{padding:4px 0 6px}.menu .bots i{min-width:58px}
.menu a,.menu a.on{color:var(--soft);text-decoration:none;padding:9px 0 8px;margin:0;border:0;border-bottom:2px solid transparent;border-image:none}
.menu .main a{font-size:18px}.menu a:hover{color:var(--ink)}.menu a.on{color:var(--ink);border-bottom-color:var(--accent)}
.menu a:focus-visible,.menu button:focus-visible{outline:2px solid var(--accent);outline-offset:3px}.menu b{font-weight:400;margin-left:7px;color:var(--ink);font-variant-numeric:tabular-nums}
.menu i{font-style:normal;color:var(--soft);opacity:.75}.menu .main button{margin-left:auto;font:inherit;font-size:15px;color:var(--ink);background:none;border:1px solid var(--line);padding:5px 14px;min-height:36px;cursor:pointer}
.menu .main button:hover{border-color:var(--accent)}tbody tr:hover td{background:var(--panel)}
@media(max-width:860px){.menu{position:static}.menu div{gap:0 18px}}
"""

MODE = ("<script>(function(){var r=document.documentElement;function g(){try{return localStorage.getItem('look')}catch(e){return null}}"
        "function s(m){if(m==='light')r.setAttribute('data-mode','light');else r.removeAttribute('data-mode');var b=document.getElementById('look');if(b)b.textContent=m==='light'?'Black background':'White background'}"
        "s(g());window.lookToggle=function(){var m=r.getAttribute('data-mode')==='light'?'dark':'light';try{localStorage.setItem('look',m)}catch(e){}s(m)};"
        "document.addEventListener('DOMContentLoaded',function(){s(g())})})()</script>")


def balance(folder, file):
    try:
        with open(os.path.join(HERE, "..", folder, file), encoding="utf-8") as f:
            return float(json.load(f)["balance"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def menu(here, value=None):
    """The menu for the top of a page. `here` is this page's name, `value` its balance right now."""
    mine = os.path.basename(HERE)
    groups = {"": "", "Stocks": "", "Futures": ""}
    for name, (folder, page, file, group) in PAGES.items():
        if name != here and file and not os.path.exists(os.path.join(HERE, "..", folder, file)):
            continue                                                  # that bot hasn't started yet
        v = (value if name == here and value is not None else balance(folder, file)) if file and group else None
        link = page if folder == mine else f"../{folder}/{page}"
        shown = f"<b>{'-' if v < 0 else ''}${abs(v):,.2f}</b>" if v is not None else ""
        groups[group] += f"<a href='{link}'{' class=on aria-current=page' if name == here else ''}>{name}{shown}</a>"
    return (MODE + "<nav class='menu' aria-label='Pages'><div class='main'>" + groups[""] + "<button type='button' id='look' onclick='lookToggle()'>White background</button></div>"
            + "<div class='bots'><i>Stocks</i>" + groups["Stocks"] + "</div><div class='bots'><i>Futures</i>" + groups["Futures"] + "</div></nav>")
