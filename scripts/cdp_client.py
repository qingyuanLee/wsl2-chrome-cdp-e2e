"""
CDP (Chrome DevTools Protocol) client for WSL2 → Windows Chrome E2E testing.

Uses pure Python websockets to bypass the WSL2 Node.js networking bug.
"""

import asyncio
import json
import os
import urllib.request
import websockets


class CDPClient:
    """Minimal CDP client for browser automation.

    Connects to a *page* target (not the browser target) so Page domain
    commands (navigate, etc.) work directly.
    """

    def __init__(self, cdp_host="http://localhost:9222"):
        self.cdp_host = cdp_host
        self.ws = None
        self._id = 0
        self._pending = {}     # id → Future
        self._events = []      # collected CDP events
        self._recv_task = None
        self.base_url = os.environ.get("FRONTEND_URL", "http://localhost:5173")

    @classmethod
    async def create(cls, cdp_host="http://localhost:9222"):
        client = cls(cdp_host)
        await client._connect()
        return client

    async def _connect(self):
        # Open a new tab via HTTP PUT and get its page-level WS URL
        req = urllib.request.Request(
            f"{self.cdp_host}/json/new?url=about:blank", method="PUT"
        )
        resp = urllib.request.urlopen(req)
        page_info = json.loads(resp.read())
        ws_url = page_info["webSocketDebuggerUrl"]
        self.ws = await websockets.connect(ws_url)
        self._recv_task = asyncio.create_task(self._recv_loop())

    async def _recv_loop(self):
        """Single recv loop — dispatches responses to pending futures and
        collects events."""
        try:
            async for raw in self.ws:
                msg = json.loads(raw)
                mid = msg.get("id")
                if mid is not None and mid in self._pending:
                    self._pending[mid].set_result(msg)
                elif "method" in msg:
                    self._events.append(msg)
        except websockets.exceptions.ConnectionClosed:
            pass

    async def send(self, method, params=None):
        """Send a CDP command and wait for the response."""
        self._id += 1
        req = {"id": self._id, "method": method}
        if params:
            req["params"] = params
        future = asyncio.get_event_loop().create_future()
        self._pending[self._id] = future
        await self.ws.send(json.dumps(req))
        msg = await future
        del self._pending[self._id]
        if "error" in msg:
            raise Exception(f"CDP error: {msg['error']}")
        return msg.get("result", {})

    async def navigate(self, url):
        """Navigate to a URL and wait for page load."""
        await self.send("Page.enable")
        result = await self.send("Page.navigate", {"url": url})
        # Wait for loadEventFired by polling events
        deadline = asyncio.get_event_loop().time() + 10
        while asyncio.get_event_loop().time() < deadline:
            for e in self._events:
                if e.get("method") == "Page.loadEventFired":
                    self._events.clear()
                    return result
            await asyncio.sleep(0.2)
        return result

    async def evaluate(self, expression):
        """Evaluate JavaScript in the page and return the result."""
        result = await self.send("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
        })
        return result.get("result", {}).get("value")

    async def get_text(self, selector):
        """Get text content of an element."""
        escaped = selector.replace("\\", "\\\\").replace('"', '\\"')
        return await self.evaluate(
            f'document.querySelector("{escaped}")?.textContent?.trim() || ""'
        )

    async def is_visible(self, selector):
        """Check if an element is visible."""
        escaped = selector.replace("\\", "\\\\").replace('"', '\\"')
        result = await self.evaluate(
            f'!!(document.querySelector("{escaped}")?.offsetParent)'
        )
        return bool(result)

    async def count(self, selector):
        """Count elements matching a selector."""
        escaped = selector.replace("\\", "\\\\").replace('"', '\\"')
        result = await self.evaluate(
            f'document.querySelectorAll("{escaped}").length'
        )
        return result or 0

    async def wait(self, ms):
        """Wait for a duration in milliseconds."""
        await asyncio.sleep(ms / 1000)

    async def close(self):
        if self._recv_task:
            self._recv_task.cancel()
        if self.ws:
            await self.ws.close()
