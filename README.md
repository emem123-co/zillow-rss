# zillow-rss

Monitors Zillow for **new listings** and **price/status changes** in ZIP codes
**45230, 45255, 45244** and writes a standard RSS 2.0 feed you can subscribe to
in any RSS reader on your Mac.

---

## How it works

1. Every hour `zillow_rss.py` fetches the Zillow search page for each ZIP code
   and parses the embedded JSON data.
2. It compares results against `state.json` (saved from the previous run) to
   detect new listings and any price or status changes.
3. New events are prepended to `feed.xml` (RSS 2.0). Your RSS reader picks up
   the updated file automatically.

---

## Quick start

**Requirements:** macOS with Python 3.9+

```bash
# 1. Clone / navigate to the project folder
cd ~/zillow-rss

# 2. One-time setup (creates venv, installs deps, runs first fetch)
bash setup.sh

# 3. Install the hourly launchd agent (runs automatically in the background)
bash install_agent.sh
```

After `setup.sh` completes, open your RSS reader and subscribe to the feed as a
local file:

```
file:///Users/YOUR_USERNAME/zillow-rss/feed.xml
```

Replace `YOUR_USERNAME` with your macOS username, or copy the exact path printed
by `setup.sh`.

---

## RSS reader recommendations (macOS)

| App | How to add a local file feed |
|-----|------------------------------|
| **NetNewsWire** (free) | File → New Feed → paste `file:///…/feed.xml` |
| **Reeder** | + → Add Feed → paste path |
| **Vienna** (free) | File → Subscribe to Feed → paste path |
| **Any reader with HTTP** | Run `python3 -m http.server 8765` in the project dir and subscribe to `http://localhost:8765/feed.xml` |

---

## Project files

```
zillow-rss/
├── zillow_rss.py      # main script — fetcher, change detector, RSS writer
├── requirements.txt   # Python dependencies
├── setup.sh           # one-time setup
├── install_agent.sh   # installs hourly launchd background agent
├── feed.xml           # generated RSS feed (created on first run)
├── state.json         # persisted listing data (created on first run)
└── zillow_rss.log     # rolling log
```

---

## Manual usage

Run on demand at any time:

```bash
./.venv/bin/python zillow_rss.py
```

---

## Launchd agent management

```bash
# Check if agent is running
launchctl list | grep zillow

# Tail the log
tail -f zillow_rss.log

# Uninstall agent
launchctl unload ~/Library/LaunchAgents/com.user.zillow-rss.plist
rm ~/Library/LaunchAgents/com.user.zillow-rss.plist
```

---

## Troubleshooting

**Feed is empty / no listings found**
Zillow uses bot-detection. If requests are blocked you will see a warning in the
log. Try:
- Increasing `DELAY_SECS` in `zillow_rss.py` (e.g. `8` or `10`)
- Running the script less frequently — edit `StartInterval` in the installed
  plist at `~/Library/LaunchAgents/com.user.zillow-rss.plist`
  (`7200` = every 2 hours, `14400` = every 4 hours)
- Running while on a residential network (not a VPN or datacenter IP)

**Page structure changed**
Zillow occasionally restructures their Next.js page data. If `__NEXT_DATA__`
paths break, the fix is usually a one-line path update in `_extract_listings()`
in `zillow_rss.py`.

**Feed not updating in RSS reader**
Most readers cache aggressively. Force-refresh, or check that `zillow_rss.log`
shows a successful recent run.

---

## Configuration

Edit the top of `zillow_rss.py`:

```python
ZIP_CODES   = ["45230", "45255", "45244"]   # ZIP codes to monitor
MAX_ITEMS   = 200                            # max items kept in feed
DELAY_SECS  = 4                             # seconds between each ZIP request
```
