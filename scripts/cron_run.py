#!/usr/bin/env python3
"""
yt-digest cron runner — outputs only the digest message (no debug logs).
Used by Hermes cron with no_agent=true for verbatim delivery.
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.main import run_pipeline

digest = run_pipeline(verbose=False)
print(digest)
