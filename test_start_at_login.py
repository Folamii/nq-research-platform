"""Checks start_at_login.py. Run: python test_start_at_login.py"""
import json, os, shutil, subprocess, sys, tempfile, time
from datetime import datetime, timezone
here = os.path.dirname(os.path.abspath(__file__))
def check(n, ok, i=""): print("PASS" if ok else "FAIL", n, "" if ok else i); assert ok, n
def folder(bots, stop=False, old=None):
    d = tempfile.mkdtemp(); shutil.copy(os.path.join(here, "start_at_login.py"), d); open(d + "/run_bots.py", "w").write(bots)
    if stop: open(d + "/STOP", "w").close()
    if old: json.dump({"checked": old, "stopped": False}, open(d + "/bots_status.json", "w"))
    return d
def go(d):
    src = open(d + "/start_at_login.py").read().replace("WAIT, LOOK, TRIES = 30, 90, 3", "WAIT, LOOK, TRIES = 0, 6, 2").replace("sleep(5)", "sleep(1)"); open(d + "/start_at_login.py", "w").write(src)
    subprocess.run([sys.executable, d + "/start_at_login.py"], cwd="/" if os.name != "nt" else None, timeout=60); return open(d + "/logs/start_at_login.txt").read()
good = 'import json,sys\nfrom datetime import datetime,timezone\nopen("started","a").write(" ".join(sys.argv[1:])+"\\n")\njson.dump({"checked":str(datetime.now(timezone.utc)),"stopped":False},open("bots_status.json","w"))'
now = str(datetime.now(timezone.utc))
d = folder(good, old=now); log = go(d); check("starts the bots even right after a quick restart", "are running" in log and open(d + "/started").read() == "--hidden\n", log)
d = folder(good, stop=True); log = go(d); check("a STOP file keeps them off", "stay off" in log and not os.path.exists(d + "/started"), log)
d = folder("raise SystemExit(1)", old=now); log = go(d); check("a failed start is tried again and written down", log.count("no sign of life") == 2 and "did NOT start" in log, log)
print("\nALL AUTO START TESTS PASSED")
