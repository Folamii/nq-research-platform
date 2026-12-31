"""Checks run_bots.py. Run: python test_run_bots.py"""
import json, os, shutil, subprocess, sys, tempfile, time
import pandas as pd
import run_bots as r
HERE = os.path.dirname(os.path.abspath(__file__))
def check(name, ok, info=""): print("PASS" if ok else "FAIL", name, "" if ok else info); assert ok, name
class P:
    def __init__(s, code=None): s.code = code
    def poll(s): return s.code
    def kill(s): s.code = -9
def world(start, hours, plan, sign=None, jump=None):
    """plan(script, count, now) -> process. Runs the loop on a pretend clock."""
    os.chdir(tempfile.mkdtemp()); t = {"now": pd.Timestamp(start, tz="America/Chicago")}; log = []; n = {}
    end = t["now"] + pd.Timedelta(hours=hours)
    def launch(s): n[s] = n.get(s, 0) + 1; log.append((s, t["now"])); return plan(s, n[s], t["now"])
    def sleep(x):
        t["now"] += pd.Timedelta(seconds=60)
        if jump and t["now"] == jump: t["now"] += pd.Timedelta(hours=2)
        if t["now"] >= end: open("STOP", "w").close()
    r.run(lambda: t["now"], launch, sleep, lambda *a: None, sign or (lambda name: t["now"])); return log
class Timed(P):
    clock = None
    def __init__(s, now, mins, code): s.end, s.c = now + pd.Timedelta(minutes=mins), code
    def poll(s): return s.c if Timed.clock() >= s.end else None
log = world("2026-12-22 07:00", 26, lambda s, n, now: P())
check("all-day starts at once, morning at 8:20", log[0][0] == "allday_bot.py" and log[2][1].strftime("%H:%M") == "08:20", log)
check("a healthy bot is started only once", len(log) == 3, log)
log = world("2026-12-26 07:00", 5, lambda s, n, now: P()); check("no morning bot on Saturday", "nq_bot.py" not in [s for s, _ in log])
log = world("2026-12-22 08:00", 3, lambda s, n, now: P(1) if s == "allday_bot.py" else P())
c = [t for s, t in log if s == "allday_bot.py"]; check("a crashing bot restarts, then backs off", 5 <= len(c) <= 16, len(c))
log = world("2026-12-22 08:00", 3, lambda s, n, now: P(0) if s == "nq_bot.py" else P())
check("the morning bot isn't restarted after it finishes", sum(s == "nq_bot.py" for s, _ in log) == 1)
check("status says stopped after STOP", json.load(open("bots_status.json"))["stopped"] and not r.alive()[1])
old = pd.Timestamp("2026-12-22 07:00", tz="America/Chicago")
c = [t for s, t in world("2026-12-22 12:00", 1, lambda s, n, now: P(), lambda name: old) if s == "allday_bot.py"]
check("a frozen bot is restarted after about 10 minutes", 10 <= (c[1] - c[0]).total_seconds() / 60 <= 13 and len(c) <= 6, c)
wake = pd.Timestamp("2026-12-22 13:00", tz="America/Chicago")
c = world("2026-12-22 12:00", 4, lambda s, n, now: P(), lambda name: wake, wake)
check("waking from sleep isn't mistaken for freezing", all(t > wake + pd.Timedelta(hours=2, minutes=9) for _, t in c[2:]), c)
gone = []; mine = [["11", '"python.exe" -u allday_bot.py'], ["12", "python.exe -u nq_bot.py"], ["13", "python free_test.py"], ["14", "python run_bots.py"], ["15", "python my_allday_bot.py"], ["16", "python"], ["17", "python.exe -u ..\\qqq-trading\\qqq_bot.py"]]
r.clear_leftovers(lambda: mine, gone.append, lambda *a: None); check("only our leftover bots are closed", gone == ["11", "12"] + (["17"] if os.sep == "\\" else []), gone)
made = []; os.chdir(tempfile.mkdtemp())
def begin(s): made.append(P()); return made[-1]
def quit_now(x): raise KeyboardInterrupt
try: r.run(lambda: pd.Timestamp("2026-12-22 12:00", tz="America/Chicago"), begin, quit_now, lambda *a: None, lambda n: None)
except KeyboardInterrupt: pass
check("closing the window closes the bots", len(made) == 2 and all(p.code == -9 for p in made), len(made))
d = tempfile.mkdtemp(); os.chdir(d)
for f in ("run_bots.py", "nq_bot.py", "backtest.py"): shutil.copy(os.path.join(HERE, f), d)
for f in ("allday_bot.py", "weak_close_bot.py"): open(f, "w").write("import os,time\nwhile not os.path.exists('STOP'): time.sleep(.2)\n")
go = lambda flag: subprocess.run([sys.executable, "run_bots.py", flag], capture_output=True, text=True).stdout
check("the routine can start it in the background", "started in the background" in go("--ensure"))
for _ in range(60):
    time.sleep(.5)
    if r.alive()[1]: break
check("it keeps going by itself", r.alive()[1] and "All-day bot: running" in go("--status"))
check("asking again doesn't start a second one", "already running" in go("--ensure"))
open("STOP", "w").close()
for _ in range(120):
    time.sleep(.5)
    if json.load(open("bots_status.json"))["stopped"]: break
check("STOP turns it off", json.load(open("bots_status.json"))["stopped"] and "stay off" in go("--ensure"))
print("\nALL RUNNER TESTS PASSED")
