# wsl2-chrome-cdp-e2e

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Run E2E browser tests from WSL2 by connecting to Windows Chrome via CDP (Chrome DevTools Protocol) — bypasses the Node.js/libuv TCP bug in WSL2 mirrored networking mode using pure Python websockets.

## The Problem

In WSL2 mirrored networking mode, **Node.js (and therefore Playwright) cannot connect to Windows-side TCP ports**. The connection fails with `ECONNREFUSED` even though `curl` and Python's `socket` can reach the same address without issue. This is a known libuv bug that affects all Node.js-based browser automation tools.

```
curl localhost:9222             → works
Python socket 127.0.0.1:9222   → works
Node.js http.get 127.0.0.1:9222 → ECONNREFUSED
Playwright connectOverCDP       → fails
```

## The Solution

Skip Node.js entirely. Use Python's `websockets` library to speak directly to Chrome's CDP WebSocket endpoint. No Playwright, no Node.js driver — just a thin Python client over a raw WebSocket connection.

```
WSL2 Python  →  WebSocket  →  Chrome CDP (Windows)
              (pure Python, no libuv)
```

## Prerequisites

| Requirement | Version | Notes |
|-------------|---------|-------|
| Windows | 11 | Required for WSL2 mirrored networking |
| WSL2 | any | Must be in **mirrored** networking mode |
| Google Chrome | any | Installed on Windows (not in WSL2) |
| Python | 3.10+ | In WSL2 |
| curl | any | In WSL2, for health checks |

To enable mirrored networking, add to `%USERPROFILE%\.wslconfig`:
```ini
[wsl2]
networkingMode=mirrored
```

## Quick Start

```bash
# 1. Clone
git clone https://github.com/qingyuanLee/wsl2-chrome-cdp-e2e.git
cd wsl2-chrome-cdp-e2e

# 2. Install dependencies (creates e2e/.venv with websockets)
bash scripts/setup.sh

# 3. Copy and edit environment variables
cp .env.example .env

# 4. Launch Windows Chrome with CDP enabled
bash scripts/launch_chrome.sh

# 5. Verify services, then run tests
bash scripts/check_services.sh
e2e/.venv/bin/python3 e2e/run_tests.py
```

## Environment Variables

All configuration is via environment variables. Copy `.env.example` to `.env` and adjust:

| Variable | Default | Description |
|----------|---------|-------------|
| `FRONTEND_URL` | `http://localhost:5173` | Frontend dev server base URL |
| `BACKEND_HEALTH_URL` | `http://localhost:8000/health` | Backend health check endpoint |
| `CDP_PORT` | `9222` | Chrome remote debugging port |
| `CHROME_PROFILE_DIR` | `C:\Temp\chrome-debug-profile` | Windows path for Chrome user data directory |

## CDPClient API

`scripts/cdp_client.py` provides a minimal async client for browser automation. Copy it into your project's `e2e/` directory alongside `run_tests.py`.

```python
from cdp_client import CDPClient

client = await CDPClient.create()   # opens a new tab, connects WebSocket
```

| Method | Signature | Description |
|--------|-----------|-------------|
| `navigate` | `navigate(url: str)` | Navigate to URL and wait for `Page.loadEventFired` |
| `evaluate` | `evaluate(js: str) -> Any` | Execute JavaScript and return the value |
| `get_text` | `get_text(selector: str) -> str` | Get trimmed text content of a CSS selector |
| `is_visible` | `is_visible(selector: str) -> bool` | Check if an element has a non-null `offsetParent` |
| `count` | `count(selector: str) -> int` | Count elements matching a CSS selector |
| `wait` | `wait(ms: int)` | Sleep for `ms` milliseconds |
| `close` | `close()` | Cancel recv loop and close WebSocket |

### Usage example

```python
import asyncio
from cdp_client import CDPClient

async def run():
    client = await CDPClient.create()
    await client.navigate("http://localhost:5173/")
    heading = await client.get_text("h1")
    assert "My App" in heading, f"unexpected heading: {heading!r}"
    count = await client.count(".product-card")
    assert count > 0, "no product cards found"
    await client.close()

asyncio.run(run())
```

