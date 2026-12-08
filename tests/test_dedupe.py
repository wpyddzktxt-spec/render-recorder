#!/usr/bin/env python3
"""Regression test for the cross-model dedupe rule.

A model must never be skipped because of a chunk it recorded itself; only
another model's white-label copy of the same stream may be skipped
(KatrinBloom == JustKatrin, stripchat stream 21286181).

Before this rule, one CDN hiccup silenced a model for DEDUPE_SEC (15 min).
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("BOT_TOKEN", "test-token")
os.environ.setdefault("CHAT_ID", "1")
os.environ.setdefault("PORT", "10113")
os.environ.setdefault("PLAYLIST_PORT", "8803")

import monitor  # noqa: E402

NOW = 1_000_000.0
KEY = "21286181"
failures = []


def check(label, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {label}: got={got} want={want}")
    if not ok:
        failures.append(label)


check(
    "same model, 60s ago",
    monitor._is_mirror_duplicate("KatrinBloom", KEY, {KEY: ("KatrinBloom", NOW - 60)}, NOW),
    False,
)
check(
    "other model, 60s ago",
    monitor._is_mirror_duplicate("JustKatrin", KEY, {KEY: ("KatrinBloom", NOW - 60)}, NOW),
    True,
)
check(
    "other model, 1000s ago",
    monitor._is_mirror_duplicate("JustKatrin", KEY, {KEY: ("KatrinBloom", NOW - 1000)}, NOW),
    False,
)
check("no history", monitor._is_mirror_duplicate("KatrinBloom", KEY, {}, NOW), False)
check(
    "empty key",
    monitor._is_mirror_duplicate("KatrinBloom", "", {KEY: ("JustKatrin", NOW)}, NOW),
    False,
)

print("\nRESULT:", "ALL PASS" if not failures else f"{len(failures)} FAILED")
sys.exit(0 if not failures else 1)
