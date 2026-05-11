#!/bin/bash
# WSL2 Chrome E2E — one-command installer
# Checks prerequisites, creates venv, installs dependencies
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "========================================="
echo " WSL2 Chrome E2E Setup"
echo "========================================="
echo ""

# ── 1. Python version check ──
echo -n "[1/5] Checking Python version ... "
PY_VER=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || echo "0")
PY_MAJOR=$(echo "$PY_VER" | cut -d. -f1)
PY_MINOR=$(echo "$PY_VER" | cut -d. -f2)
if [ "$PY_MAJOR" -ge 3 ] && [ "$PY_MINOR" -ge 10 ]; then
    echo -e "${GREEN}Python $PY_VER${NC}"
else
    echo -e "${RED}Requires Python 3.10+, found: $PY_VER${NC}"
    exit 1
fi

# ── 2. curl check ──
echo -n "[2/5] Checking curl ... "
if command -v curl &>/dev/null; then
    echo -e "${GREEN}$(curl --version | head -1 | cut -d' ' -f1-2)${NC}"
else
    echo -e "${RED}curl not found${NC}"
    exit 1
fi

# ── 3. Windows Chrome path check ──
echo -n "[3/5] Checking Windows Chrome ... "
CHROME="/mnt/c/Program Files/Google/Chrome/Application/chrome.exe"
if [ -f "$CHROME" ]; then
    echo -e "${GREEN}found${NC}"
else
    CHROME_ALT="/mnt/c/Program Files (x86)/Google/Chrome/Application/chrome.exe"
    if [ -f "$CHROME_ALT" ]; then
        CHROME="$CHROME_ALT"
        echo -e "${GREEN}found (x86)${NC}"
    else
        echo -e "${YELLOW}not found — confirm Chrome is installed on Windows${NC}"
    fi
fi

# ── 4. Create venv ──
echo -n "[4/5] Creating Python virtual environment ... "
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"

PROJECT_E2E="$(pwd)/e2e"
if [ -d "$PROJECT_E2E" ] || mkdir -p "$PROJECT_E2E" 2>/dev/null; then
    VENV_DIR="$PROJECT_E2E/.venv"
else
    VENV_DIR="$SKILL_DIR/.venv"
fi

if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR" 2>&1 | tail -1
    echo -e "${GREEN}created at $VENV_DIR${NC}"
else
    echo -e "${GREEN}already exists${NC}"
fi

# ── 5. Install dependencies ──
echo -n "[5/5] Installing websockets ... "
"$VENV_DIR/bin/pip" install --quiet websockets 2>&1 | tail -1
echo -e "${GREEN}done${NC}"

echo ""
echo "========================================="
echo -e " ${GREEN}Setup complete!${NC}"
echo ""
echo " Next steps:"
echo "   1. Launch Chrome:   bash scripts/launch_chrome.sh"
echo "   2. Check services:  bash scripts/check_services.sh"
echo "   3. Run tests:       e2e/.venv/bin/python3 e2e/run_tests.py"
echo "========================================="