## Architecture

```
+----------------------------------------------------------+
| Windows 11                                               |
|  +------------------------------------------+           |
|  | Chrome (--remote-debugging-port=9222)    |           |
|  | 127.0.0.1:9222  (Windows TCP stack)      |           |
|  +--------------------+---------------------+           |
|                       |                                  |
|  +--------------------+------------------------------+   |
|  | WSL2 (mirrored networking)                       |   |
|  |                                                  |   |
|  |   curl localhost:9222           -> OK (socket)   |   |
|  |   Python socket 127.0.0.1:9222  -> OK            |   |
|  |   Node.js http.get 127.0.0.1:9222 -> ECONNREFUSED|   |
|  |   Playwright connectOverCDP     -> fails         |   |
|  |                                                  |   |
|  |   Solution: Python + websockets -> CDP WebSocket |   |
|  +--------------------------------------------------+   |
+----------------------------------------------------------+
```

### CDP connection sequence

```
1. HTTP PUT http://localhost:9222/json/new?url=about:blank
   -> {"webSocketDebuggerUrl": "ws://localhost:9222/devtools/page/XXX", ...}

2. websockets.connect("ws://localhost:9222/devtools/page/XXX")

3. Send CDP command:   {"id": 1, "method": "Page.enable", "params": {}}
   Receive response:   {"id": 1, "result": {}}

4. Receive CDP event:  {"method": "Page.loadEventFired", "params": {...}}
```

### Concurrency model

`CDPClient` runs a single `_recv_loop` coroutine that owns all `ws.recv()` calls. Responses are dispatched to per-command `Future` objects; events go into a list. This prevents the `ConcurrencyError` that occurs when multiple coroutines call `recv()` concurrently.

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `curl` reaches CDP but Python fails | Wrong Python binary | Use `e2e/.venv/bin/python3` (has `websockets`), not system `python3` |
| Chrome starts but CDP is unreachable | Another Chrome instance running without CDP | Run `bash scripts/launch_chrome.sh --kill`, then relaunch |
| `navigate` returns but page is blank | Frontend dev server not running | Start your dev server; verify with `curl localhost:5173` |
| Node.js / Playwright reports `ECONNREFUSED` | WSL2 libuv bug | Expected. Do not connect via Node.js. Use the Python client in this repo. |

## Scripts

| Script | Description |
|--------|-------------|
| `scripts/setup.sh` | Check prerequisites, create `e2e/.venv`, install `websockets` |
| `scripts/launch_chrome.sh` | Launch Windows Chrome with `--remote-debugging-port`. Pass `--kill` to stop Chrome. |
| `scripts/check_services.sh` | Health-check frontend, backend, and Chrome CDP |
| `scripts/run_tests.py` | E2E test runner template — adapt selectors and routes to your app |
| `scripts/cdp_client.py` | CDP client library — copy into your project |

## Using with Claude Code

This project includes a `CLAUDE.md` that gives Claude Code full context about the WSL2 networking problem, the CDP client design, and all available commands.

```bash
claude    # Start Claude Code — reads CLAUDE.md automatically
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE)

---

## ☕ 赞赏一下

这个项目是我利用业余时间一点点磨出来的。如果它帮你省下了时间、少踩了一个坑，**赏赐一块钱**，让我去买杯奶茶，可好？感谢您了 ~

<div align="center">
  <img src="./img/zhifubao.png" width="200" height="200" alt="支付宝收款码" />
  <img src="./img/wechat.png" width="200" height="200" alt="微信收款码" />
</div>

## 📖 更多智慧结晶

这些项目背后的设计思路、踩坑记录和完整复盘，我都写在 GitHub 博客 **[大猫赛博历险记](https://qingyuanlee.github.io/)** 里了。
如果这里的内容对你有启发，欢迎去博客继续逛，那里有更系统的沉淀，一起学习进步。

👉 https://qingyuanlee.github.io/
