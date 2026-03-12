#!/bin/bash
# install_agent.sh — installs a launchd agent that runs scheduler.py
# The scheduler fetches at randomized intervals (7, 23, 30, 47, 62 min)
# launchd keeps it alive with KeepAlive=true so it restarts on crash/reboot.
# Run once after setup.sh:  bash install_agent.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="$SCRIPT_DIR/.venv/bin/python"
PLIST_LABEL="com.user.zillow-rss"
PLIST_DEST="$HOME/Library/LaunchAgents/${PLIST_LABEL}.plist"
LOG_OUT="$SCRIPT_DIR/launchd.log"
LOG_ERR="$SCRIPT_DIR/launchd.err"

if [ ! -f "$VENV_PYTHON" ]; then
    echo "ERROR: Virtual environment not found. Run 'bash setup.sh' first."
    exit 1
fi

echo "==> Writing launchd plist to $PLIST_DEST"

mkdir -p "$HOME/Library/LaunchAgents"

cat > "$PLIST_DEST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>${PLIST_LABEL}</string>

    <key>ProgramArguments</key>
    <array>
        <string>${VENV_PYTHON}</string>
        <string>${SCRIPT_DIR}/scheduler.py</string>
    </array>

    <!-- KeepAlive restarts the scheduler if it crashes or after a reboot -->
    <key>KeepAlive</key>
    <true/>

    <!-- Start as soon as the agent is loaded -->
    <key>RunAtLoad</key>
    <true/>

    <key>WorkingDirectory</key>
    <string>${SCRIPT_DIR}</string>

    <key>StandardOutPath</key>
    <string>${LOG_OUT}</string>

    <key>StandardErrorPath</key>
    <string>${LOG_ERR}</string>
</dict>
</plist>
PLIST

# Unload if already loaded (ignore error if not loaded)
launchctl unload "$PLIST_DEST" 2>/dev/null || true

echo "==> Loading launchd agent..."
launchctl load "$PLIST_DEST"

echo ""
echo "==> Agent installed!"
echo ""
echo "scheduler.py is now running in the background."
echo "It will fetch Zillow at random intervals (7, 23, 30, 47, 62 min)"
echo "and update:  $SCRIPT_DIR/feed.xml"
echo ""
echo "Useful commands:"
echo "  Check running:  launchctl list | grep zillow"
echo "  Scheduler log:  tail -f $SCRIPT_DIR/scheduler.log"
echo "  Fetch log:      tail -f $SCRIPT_DIR/zillow_rss.log"
echo "  Uninstall:      launchctl unload $PLIST_DEST && rm $PLIST_DEST"
echo ""
