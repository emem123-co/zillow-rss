#!/bin/bash
# install_agent.sh — installs a launchd agent that runs zillow_rss.py every hour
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
        <string>${SCRIPT_DIR}/zillow_rss.py</string>
    </array>

    <!-- Run every hour (3600 seconds) -->
    <key>StartInterval</key>
    <integer>3600</integer>

    <!-- Also run immediately when the agent is loaded -->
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
echo "==> Agent installed and running!"
echo ""
echo "It will fetch Zillow data every hour and update:"
echo "    $SCRIPT_DIR/feed.xml"
echo ""
echo "Useful commands:"
echo "  Check status:  launchctl list | grep zillow"
echo "  View log:      tail -f $SCRIPT_DIR/zillow_rss.log"
echo "  Uninstall:     launchctl unload $PLIST_DEST && rm $PLIST_DEST"
echo ""
