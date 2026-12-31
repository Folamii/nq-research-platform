import os
import subprocess
import sys
from datetime import datetime

# Always work from the folder this file lives in, wherever it is started from
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def hide():
    """Windows opens a blank window when it starts this at 3:30. Start again without one, so closing it can't cut the work short."""
    if os.name != "nt" or "--hidden" in sys.argv:
        return False
    command = [sys.executable, os.path.abspath(__file__), "--hidden"]
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    base = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    for flags in (base | subprocess.CREATE_BREAKAWAY_FROM_JOB, base):
        try:
            subprocess.Popen(command, creationflags=flags, **quiet)
            return True
        except OSError:
            pass
    return False                                                   # couldn't hide: do the work in this window


if hide():
    print("The daily routine is running in the background. It takes about 5 minutes. Its notes go in the logs folder.")
    sys.exit()

STEPS = ["update_nq.py", "forward_test.py", "hypothesis_tracker.py", "data_check.py",
         "gates.py", "test_nq_bot.py", "test_allday_bot.py",
         "test_weak_close_bot.py", "dashboard.py"]
# If one of these fails, write it down and carry on. The others must work, so a failure stops the routine.
EXTRAS = ["gates.py", "test_nq_bot.py", "test_allday_bot.py", "test_weak_close_bot.py"]

os.makedirs("logs", exist_ok=True)
stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
log_path = os.path.join("logs", f"daily_{stamp}.txt")

with open(log_path, "w", encoding="utf-8") as log:
    log.write(f"Daily routine started {datetime.now()}\n")

    for script in STEPS:
        log.write(f"\n===== {script} =====\n")
        log.flush()
        result = subprocess.run([sys.executable, script], capture_output=True, text=True)
        log.write(result.stdout)

        if result.stderr:
            log.write("\n[messages from the script]\n" + result.stderr)

        # If a step fails, stop: never run the forward test on stale data
        if result.returncode != 0 and script in EXTRAS:
            log.write(f"\nPROBLEM: {script} did not finish cleanly. The routine carried on.\n")
        elif result.returncode != 0:
            log.write(f"\nSTOPPED: {script} did not finish cleanly.\n")
            break

    log.write(f"\nFinished {datetime.now()}\n")

    # Last step: if the practice bots are off, start them in the background.
    # To keep them off, make a file named STOP in this folder.
    try:
        import run_bots
        log.write("\nPractice bots: " + run_bots.ensure() + "\n")
    except Exception as problem:
        log.write(f"\nPROBLEM: the practice bots could not be started: {problem}\n")

print("Log written to", log_path)