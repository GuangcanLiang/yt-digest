#!/bin/bash
# yt-digest runner — called by cron job
set -e

cd "$HOME/yt-digest"

# Add project root to PYTHONPATH and run pipeline
# Output goes to stdout (cron captures it for delivery)
exec python3 -m src.main
