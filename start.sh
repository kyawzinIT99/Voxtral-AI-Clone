#!/bin/bash
# =============================================================================
# start.sh — Launch the Voxtral TTS Web UI
# =============================================================================
# Usage:  bash start.sh
# Then open your browser at:  http://localhost:5050
# =============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/.venv"
PYTHON="$VENV/bin/python3"
PIP="$VENV/bin/pip"

# ── Check venv ────────────────────────────────────────────────────────────────
if [ ! -f "$PYTHON" ]; then
  echo "❌  Virtual environment not found. Run setup first:"
  echo "    bash install.sh"
  exit 1
fi

# ── Activate ──────────────────────────────────────────────────────────────────
source "$VENV/bin/activate"

# ── Install Flask if missing ──────────────────────────────────────────────────
if ! "$PYTHON" -c "import flask" &>/dev/null; then
  echo "Installing Flask..."
  "$PIP" install flask --quiet
fi

# ── Launch ────────────────────────────────────────────────────────────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🎙  Voxtral TTS Web UI"
echo "  →  http://localhost:5050"
echo "  Stop: Ctrl+C"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Open browser after 1.5s
(sleep 1.5 && open http://localhost:5050) &

"$PYTHON" "$SCRIPT_DIR/app.py"
