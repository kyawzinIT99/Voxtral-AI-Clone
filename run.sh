#!/bin/bash
# =============================================================================
# run.sh — One-command launcher for Voxtral TTS Voice Cloning
# =============================================================================
# Usage examples:
#
#   # Clone a single line
#   bash run.sh --ref my_voice.mp3 --text "Hello, this is my cloned voice."
#
#   # Batch generate from a script file (one line per sentence)
#   bash run.sh --ref my_voice.mp3 --batch my_script.txt
#
#   # Specify output folder
#   bash run.sh --ref my_voice.mp3 --batch script.txt --out capcut_audio/
#
#   # Force CPU (if MPS causes issues)
#   bash run.sh --ref my_voice.mp3 --text "Test" --device cpu
#
# Output MP3s appear in ./output/ (or your --out folder).
# Drag the output folder straight into CapCut!
# =============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/.venv"
PYTHON="$VENV/bin/python3"

# ── Check virtual environment exists ─────────────────────────────────────────
if [ ! -f "$PYTHON" ]; then
  echo "❌  Virtual environment not found."
  echo "    Run setup first:  bash install.sh"
  exit 1
fi

# ── Activate venv ─────────────────────────────────────────────────────────────
source "$VENV/bin/activate"

# ── Show header ───────────────────────────────────────────────────────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🎙  Voxtral TTS · Local Voice Clone"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# ── Parse --ref shorthand to show a friendly message ─────────────────────────
for arg in "$@"; do
  if [[ "$arg" == *.mp3 || "$arg" == *.wav || "$arg" == *.m4a ]]; then
    REF_FILE="$arg"
  fi
done

# ── Forward all arguments to voice_clone.py ───────────────────────────────────
"$PYTHON" "$SCRIPT_DIR/voice_clone.py" "$@"

# ── Post-run summary ──────────────────────────────────────────────────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅  Done!  Output MP3s are in: ./output/"
echo "  🎬  Open CapCut → Import Media → select the folder"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
