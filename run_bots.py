"""
RUN BOTS - one command that keeps all the practice bots going, day after day.

    python run_bots.py            start (leave the window open)
    python run_bots.py --hidden   the same without a window (used by the 3:30 daily routine)
    python run_bots.py --status   are they running?

- The all-day bot, the weak-close bot and the QQQ bot (in the qqq-trading folder next door) run all the time. The morning bot is started at 8:20 am Central on weekdays.
- The Alpaca bot (pretend money at a real broker) joins once python alpaca_setup.py has been run in qqq-trading.
- If one crashes, it is started again. After 5 crashes in an hour it waits an hour.
- If one freezes (its files stop changing for 10 minutes), it is shut and started again.
STOP EVERYTHING: create a file named STOP in this folder. Delete it before starting again.
Practice money only: none of the bots can place a real order.
"""
import json
import os
import subprocess
import sys
import time

import pandas as pd

from nq_bot import only_copy, write_safely

STATUS, STOP, CHECK = "bots_status.json", "STOP", 15
JOBS = {"All-day bot": "allday_bot.py", "Weak-close bot": "weak_close_bot.py", "Morning bot": "nq_bot.py"}
SIGNS = {"All-day bot": ("allday_dashboard.html", "allday_state.json"), "Weak-close bot": ("weakclose_dashboard.html", "weakclose_state.json"),
         "Morning bot": ("bot_dashboard.html", "paper_state.json")}
FROZEN = pd.Timedelta(minutes=10)
QQQ = os.path.join("..", "qqq-trading", "qqq_bot.py")
JOBS["QQQ bot"] = QQQ
ALPACA = os.path.join("..", "qqq-trading", "alpaca_bot.py")
JOBS["Alpaca bot"] = ALPACA
SIGNS["Alpaca bot"] = tuple(os.path.join("..", "qqq-trading", f) for f in ("alpaca_dashboard.html", "alpaca_state.json"))
SIGNS["QQQ bot"] = tuple(os.path.join("..", "qqq-trading", f) for f in ("qqq_dashboard.html", "qqq_state.json"))


EXTRA = os.path.join("..", "qqq-trading", "jobs.json")


def find_new_bots(say=print):
    """Practice bots listed in qqq-trading/jobs.json join without restarting this window. Returns {name: version};
    raising a bot's "version" in that file restarts it. Only scripts sitting in the qqq-trading folder count."""
    folder, versions = os.path.dirname(EXTRA), {}
    try:
        with open(EXTRA, encoding="utf-8") as f:
            listed = json.load(f)
        for name, job in listed.items():
            files = [job["script"], *job["signs"]]
            if any(os.path.basename(x) != x for x in files) or not job["script"].endswith(".py"):
                say(f"{name} in jobs.json was ignored: it must be a program in the qqq-trading folder")
                continue
            script = os.path.join(folder, job["script"])
            if not os.path.exists(script) or JOBS.get(name, script) != script:
                continue
            JOBS[name] = script
            SIGNS[name] = tuple(os.path.join(folder, x) for x in job["signs"])
            versions[name] = job.get("version", 1)
    except FileNotFoundError:
        pass
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass                                                     # half-saved or damaged: keep what we have, look again next time
    return versions


def now_ct():
    return pd.Timestamp.now(tz="America/Chicago")


def wanted(name, now, finished):
    """Should this bot be running right now?"""
    if name == "QQQ bot" and not os.path.exists(QQQ):
        return False
    if name == "Alpaca bot" and not os.path.exists(os.path.join("..", "qqq-trading", "alpaca_ready.json")):
        return False                                                # until python alpaca_setup.py has been run
    if name != "Morning bot":
        return True
    t = now.strftime("%H:%M")
    return now.weekday() < 5 and "08:20" <= t < "10:45" and finished.get(name) != str(now.date())


def last_sign(name):
    """When did this bot last save anything? A healthy one does so at least once a minute."""
    times = [os.path.getmtime(f) for f in SIGNS[name] if os.path.exists(f)]
    return pd.Timestamp(max(times), unit="s", tz="UTC").tz_convert("America/Chicago") if times else None


def start(script):
    os.makedirs("logs", exist_ok=True)
    out = open(os.path.join("logs", os.path.basename(script).replace(".py", "_output.txt")), "a", encoding="utf-8")
    out.write(f"\n--- started {now_ct():%Y-%m-%d %H:%M} ---\n")
    out.flush()
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        return subprocess.Popen([sys.executable, "-u", script], stdout=out, stderr=out, stdin=subprocess.DEVNULL, creationflags=flags)
    finally:
        out.close()


def bot_processes():
    """(process number, command) for every Python program on this computer. Windows only."""
    ask = "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object { \"$($_.ProcessId)|$($_.CommandLine)\" }"
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ask], capture_output=True, text=True, timeout=60,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    return [line.strip().split("|", 1) for line in out.splitlines() if "|" in line]


def clear_leftovers(listing=None, stop=None, say=print):
    """If this window was closed, its bots can live on by themselves. Stop those copies so new ones can start.
    Their practice accounts are saved every minute, so nothing is lost. Only our own bot files are touched."""
    if listing is None and os.name != "nt":
        return []
    stop = stop or (lambda pid: subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True))
    try:
        ends = tuple("-u " + script for script in JOBS.values())
        old = [pid for pid, command in (listing or bot_processes)() if pid.isdigit() and command.strip().strip('"').endswith(ends)]
        for pid in old:
            stop(pid)
        if old:
            say("Closed bots left over from an earlier window.")
            time.sleep(2)
        return old
    except Exception as problem:                                    # not essential: a leftover bot still works
        say(f"Couldn't check for leftover bots ({type(problem).__name__}).")
        return []


