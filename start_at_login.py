"""
START AT LOGIN - Windows runs this when you sign in. It turns on all the practice bots, with no window.

It starts run_bots.py, which looks after every bot. Starting twice is harmless: a second copy closes by itself.
A file named STOP in this folder still keeps everything off. What happened is written in logs/start_at_login.txt.
To undo: delete "Start trading bots.cmd" from the Windows Startup folder.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime

STATUS, STOP, LOG = "bots_status.json", "STOP", os.path.join("logs", "start_at_login.txt")
WAIT, LOOK, TRIES = 30, 90, 3                                       # seconds before starting, seconds to come alive, tries


def note(text):
    os.makedirs("logs", exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {text}\n")


def sign():
    """When run_bots.py last said it was alive (seconds). A status saved before the restart doesn't count."""
    try:
        with open(STATUS, encoding="utf-8") as f:
            s = json.load(f)
        return 0 if s["stopped"] else datetime.fromisoformat(s["checked"]).timestamp()
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def launch():
    python = os.path.join(os.path.dirname(sys.executable), os.path.basename(sys.executable).lower().replace("pythonw", "python"))
    args = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    if os.name == "nt":
        args["creationflags"] = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen([python, "run_bots.py", "--hidden"], **args)


def main(launch=launch, sleep=time.sleep, clock=time.time):
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sleep(WAIT)                                                     # let Windows, the internet and OneDrive wake up
    for n in range(1, TRIES + 1):
        if os.path.exists(STOP):
            return note("A STOP file is here, so the bots stay off.")
        began = clock()
        try:
            launch()
        except OSError as problem:
            note(f"Try {n}: {problem}")
        while clock() - began < LOOK:
            sleep(5)
            if sign() > began:
                return note("The bots are running.")
        note(f"Try {n}: no sign of life after {LOOK} seconds.")
    note("The bots did NOT start. Ask Claude to look, or type: python run_bots.py")


if __name__ == "__main__":
    main()
