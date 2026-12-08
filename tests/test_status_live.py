#!/usr/bin/env python3
"""/status must reflect recording state immediately, not at the end of a wave.

Production symptom: the bot answered "offline (3m ago)" for the whole stream
while chunks were still being uploaded, because STATUS["models"] was only
refreshed after the outer loop finished a recording wave (up to 6 hours).
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("BOT_TOKEN", "test-token")
os.environ.setdefault("CHAT_ID", "1")
os.environ.setdefault("PORT", "10115")
os.environ.setdefault("PLAYLIST_PORT", "8805")

import monitor  # noqa: E402
import server  # noqa: E402

FAILS = []


def check(label, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {label}: got={got!r} want={want!r}")
    if not ok:
        FAILS.append(label)


tmp = Path(tempfile.mkdtemp()) / "state.json"
monitor.STATE_FILE = tmp

# 1. A recorded (offline) state.
monitor.save_state({"KatrinBloom": {"status": "offline", "ts": 1.0}})
check("offline published", server.STATUS["models"]["KatrinBloom"]["status"], "offline")

# 2. Model goes live: the very next transition must be visible without any
#    further loop iteration.
monitor.save_state(
    {"KatrinBloom": {"status": "recording", "ts": 2.0, "src": "direct"}}
)
check(
    "recording published immediately",
    server.STATUS["models"]["KatrinBloom"]["status"],
    "recording",
)
check("last check timestamp set", bool(server.STATUS.get("checked")), True)

# 3. Rendered text must not claim offline at that moment.
text = server._fmt_status()
print("---- /status ----")
print(text)
print("-----------------")
check("rendered shows recording", "пишу" in text, True)
check("rendered shows direct CDN", "прямой CDN" in text, True)
check("rendered hides offline for live model", "не в эфире" in text, False)

print("\nRESULT:", "ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
sys.exit(0 if not FAILS else 1)
