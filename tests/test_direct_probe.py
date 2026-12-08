#!/usr/bin/env python3
"""Direct CDN probe must rescue a false "offline" but never invent a stream.

Two behaviours are pinned:
  * mirror says count=0, CDN master is playable -> check_live returns it;
  * mirror says count=0, CDN media is unavailable -> check_live stays None
    (an offline model must not start endless failing waves).
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("BOT_TOKEN", "test-token")
os.environ.setdefault("CHAT_ID", "1")
os.environ.setdefault("PORT", "10116")
os.environ.setdefault("PLAYLIST_PORT", "8806")

import monitor  # noqa: E402

FAILS = []


def check(label, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {label}: got={got!r} want={want!r}")
    if not ok:
        FAILS.append(label)


class FakeResp:
    def __init__(self, payload):
        self.status_code = 200
        self._p = payload

    def json(self):
        return self._p


monitor.MODELS = {"KatrinBloom": {"platform": "stripchat", "check_url": "x", "extract": "_extract_stripchat"}}
monitor.requests.get = lambda *a, **k: FakeResp({"count": 0, "models": []})

# 1. CDN says the stream is playable -> rescue the false offline.
monitor._probe_hls = lambda url, headers: ("http://127.0.0.1:8806/playlist.m3u8", 3, 1391104)
live = monitor.check_live("KatrinBloom")
check("rescued from direct probe", bool(live), True)
check("source is direct", (live or {}).get("source"), "direct")
check("key is model id", (live or {}).get("key"), "21286181")

# 2. CDN has no playable media -> stay offline (no phantom recording).
monitor._probe_hls = lambda url, headers: None
check("offline stays offline", monitor.check_live("KatrinBloom"), None)

print("\nRESULT:", "ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
sys.exit(0 if not FAILS else 1)
