#!/bin/bash
# WSL2 → Windows Chrome CDP launcher
# Usage: bash scripts/launch_chrome.sh [--kill]

CHROME="/mnt/c/Program Files/Google/Chrome/Application/chrome.exe"
DEBUG_PORT="${CDP_PORT:-9222}"
USER_DATA="${CHROME_PROFILE_DIR:-C:\\Temp\\chrome-debug-profile}"

if [ "$1" = "--kill" ]; then
    powershell.exe -Command "Stop-Process -Name chrome -Force -ErrorAction SilentlyContinue" 2>/dev/null
    echo "Chrome stopped"
    exit 0
fi

mkdir -p /mnt/c/Temp/chrome-debug-profile 2>/dev/null
powershell.exe -Command "Stop-Process -Name chrome -Force -ErrorAction SilentlyContinue" 2>/dev/null
sleep 1

"$CHROME" \
    --remote-debugging-port="$DEBUG_PORT" \
    --user-data-dir="$USER_DATA" \
    --no-first-run \
    --no-default-browser-check \
    > /dev/null 2>&1 &

sleep 3

if curl -s http://localhost:$DEBUG_PORT/json/version > /dev/null 2>&1; then
    echo "Chrome CDP ready (port $DEBUG_PORT)"
else
    echo "Chrome CDP failed to start"
    exit 1
fi
