# wsl2-chrome-cdp-e2e

**Stack:** Python 3.10+ | `websockets` | Chrome DevTools Protocol | Bash
**Port:** Chrome CDP on 9222 (configurable via `CDP_PORT`)

## What

Runs E2E browser tests from WSL2 against Windows Chrome via CDP. Exists specifically to bypass the Node.js/libuv `ECONNREFUSED` bug in WSL2 mirrored networking mode — Python's socket can reach Windows TCP ports; Node.js cannot.

## Quick Start

```bash
bash scripts/setup.sh                          # create e2e/.venv, install websockets
cp .env.example .env                           # configure URLs and ports
bash scripts/launch_chrome.sh                  # start Windows Chrome with CDP
bash scripts/check_services.sh                 # verify all services ready
e2e/.venv/bin/python3 e2e/run_tests.py         # run the test suite
```

## Commands

```bash
# Setup
bash scripts/setup.sh                          # one-time install

# Chrome
bash scripts/launch_chrome.sh                  # start Chrome CDP (port 9222)
bash scripts/launch_chrome.sh --kill           # stop all Chrome processes
curl -s http://localhost:9222/json/version      # verify CDP is live

# Services
bash scripts/check_services.sh                 # health-check frontend + backend + CDP

# Tests
e2e/.venv/bin/python3 e2e/run_tests.py         # run tests (exit 0 = all pass)

# Python syntax check
python3 -m py_compile scripts/cdp_client.py scripts/run_tests.py
```

## Architecture

```
scripts/
  setup.sh          # prerequisite checks, venv creation, pip install websockets
  launch_chrome.sh  # kills existing chrome, starts chrome.exe --remote-debugging-port
  check_services.sh # curl-checks frontend, backend, CDP
  cdp_client.py     # async CDPClient: WebSocket to CDP, single recv loop
  run_tests.py      # test runner template — adapt to your app
references/
  architecture.md   # network topology and CDP sequence diagrams
.env.example        # FRONTEND_URL, BACKEND_HEALTH_URL, CDP_PORT, CHROME_PROFILE_DIR
```

WSL2 Python opens an HTTP PUT to `localhost:9222/json/new` (creates a tab), then connects a WebSocket to the returned `webSocketDebuggerUrl`. A single `_recv_loop` coroutine dispatches responses by `id` to `Future` objects and collects events — this prevents `ConcurrencyError`.

## Key Files

```
scripts/cdp_client.py     CDPClient class — the core library; copy into your project
scripts/run_tests.py      test runner template; adapt selectors/routes to your app
scripts/setup.sh          one-command bootstrap
scripts/launch_chrome.sh  CDP-enabled Chrome launcher (supports --kill)
scripts/check_services.sh pre-test health check
.env.example              all configurable environment variables
references/architecture.md CDP sequence diagram and concurrency model explanation
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `FRONTEND_URL` | `http://localhost:5173` | Frontend dev server base URL |
| `BACKEND_HEALTH_URL` | `http://localhost:8000/health` | Backend health endpoint |
| `CDP_PORT` | `9222` | Chrome remote debugging port |
| `CHROME_PROFILE_DIR` | `C:\Temp\chrome-debug-profile` | Windows path for Chrome user data |

## CDPClient API

```python
client = await CDPClient.create()           # connects to localhost:CDP_PORT
await client.navigate(url)                  # navigate + wait for loadEventFired
value = await client.evaluate(js)           # run JS, return value
text  = await client.get_text(selector)     # element .textContent
vis   = await client.is_visible(selector)   # bool, offsetParent check
n     = await client.count(selector)        # querySelectorAll().length
await client.wait(ms)                       # sleep N milliseconds
await client.close()                        # cancel recv loop, close WS
```

## Extending CDPClient

```python
async def screenshot(self):
    result = await self.send("Page.captureScreenshot", {"format": "png"})
    return result.get("data")  # base64 PNG
```

See https://chromedevtools.github.io/devtools-protocol/ for all CDP domains.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).
