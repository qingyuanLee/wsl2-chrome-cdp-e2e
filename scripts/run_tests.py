#!/usr/bin/env python3
"""
WSL2 Chrome CDP E2E test runner template.

Runs against Windows Chrome from WSL2 via CDP (Chrome DevTools Protocol).
Uses pure Python websockets to bypass the WSL2 Node.js networking bug.

Usage:
    e2e/.venv/bin/python3 e2e/run_tests.py

Environment variables:
    FRONTEND_URL        Frontend base URL (default: http://localhost:5173)
    BACKEND_HEALTH_URL  Backend health endpoint (default: http://localhost:8000/health)
    CDP_PORT            Chrome CDP port (default: 9222)
"""

import asyncio
import json
import os
import sys
import urllib.request
from cdp_client import CDPClient

PASS = 0
FAIL = 0
ERRORS = []

FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")
BACKEND_HEALTH_URL = os.environ.get("BACKEND_HEALTH_URL", "http://localhost:8000/health")
CDP_PORT = os.environ.get("CDP_PORT", "9222")


def http_get(url):
    """Make an HTTP GET request and return (status, json_body)."""
    try:
        resp = urllib.request.urlopen(url, timeout=10)
        body = json.loads(resp.read())
        return resp.status, body
    except Exception as e:
        return None, str(e)


async def test(name, fn, *args):
    global PASS, FAIL, ERRORS
    try:
        await fn(*args)
        PASS += 1
        print(f"  PASS  {name}")
    except AssertionError as e:
        FAIL += 1
        ERRORS.append(f"  FAIL  {name}: {e}")
        print(f"  FAIL  {name}: {e}")
    except Exception as e:
        FAIL += 1
        ERRORS.append(f"  ERROR {name}: {e}")
        print(f"  ERROR {name}: {e}")


# ── Browser tests ───────────────────────────────────────────────────
# Replace these with tests that target YOUR application's selectors and routes.


async def test_page_loads(client):
    """Basic: homepage loads and renders an h1."""
    await client.navigate(f"{client.base_url}/")
    text = await client.get_text("h1")
    assert text, f"expected an h1 element, got: {text!r}"


async def test_about_page(client):
    """Basic: /about route is reachable."""
    await client.navigate(f"{client.base_url}/about")
    await client.wait(500)
    visible = await client.is_visible("body")
    assert visible, "body not visible on /about"


# ── API tests (no browser needed) ──────────────────────────────────


async def test_health_api(_client=None):
    """Backend health endpoint returns 200."""
    status, body = http_get(BACKEND_HEALTH_URL)
    assert status == 200, f"health status={status}, body={body}"


# ── Main ───────────────────────────────────────────────────────────


async def main():
    global PASS, FAIL, ERRORS

    print("\n=== WSL2 Chrome CDP E2E Tests ===\n")

    # Check CDP connectivity
    cdp_url = f"http://localhost:{CDP_PORT}/json/version"
    try:
        resp = urllib.request.urlopen(cdp_url, timeout=5)
        cdp_info = json.loads(resp.read())
        print(f"Chrome: {cdp_info.get('Browser', 'unknown')}")
    except Exception as e:
        print(f"FAIL  Chrome CDP unreachable: {e}")
        print(f"      Run first: bash scripts/launch_chrome.sh")
        sys.exit(1)

    # Connect browser
    print(f"Connecting to CDP (port {CDP_PORT})...")
    client = await CDPClient.create(cdp_host=f"http://localhost:{CDP_PORT}")
    client.base_url = FRONTEND_URL
    print("Connected\n")

    # Browser tests
    print("── Browser tests ──")
    await test("Homepage loads h1", test_page_loads, client)
    await test("/about route reachable", test_about_page, client)

    # API tests
    print("\n── API tests ──")
    await test("Backend health endpoint", test_health_api)

    await client.close()

    # Summary
    total = PASS + FAIL
    print(f"\n{'='*40}")
    print(f"Result: {PASS}/{total} passed, {FAIL} failed")
    if ERRORS:
        for e in ERRORS:
            print(e)
    print(f"{'='*40}")

    return FAIL == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
