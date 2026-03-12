# zillow-rss

Monitors Zillow for **new listings** and **price/status changes** in ZIP codes
**45230, 45255, 45244** and writes a standard RSS 2.0 feed you can subscribe to
in any RSS reader — on your Mac or your phone.

---

## How it works

1. `scheduler.py` runs continuously in the background, sleeping for a
   randomly-ordered sequence of intervals — **7, 23, 30, 47, and 62 minutes**
   — to mimic organic human browsing patterns.
2. At each interval it calls `zillow_rss.py`, which fetches the Zillow search
   page for each ZIP code and parses the embedded JSON.
3. New listings and price/status changes are prepended to `feed.xml` (RSS 2.0).
4. Your RSS reader picks up the updated file.

---

## Quick start — your Mac laptop

**Requirements:** macOS with Python 3.9+
Open **Terminal.app** (or iTerm) and run:

```bash
# Navigate into the project folder (adjust path as needed)
cd ~/zillow-rss

# Step 1 — one-time setup: creates .venv, installs deps, builds initial feed
bash setup.sh

# Step 2 — install the background agent (starts automatically, survives reboots)
bash install_agent.sh
```

### "Which username?"

The username is your **macOS account name** — the short name shown in
System Settings → Users & Groups, or run this in Terminal to see it:

```bash
whoami
```

So if `whoami` prints `jsmith`, your feed path is:

```
file:///Users/jsmith/zillow-rss/feed.xml
```

---

## Subscribe in an RSS reader

### On your Mac

Add the feed as a local file in any reader:

```
file:///Users/YOUR_USERNAME/zillow-rss/feed.xml
```

| App | How to add |
|-----|------------|
| **NetNewsWire** (free) | File → New Feed → paste the path above |
| **Reeder** | + → Add Feed → paste the path |
| **Vienna** (free) | File → Subscribe to Feed → paste the path |

### On your iPhone / Android

Local files aren't directly reachable from a phone, but you can serve the
feed over your home WiFi in one step:

```bash
bash serve.sh
```

That prints a URL like `http://192.168.1.42:8765/feed.xml` — paste that into
any mobile RSS reader while your phone is on the same WiFi network.

**Leave `serve.sh` running** in a Terminal tab whenever you want mobile access
(or open it only when you want to refresh).

Recommended mobile RSS apps:

| App | Platform | Notes |
|-----|----------|-------|
| **NetNewsWire** | iOS (free) | Add feed → paste the `http://…` URL |
| **Reeder** | iOS | + → Add Feed |
| **Feeder** | Android (free) | + → Add by URL |
| **Inoreader** | iOS / Android | + → Add feed URL |

---

## Project files

```
zillow-rss/
├── zillow_rss.py      # fetcher + change detector + RSS writer
├── scheduler.py       # randomized-interval loop (7, 23, 30, 47, 62 min)
├── serve.sh           # serves feed.xml over HTTP for phone access
├── requirements.txt   # Python deps (requests, beautifulsoup4, lxml)
├── setup.sh           # one-time setup
├── install_agent.sh   # installs launchd background agent
├── feed.xml           # generated RSS feed  ← subscribe to this
├── state.json         # persisted listing data for change detection
├── zillow_rss.log     # per-fetch log
└── scheduler.log      # scheduler timing log
```

---

## Monitoring & management

```bash
# Is the agent running?
launchctl list | grep zillow

# Watch the scheduler decide when to fetch next
tail -f scheduler.log

# Watch individual fetch runs
tail -f zillow_rss.log

# Uninstall the background agent
launchctl unload ~/Library/LaunchAgents/com.user.zillow-rss.plist
rm ~/Library/LaunchAgents/com.user.zillow-rss.plist
```

---

## Troubleshooting

**No listings / blocked requests**

Zillow uses bot-detection. If you see warnings in `zillow_rss.log`, try:
- The randomized intervals already help significantly
- Increase `DELAY_SECS` in `zillow_rss.py` (default `4` — try `6` or `8`)
- Make sure you are on a residential network, not a VPN or datacenter IP

**Page structure changed**

If `__NEXT_DATA__` parsing breaks after a Zillow site update, the fix is
usually a one-line path change in `_extract_listings()` in `zillow_rss.py`.

**Feed not refreshing in RSS reader**

Most readers cache aggressively. Force-refresh, or check that `scheduler.log`
shows recent fetch activity.

---

## Configuration

Edit the top of each file to adjust behavior:

**`scheduler.py`**
```python
INTERVALS_MINUTES = [7, 23, 30, 47, 62]   # pool of intervals (minutes)
```

**`zillow_rss.py`**
```python
ZIP_CODES   = ["45230", "45255", "45244"]   # ZIP codes to monitor
MAX_ITEMS   = 200                            # max items kept in the feed
DELAY_SECS  = 4                             # pause between ZIP requests
```

**`serve.sh`**
```bash
PORT=8765   # change if this port is already in use
```
