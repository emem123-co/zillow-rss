#!/usr/bin/env python3
"""
Zillow RSS Scheduler
====================
Runs zillow_rss.py at randomized intervals to mimic organic human browsing.

Interval pool (minutes): 7, 23, 30, 47, 62
Each cycle shuffles all five intervals into a random order before running
through them, so the pattern is never the same two cycles in a row.

This process runs forever.  The launchd agent (KeepAlive=true) will restart
it automatically if the Mac reboots or the process crashes.
"""

import logging
import random
import subprocess
import sys
import time
from pathlib import Path

# ── Configuration ─────────────────────────────────────────────────────────────

INTERVALS_MINUTES = [7, 23, 30, 47, 62]   # pool drawn from each cycle

BASE_DIR   = Path(__file__).parent
LOG_FILE   = BASE_DIR / "scheduler.log"
PYTHON     = sys.executable
SCRIPT     = str(BASE_DIR / "zillow_rss.py")

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)

# ── Helpers ───────────────────────────────────────────────────────────────────

def run_fetch() -> None:
    log.info("── Fetching now ──────────────────────────────────────")
    try:
        result = subprocess.run(
            [PYTHON, SCRIPT],
            timeout=300,   # 5-minute hard cap per run
        )
        if result.returncode != 0:
            log.error("zillow_rss.py exited with code %d", result.returncode)
    except subprocess.TimeoutExpired:
        log.error("zillow_rss.py timed out — skipping this cycle")
    except Exception as exc:
        log.error("Failed to launch zillow_rss.py: %s", exc)


def sleep_minutes(minutes: int) -> None:
    log.info("Next fetch in %d minutes  (~%s)", minutes,
             time.strftime("%H:%M", time.localtime(time.time() + minutes * 60)))
    time.sleep(minutes * 60)

# ── Main loop ─────────────────────────────────────────────────────────────────

def main() -> None:
    log.info("Zillow RSS Scheduler started  |  interval pool: %s min",
             sorted(INTERVALS_MINUTES))

    # Fetch immediately on first launch so the feed is populated right away
    run_fetch()

    cycle = 0
    while True:
        cycle += 1
        order = INTERVALS_MINUTES.copy()
        random.shuffle(order)
        log.info("Cycle %d — interval order: %s min", cycle, order)

        for minutes in order:
            sleep_minutes(minutes)
            run_fetch()


if __name__ == "__main__":
    main()
