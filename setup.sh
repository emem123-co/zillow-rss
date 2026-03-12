#!/bin/bash
# setup.sh — one-time setup for zillow-rss on macOS
# Run this once from the project directory:  bash setup.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
PYTHON="python3"

echo "==> Setting up zillow-rss in $SCRIPT_DIR"

# ── 1. Create virtual environment ────────────────────────────────────────────
if [ ! -d "$VENV_DIR" ]; then
    echo "==> Creating Python virtual environment..."
    $PYTHON -m venv "$VENV_DIR"
else
    echo "==> Virtual environment already exists, skipping creation."
fi

# ── 2. Install dependencies ───────────────────────────────────────────────────
echo "==> Installing Python dependencies..."
"$VENV_DIR/bin/pip" install --upgrade pip --quiet
"$VENV_DIR/bin/pip" install -r "$SCRIPT_DIR/requirements.txt" --quiet
echo "    Done."

# ── 3. Run once to generate initial feed ─────────────────────────────────────
echo "==> Running zillow_rss.py to build initial feed..."
"$VENV_DIR/bin/python" "$SCRIPT_DIR/zillow_rss.py"

echo ""
echo "==> Setup complete!"
echo ""
echo "Your RSS feed is at:"
echo "    $SCRIPT_DIR/feed.xml"
echo ""
echo "Add it to your RSS reader as a local file:"
echo "    file://$SCRIPT_DIR/feed.xml"
echo ""
echo "To install the hourly launchd agent (runs automatically every hour), run:"
echo "    bash $SCRIPT_DIR/install_agent.sh"
echo ""
