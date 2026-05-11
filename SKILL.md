---
name: wsl2-chrome-e2e
description: |
  Run E2E browser tests from WSL2 by controlling Windows Chrome via CDP (Chrome DevTools Protocol).
  Use when developing in WSL2 and needing automated browser testing against Windows Chrome —
  especially when "WSL2 browser testing", "Windows Chrome automation", or "CDP connection" is mentioned.
  Also useful for any scenario requiring WSL2 to control the host machine's browser.
---

# WSL2 → Windows Chrome E2E Testing

## Background

Running E2E tests from WSL2 has a known blocker: **Node.js/libuv cannot connect to Windows-side TCP ports in WSL2 mirrored network mode**. While `curl` and Python's `socket` can reach `localhost:9222` (Chrome CDP) just fine, Node.js `http.get()` and `fetch()` both fail with `ECONNREFUSED`.

This means Playwright (which embeds a Node.js driver in both its JS and Python versions) cannot connect to Windows Chrome from WSL2.

**Solution:** Use pure Python + `websockets` to communicate directly with the Chrome DevTools Protocol (CDP) WebSocket, bypassing Node.js entirely.

## Prerequisites

- Windows 11 + WSL2 (mirrored networking mode)
- Google Chrome installed on Windows
- Python 3.10+ in WSL2

## File Structure

```
wsl2-chrome-e2e/
├── SKILL.md
├── scripts/
│   ├── setup.sh           # One-command install
│   ├── cdp_client.py      # CDP client library
│   ├── launch_chrome.sh   # Launch Windows Chrome with CDP
│   ├── check_services.sh  # Service health check
│   └── run_tests.py       # E2E test runner (template)
└── references/
    └── architecture.md    # Architecture notes
```

## Workflow

### Phase 0: Install

```bash
bash scripts/setup.sh
```

This script:
1. Checks Python version, curl, and Chrome path
2. Creates a Python virtual environment (`e2e/.venv/`)
3. Installs the `websockets` dependency
4. Verifies CDP connectivity

### Phase 1: Launch Chrome (CDP mode)

```bash
bash scripts/launch_chrome.sh
```

Runs Windows `chrome.exe` from WSL2 with `--remote-debugging-port=9222`.

Verify:
```bash
curl -s http://localhost:9222/json/version
```

Should return JSON containing `webSocketDebuggerUrl`.

### Phase 2: Check services

```bash
bash scripts/check_services.sh
```

Checks: frontend (`FRONTEND_URL`), backend (`BACKEND_HEALTH_URL`), Chrome CDP.

### Phase 3: Write tests

Adapt `scripts/run_tests.py` to your application. Core pattern:

```python
from cdp_client import CDPClient

async def my_test(client):
    await client.navigate("http://localhost:5173/")
    text = await client.get_text("h1")
    assert "My App" in text
```

Available `CDPClient` methods:

| Method | Description |
|--------|-------------|
| `navigate(url)` | Navigate and wait for page load |
| `evaluate(js)` | Execute JavaScript and return value |
| `get_text(selector)` | Get element text content |
| `is_visible(selector)` | Check element visibility |
| `count(selector)` | Count matching elements |
| `wait(ms)` | Sleep for milliseconds |
| `close()` | Close CDP connection |

### Phase 4: Run tests

```bash
e2e/.venv/bin/python3 e2e/run_tests.py
```

### Phase 5: Clean up

```bash
bash scripts/launch_chrome.sh --kill
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `FRONTEND_URL` | `http://localhost:5173` | Frontend base URL |
| `BACKEND_HEALTH_URL` | `http://localhost:8000/health` | Backend health endpoint |
| `CDP_PORT` | `9222` | Chrome remote debugging port |
| `CHROME_PROFILE_DIR` | `C:\Temp\chrome-debug-profile` | Chrome user data dir |

## Troubleshooting

### curl connects to CDP but Python doesn't
Make sure you're using `e2e/.venv/bin/python3` (with `websockets` installed), not the system `python3`.

### Chrome starts but CDP is unreachable
An existing Chrome instance may be running without CDP. Run `bash scripts/launch_chrome.sh --kill` first, then relaunch.

### navigate returns but page is blank
Check that your frontend dev server is running (`curl localhost:5173`).

### Node.js reports ECONNREFUSED
This is expected — the entire point of this skill is to bypass Node.js. Do not attempt to connect via Node.js/Playwright.

## CDP Client Design Notes

`cdp_client.py` key design decisions:

1. **Single recv loop + Future dispatch:** One background coroutine reads WebSocket messages and dispatches them by `id` to the matching `Future`. Events (no `id`) go into an event queue. Avoids concurrent reads across coroutines.

2. **Page-level target connection:** Creates a new tab via HTTP PUT to `/json/new?url=about:blank`, gets a page-level WebSocket URL. Page-level connections support `Page.enable`, `Page.navigate`, etc. directly.

3. **navigate waits for loadEventFired:** After sending the navigate command, polls the event queue for `Page.loadEventFired` before returning, ensuring the page is fully loaded.

## Extending CDP Capabilities

For additional CDP commands, see `references/architecture.md` or the [Chrome DevTools Protocol docs](https://chromedevtools.github.io/devtools-protocol/).

Example of adding a new method:
```python
async def screenshot(self):
    result = await self.send("Page.captureScreenshot", {"format": "png"})
    return result.get("data")  # base64 PNG
```
