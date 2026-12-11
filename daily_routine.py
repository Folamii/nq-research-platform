import os
import subprocess
import sys
from datetime import datetime

# Always work from the folder this file lives in, wherever it is started from
os.chdir(os.path.dirname(os.path.abspath(__file__)))

STEPS = ["update_nq.py", "forward_test.py", "hypothesis_tracker.py", "data_check.py", "dashboard.py"]

os.makedirs("logs", exist_ok=True)
stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
log_path = os.path.join("logs", f"daily_{stamp}.txt")

with open(log_path, "w", encoding="utf-8") as log:
    log.write(f"Daily routine started {datetime.now()}\n")

    for script in STEPS:
        log.write(f"\n===== {script} =====\n")
        result = subprocess.run([sys.executable, script], capture_output=True, text=True)
        log.write(result.stdout)

        if result.stderr:
            log.write("\n[messages from the script]\n" + result.stderr)

        # If a step fails, stop: never run the forward test on stale data
        if result.returncode != 0:
            log.write(f"\nSTOPPED: {script} did not finish cleanly.\n")
            break

    log.write(f"\nFinished {datetime.now()}\n")

print("Log written to", log_path)