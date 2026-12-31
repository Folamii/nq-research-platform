"""Checks that run_bots.py picks up new practice bots by itself. Run: python test_new_bots.py"""
import json, os, tempfile
import pandas as pd
import run_bots as r
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
top = tempfile.mkdtemp(); os.makedirs(top + "/nq-research"); os.makedirs(top + "/qqq-trading"); os.chdir(top + "/nq-research")
old = set(r.JOBS)
class P:
    def __init__(s): s.c = None
    def poll(s): return s.c
    def kill(s): s.c = -9
    def wait(s): return s.c
t, log, said = {"now": pd.Timestamp("2027-01-05 11:00", tz="America/Chicago"), "n": 0}, [], []
def put(text): open("../qqq-trading/jobs.json", "w").write(text)
job = lambda v, s="new_bot.py": json.dumps({"New bot": {"script": s, "signs": ["new.json"], "version": v}})
started = lambda: sum(x.endswith("new_bot.py") for x in log)
seen = {}
def sleep(x):
    t["now"] += pd.Timedelta(seconds=x); t["n"] += 1; n = t["n"]
    if n == 3: seen["before"] = started(); open("../qqq-trading/new_bot.py", "w").close(); put(job(1))
    if n == 8: seen["joined"] = started(); put('{"New bot": {"scr')
    if n == 12: seen["damaged"] = started(); put(job(1))
    if n == 16: seen["same"] = started(); put(job(2))
    if n == 20: seen["raised"] = started(); put(json.dumps({"Bad": {"script": "../evil.py", "signs": ["x"]}}))
    if n == 24: raise KeyboardInterrupt
def launch(s): log.append(s); return P()
try: r.run(clock=lambda: t["now"], launch=launch, sleep=sleep, say=said.append, sign=lambda n: t["now"])
except KeyboardInterrupt: pass
check("nothing starts before it is listed", seen["before"] == 0)
check("a listed bot joins without a restart", seen["joined"] == 1, seen)
check("a half-saved list changes nothing", seen["damaged"] == 1, seen)
check("the same version keeps running", seen["same"] == 1, seen)
check("a raised version restarts it once", seen["raised"] == 2, seen)
check("programs outside the folder are ignored", "Bad" not in r.JOBS and any("ignored" in x for x in said))
check("other bots were not restarted", all(log.count(r.JOBS[n]) <= 1 for n in old), log)
print("\nALL NEW-BOT TESTS PASSED")
