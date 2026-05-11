# WSL2 → Windows Chrome CDP 架构

## 网络拓扑

```
┌─────────────────────────────────────────────────────────┐
│ Windows 11                                              │
│  ┌──────────────────────────────────────────┐           │
│  │ Chrome (--remote-debugging-port=9222)     │           │
│  │ 127.0.0.1:9222  (Windows TCP stack)       │           │
│  └────────────┬─────────────────────────────┘           │
│               │                                          │
│  ┌────────────┴──────────────────────────────────┐      │
│  │ WSL2 (mirrored networking)                    │      │
│  │   eth0: 172.19.x.x                            │      │
│  │                                                │      │
│  │   curl localhost:9222          → 正常 (socket) │      │
│  │   Python socket 127.0.0.1:9222 → 正常          │      │
│  │   Node.js http.get 127.0.0.1:9222 → ECONNREFUSED    │
│  │   Playwright connectOverCDP    → 失败          │      │
│  │                                                │      │
│  │   解决: Python + websockets → CDP WebSocket     │      │
│  └────────────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────────┘
```

## CDP 连接流程

```
1. HTTP 创建新标签页
   PUT http://localhost:9222/json/new?url=about:blank
   → {"webSocketDebuggerUrl": "ws://localhost:9222/devtools/page/XXX", ...}

2. WebSocket 连接到页面级 endpoint
   websockets.connect("ws://localhost:9222/devtools/page/XXX")

3. 发送 CDP 命令 (JSON)
   → {"id": 1, "method": "Page.enable", "params": {}}
   ← {"id": 1, "result": {}}

4. 接收 CDP 事件 (JSON)
   ← {"method": "Page.loadEventFired", "params": {...}}
```

## 关键 CDP Domain

### Page domain
- `Page.enable` — 启用 Page domain 事件
- `Page.navigate` — 导航到 URL
- `Page.loadEventFired` — 页面加载完成事件
- `Page.captureScreenshot` — 截图

### Runtime domain
- `Runtime.evaluate` — 在页面中执行 JavaScript
- `Runtime.consoleAPICalled` — 控制台输出事件

### Target domain
- `Target.getTargets` — 获取所有打开的 target
- `Target.createTarget` — 创建新 target（标签页）

## 并发模型

```
                  ┌──────────────────────────┐
                  │     recv_loop (协程)       │
                  │  async for msg in ws:     │
                  │    if msg.id in pending:  │
                  │      future.set_result()  │
                  │    elif msg.method:       │
                  │      events.append()      │
                  └──────────┬───────────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
         send() 返回    事件收集        load 等待
         (Future)      (events[])      (poll events)

核心原则: 只有一个协程调用 ws.recv()，避免
websockets 的 ConcurrencyError。
```
