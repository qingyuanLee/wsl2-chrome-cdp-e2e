#!/bin/bash
# WSL2 Chrome E2E — service health check
# Checks frontend, backend, and Chrome CDP availability
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

FRONTEND_URL="${FRONTEND_URL:-http://localhost:5173/}"
BACKEND_HEALTH_URL="${BACKEND_HEALTH_URL:-http://localhost:8000/health}"
CDP_PORT="${CDP_PORT:-9222}"

ALL_OK=true

check_url() {
    local label="$1"
    local url="$2"
    echo -n "  $label ($url) ... "
    if curl -s -o /dev/null -w "%{http_code}" --connect-timeout 3 "$url" 2>/dev/null | grep -qE "^(200|30[0-9])$"; then
        echo -e "${GREEN}OK${NC}"
        return 0
    else
        echo -e "${RED}unreachable${NC}"
        ALL_OK=false
        return 1
    fi
}

echo "========================================="
echo " Service Health Check"
echo "========================================="
echo ""

echo "Frontend:"
check_url "Dev Server" "$FRONTEND_URL"

echo "Backend:"
check_url "Health endpoint" "$BACKEND_HEALTH_URL"

echo "Chrome CDP:"
CDP_URL="http://localhost:${CDP_PORT}/json/version"
echo -n "  Chrome CDP ($CDP_URL) ... "
CDP_RESP=$(curl -s --connect-timeout 3 "$CDP_URL" 2>/dev/null || echo "")
if echo "$CDP_RESP" | grep -q "webSocketDebuggerUrl"; then
    BROWSER=$(echo "$CDP_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin).get('Browser','?'))" 2>/dev/null || echo "?")
    echo -e "${GREEN}OK ($BROWSER)${NC}"
else
    echo -e "${RED}CDP unreachable${NC}"
    ALL_OK=false
fi

echo ""
if [ "$ALL_OK" = true ]; then
    echo -e "${GREEN}All services ready${NC}"
    exit 0
else
    echo -e "${RED}Some services unreachable${NC}"
    echo ""
    echo "Hints:"
    echo "  Frontend: npm run dev  (or your framework's dev command)"
    echo "  Backend:  python -m your_app.main  (or equivalent)"
    echo "  Chrome:   bash scripts/launch_chrome.sh"
    exit 1
fi
