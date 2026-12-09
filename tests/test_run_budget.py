#!/usr/bin/env python3
"""The failover recorder must hand over to a fresh runner by itself.

GitHub kills a job at 6h with SIGKILL/SIGINT. When that happened the step
failed with exit 137 and the "chain next run" step was skipped, so recording
stopped until the next (heavily throttled) cron tick. monitor.py therefore
stops itself between chunks once RUN_BUDGET_SEC is used up and exits normally.
"""
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

os.environ.setdefault("BOT_TOKEN", "test-token")
os.environ.setdefault("CHAT_ID", "1")
os.environ.setdefault("PORT", "10117")
os.environ.setdefault("PLAYLIST_PORT", "8807")
os.environ["RUN_BUDGET_SEC"] = "2"

import monitor  # noqa: E402

monitor.MODELS = {"TestModel": {"platform": "stripchat"}}
monitor.POLL_SEC = 1

finished = threading.Event()


def run():
    monitor.main()
    finished.set()


monitor.check_live = lambda name: None          # nobody live: idle polling
monitor.server.start = lambda: None
monitor.playlist_server.start = lambda: None
monitor.save_state = lambda state: None

threading.Thread(target=run, daemon=True).start()

ok = finished.wait(timeout=20)
print(f"budget_sec={monitor.RUN_BUDGET_SEC} exited_within_budget={ok}")
print("PASS: recorder stopped cleanly on its own budget" if ok else "FAIL: recorder ignored the run budget")
sys.exit(0 if ok else 1)
