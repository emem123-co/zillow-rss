#!/bin/bash
# serve.sh — serves feed.xml over HTTP on your local network
#
# This lets you subscribe from your phone or any other device on the same WiFi.
#
# Usage:  bash serve.sh
# Then on your phone, subscribe to:  http://<YOUR_MAC_IP>:8765/feed.xml
#
# Your Mac's local IP is printed when this script starts.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT=8765

# Find the Mac's local WiFi IP
MAC_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo "unknown")

echo ""
echo "==> Serving zillow-rss feed on your local network"
echo ""
if [ "$MAC_IP" != "unknown" ]; then
    echo "    Subscribe to this URL on your phone (must be on the same WiFi):"
    echo ""
    echo "        http://${MAC_IP}:${PORT}/feed.xml"
    echo ""
else
    echo "    Could not detect your Mac's IP automatically."
    echo "    Go to System Settings → Wi-Fi → Details to find your IP, then use:"
    echo "        http://<YOUR_IP>:${PORT}/feed.xml"
    echo ""
fi
echo "    Press Ctrl+C to stop the server."
echo ""

cd "$SCRIPT_DIR"
python3 -m http.server "$PORT"
