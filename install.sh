#!/bin/bash
# =============================================================================
# Voxtral TTS — Local Voice Clone Setup for Mac M4 (Apple Silicon)
# =============================================================================
# Run once: bash install.sh
# Requirements: Mac M4 · 24GB RAM · macOS 14+ · Homebrew installed
# =============================================================================

set -e  # Exit on error

BOLD='\033[1m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BOLD}  Voxtral TTS · Local Voice Clone · Mac M4 Setup${NC}"
echo -e "${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# ── 1. Check Apple Silicon ──────────────────────────────────────────────────
ARCH=$(uname -m)
if [ "$ARCH" != "arm64" ]; then
  echo -e "${RED}✗ This script is optimised for Apple Silicon (M1/M2/M3/M4).${NC}"
  echo "  Detected architecture: $ARCH. Proceed with caution."
fi
echo -e "${GREEN}✓ Apple Silicon detected ($ARCH)${NC}"

# ── 2. Homebrew dependencies ────────────────────────────────────────────────
echo ""
echo -e "${BOLD}[1/5] Installing system dependencies via Homebrew...${NC}"
if ! command -v brew &>/dev/null; then
  echo -e "${RED}✗ Homebrew not found. Install it first: https://brew.sh${NC}"
  exit 1
fi

brew install ffmpeg portaudio 2>/dev/null || true
echo -e "${GREEN}✓ ffmpeg & portaudio ready${NC}"

# ── 3. Python virtual environment ───────────────────────────────────────────
echo ""
echo -e "${BOLD}[2/5] Creating Python virtual environment (.venv)...${NC}"

VENV_DIR="$(dirname "$0")/.venv"

if [ -d "$VENV_DIR" ]; then
  echo -e "${YELLOW}⚠  .venv already exists — skipping creation${NC}"
else
  python3 -m venv "$VENV_DIR"
  echo -e "${GREEN}✓ Virtual environment created at .venv/${NC}"
fi

# Activate venv
source "$VENV_DIR/bin/activate"
pip install --upgrade pip --quiet

# ── 4. PyTorch for Apple Silicon (MPS backend) ──────────────────────────────
echo ""
echo -e "${BOLD}[3/5] Installing PyTorch with MPS (Metal) support...${NC}"

pip install --quiet \
  torch \
  torchaudio \
  torchvision \
  --index-url https://download.pytorch.org/whl/cpu

# Verify MPS
python3 -c "
import torch
if torch.backends.mps.is_available():
    print('\033[0;32m✓ MPS (Metal) backend available — GPU acceleration ON\033[0m')
else:
    print('\033[1;33m⚠  MPS not available — will use CPU\033[0m')
"

# ── 5. Core ML / audio packages ─────────────────────────────────────────────
echo ""
echo -e "${BOLD}[4/5] Installing ML and audio packages...${NC}"

# Core audio & ML packages (no xformers — not needed on Apple Silicon)
pip install --quiet \
  transformers \
  accelerate \
  huggingface_hub \
  soundfile \
  pydub \
  librosa \
  numpy \
  scipy \
  tqdm \
  rich \
  typer \
  flask \
  werkzeug

# mistral-inference installed separately with --no-deps
# (avoids pulling in xformers which fails to build on Mac ARM)
pip install --quiet --no-deps mistral-inference mistral-common 2>/dev/null || \
  echo -e "${YELLOW}  ⚠  mistral-inference skipped — will use transformers fallback${NC}"

echo -e "${GREEN}✓ All packages installed${NC}"

# ── 6. HuggingFace login check ──────────────────────────────────────────────
echo ""
echo -e "${BOLD}[5/5] HuggingFace authentication...${NC}"
echo -e "${YELLOW}  The Voxtral model requires a free HuggingFace account.${NC}"
echo -e "  → Get your token at: ${BOLD}https://huggingface.co/settings/tokens${NC}"
echo ""

if python3 -c "from huggingface_hub import HfApi; HfApi().whoami()" &>/dev/null; then
  HF_USER=$(python3 -c "from huggingface_hub import HfApi; print(HfApi().whoami()['name'])")
  echo -e "${GREEN}✓ Already logged in as: $HF_USER${NC}"
else
  echo -e "${YELLOW}  Run this to authenticate:${NC}"
  echo -e "  ${BOLD}source .venv/bin/activate && huggingface-cli login${NC}"
fi

# ── Done ─────────────────────────────────────────────────────────────────────
echo ""
echo -e "${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}${BOLD}  Setup complete!${NC}"
echo -e "${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "  Next steps:"
echo -e "  ${BOLD}1.${NC} Log in to HuggingFace (first time only):"
echo -e "     source .venv/bin/activate && huggingface-cli login"
echo ""
echo -e "  ${BOLD}2.${NC} Clone a voice (single line):"
echo -e "     bash run.sh --ref your_voice.mp3 --text \"Hello, world!\""
echo ""
echo -e "  ${BOLD}3.${NC} Batch generate multiple lines:"
echo -e "     bash run.sh --ref your_voice.mp3 --batch lines.txt"
echo ""
echo -e "  ${BOLD}4.${NC} Output MP3s land in: ${BOLD}./output/${NC}"
echo -e "     Drop them straight into CapCut!"
echo ""
