---
name: Bug report
about: Report a reproducible problem with WSL2 Chrome CDP connectivity or test execution
title: "[BUG] "
labels: bug
assignees: ''
---

## Description

A clear and concise description of the bug.

## Environment

| Item | Value |
|------|-------|
| Windows version | e.g. Windows 11 23H2 |
| WSL2 version (`wsl --version`) | |
| WSL2 networking mode | mirrored / NAT |
| Chrome version | e.g. 124.0.6367.92 |
| Python version (`python3 --version`) | |
| `websockets` version (`e2e/.venv/bin/pip show websockets`) | |

## Steps to Reproduce

1. Run `bash scripts/...`
2. ...
3. See error

## Expected Behavior

What you expected to happen.

## Actual Behavior

What actually happened. Paste the full error output:

```
paste error output here
```

## Diagnostic output

Please run the following and paste the output:

```bash
# CDP reachability
curl -s http://localhost:9222/json/version

# Python CDP connectivity
e2e/.venv/bin/python3 -c "
import urllib.request, json
resp = urllib.request.urlopen('http://localhost:9222/json/version', timeout=5)
print(json.loads(resp.read()))
"

# Service health
bash scripts/check_services.sh
```

## Additional Context

Any other context (network configuration, firewall rules, VPN, antivirus, etc.).