def run(*args, **kw):
    """Keep the bots going. However this ends, no bot is left running by itself."""
    running = {}
    try:
        return keep_going(running, *args, **kw)
    finally:
        for p in running.values():
            if p.poll() is None:
                p.kill()


def keep_going(running, clock=now_ct, launch=start, sleep=time.sleep, say=print, sign=last_sign):
    finished, crashes, rest = {}, {n: [] for n in JOBS}, {}
    since, before = {}, None                                     # when to start counting towards "frozen"
    note, using = {n: "not started" for n in JOBS}, {}
    while True:
        now, stop = clock(), os.path.exists(STOP)
        if before is not None and now - before > pd.Timedelta(minutes=3):
            since = {n: now for n in since}                      # the computer was asleep: give the bots time to wake up
        before = now
        versions = find_new_bots(say)
        for name, script in JOBS.items():
            crashes.setdefault(name, [])
            note.setdefault(name, "not started")
            if name in running and versions.get(name, using.get(name)) != using.get(name) and not stop:
                say(f"{now:%H:%M} {name} was updated; restarting it")
                running[name].kill()
                running.pop(name).wait()
            p = running.get(name)
            if p and p.poll() is None and not stop:
                seen = sign(name)
                if now - max(since[name], seen or since[name]) > FROZEN:
                    say(f"{now:%H:%M} {name} froze; restarting it")
                    p.kill()                                     # counted as a crash on the next check
            if p and p.poll() is not None:                       # it ended
                running.pop(name)
                if p.poll() == 0:                                # on purpose: done for today, or already open elsewhere
                    finished[name] = str(now.date())
                    rest[name] = now + pd.Timedelta(minutes=5)
                    note[name] = "finished" if name == "Morning bot" else "not running; trying again in 5 minutes"
                else:
                    crashes[name] = [t for t in crashes[name] if now - t < pd.Timedelta(hours=1)] + [now]
                    long = len(crashes[name]) >= 5
                    rest[name] = now + (pd.Timedelta(hours=1) if long else pd.Timedelta(seconds=30))
                    note[name] = f"crashed {len(crashes[name])} time(s) this hour; starting again {'in an hour' if long else 'shortly'}"
                    say(f"{now:%H:%M} {name} {note[name]}")
            if not stop and name not in running and wanted(name, now, finished) and now >= rest.get(name, now):
                running[name] = launch(script)
                using[name] = versions.get(name)
                since[name] = now
                note[name] = "running"
                say(f"{now:%H:%M} {name} started")
        write_safely(STATUS, json.dumps({"checked": str(now), "stopped": stop, "bots": {n: note[n] for n in JOBS}}, indent=1))
        if stop:
            # Every bot sees the same STOP file and closes its own trades. Give them time.
            for _ in range(12):
                if all(p.poll() is not None for p in running.values()):
                    break
                sleep(CHECK)
            write_safely(STATUS, json.dumps({"checked": str(clock()), "stopped": True, "bots": {n: "stopped" for n in JOBS}}, indent=1))
            say("STOP file found. Everything is off.")
            return
        sleep(CHECK)


def alive():
    try:
        with open(STATUS, encoding="utf-8") as f:
            s = json.load(f)
        return s, not s["stopped"] and (now_ct() - pd.Timestamp(s["checked"])).total_seconds() < 180
    except (OSError, ValueError, KeyError):
        return None, False


def ensure():
    """Called by the daily routine: start the bots in the background unless they are on, or you stopped them."""
    if os.path.exists(STOP):
        return "STOP file is present, so the bots stay off."
    if alive()[1]:
        return "The bots are already running."
    kw = {}
    if os.name == "nt":
        base = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
        kw["creationflags"] = base | subprocess.CREATE_BREAKAWAY_FROM_JOB   # keep going after the routine ends
    else:
        kw["start_new_session"] = True
    args = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    command = [sys.executable, "run_bots.py", "--hidden"]
    try:
        subprocess.Popen(command, **args, **kw)
    except OSError:                                                         # Windows didn't allow the breakaway
        kw["creationflags"] = base
        subprocess.Popen(command, **args, **kw)
    return "The bots were off, so they were started in the background."


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if "--status" in sys.argv:
        s, ok = alive()
        print("Running." if ok else "Not running.")
        for n, v in (s or {"bots": {}})["bots"].items():
            print(f"  {n}: {v}")
        return
    if "--ensure" in sys.argv:
        return print(ensure())
    if os.path.exists(STOP):
        return print("There is a file named STOP in this folder. Delete it, then start again.")
    lock = only_copy("runner.lock")
    if lock is None:
        return print("The bots are already being looked after in another window.")
    say = print
    if "--hidden" in sys.argv:
        os.makedirs("logs", exist_ok=True)
        def say(text):
            with open(os.path.join("logs", "run_bots.txt"), "a", encoding="utf-8") as f:
                f.write(f"{now_ct():%Y-%m-%d} {text}\n")
    say("All the practice bots are being looked after. Leave this window open.")
    find_new_bots(say)
    clear_leftovers(say=say)
    try:
        run(say=say)
    except KeyboardInterrupt:
        print("\nOff.")


if __name__ == "__main__":
    main()
