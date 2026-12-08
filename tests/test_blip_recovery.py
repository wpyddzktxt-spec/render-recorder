#!/usr/bin/env python3
"""Functional test: a mid-stream CDN blip must not silence the recorder.

Simulates production behaviour: live -> one chunk recorded -> next probe fails
(CDN 403 / unknown MOUFLON key) -> probe succeeds again. Recording must resume
immediately instead of waiting out DEDUPE_SEC.
"""
import os
import sys
import threading
import time as real_time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

os.environ.setdefault("BOT_TOKEN", "test-token")
os.environ.setdefault("CHAT_ID", "1")
os.environ.setdefault("PORT", "10114")
os.environ.setdefault("PLAYLIST_PORT", "8804")
os.environ.setdefault("POLL_SEC", "1")
os.environ.setdefault("DEDUPE_SEC", "900")

import monitor  # noqa: E402

MODEL = "TestModel"
monitor.MODELS = {MODEL: {"platform": "stripchat"}}
monitor.POLL_SEC = 1


class FastTime:
    """Real clock, but sleeps capped at 20 ms so the loop cycles quickly."""

    def __getattr__(self, name):
        return getattr(real_time, name)

    @staticmethod
    def sleep(seconds):
        real_time.sleep(min(seconds, 0.02))


monitor.time = FastTime()

probes = {"n": 0}
recorded = {"n": 0}


def fake_check_live(name):
    probes["n"] += 1
    if probes["n"] == 2:  # the CDN blip
        return None
    return {
        "hls": "http://127.0.0.1:8804/playlist.m3u8",
        "viewers": 3,
        "segs": 3,
        "bw": 1391104,
        "key": "21286181",
        "headers": {},
    }


def fake_process_live(name, live, duration_s, state):
    recorded["n"] += 1


monitor.check_live = fake_check_live
monitor.process_live = fake_process_live
monitor.server.start = lambda: None
monitor.save_state = lambda state: None
monitor.playlist_server.start = lambda: None

threading.Thread(target=monitor.main, daemon=True).start()
real_time.sleep(2.0)

print(f"probes={probes['n']} recorded_waves={recorded['n']}")
ok = recorded["n"] >= 2
print("PASS: recording resumed after the blip" if ok else "FAIL: recorder stayed silent after the blip")
sys.exit(0 if ok else 1)
