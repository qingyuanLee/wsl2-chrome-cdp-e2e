# Contributing to wsl2-chrome-cdp-e2e

Thank you for taking the time to contribute. This document covers how to report issues, propose features, and submit code changes.

## Development Setup

```bash
git clone https://github.com/qingyuanLee/wsl2-chrome-cdp-e2e.git
cd wsl2-chrome-cdp-e2e
bash scripts/setup.sh
cp .env.example .env
# Edit .env with your local values
```

Prerequisites: Windows 11 + WSL2 (mirrored networking), Google Chrome on Windows, Python 3.10+ in WSL2.

## Branch and Pull Request Workflow

1. Fork the repository and create a branch from `main`:
   ```bash
   git checkout -b fix/my-bug-description
   git checkout -b feat/my-feature-name
   ```
2. Make your changes with focused, atomic commits.
3. Push to your fork and open a pull request against `main`.
4. Describe what the PR changes and why — include steps to reproduce or verify.
5. A maintainer will review and may request changes before merging.

Branch naming convention:
- `fix/` — bug fixes
- `feat/` — new features or capability additions
- `docs/` — documentation-only changes
- `chore/` — build, CI, or tooling changes

## Code Style

### Python

- Follow [PEP 8](https://peps.python.org/pep-0008/).
- Use `async`/`await` for all CDP interactions — do not introduce synchronous blocking calls.
- Keep functions short and focused. If a function exceeds ~40 lines, consider splitting it.
- Docstrings for all public methods (one-line summary is sufficient for simple methods).
- No external dependencies beyond `websockets` unless there is a strong reason — the minimal dependency footprint is intentional.

Verify syntax before submitting:
```bash
python3 -m py_compile scripts/cdp_client.py scripts/run_tests.py
```

### Shell scripts

- All shell scripts must start with:
  ```bash
  #!/bin/bash
  set -euo pipefail
  ```
- Quote all variables: `"$VAR"` not `$VAR`.
- Print clear progress messages so the user knows what is happening.
- Check for prerequisites explicitly and emit a human-readable error before exiting.

## Testing Requirements

Before submitting a PR:

1. Verify `scripts/setup.sh` runs cleanly on a fresh WSL2 session.
2. Verify `scripts/launch_chrome.sh` successfully starts Chrome and CDP responds.
3. Verify `scripts/check_services.sh` reports all services as ready.
4. Run the test suite and confirm it exits 0:
   ```bash
   e2e/.venv/bin/python3 e2e/run_tests.py
   ```
5. If you modified `cdp_client.py`, manually verify each changed method by adapting `run_tests.py` to exercise it.

There is no automated CI at this time. All verification is manual and must be performed on an actual WSL2 + Windows Chrome environment.

## Reporting Issues

Use the GitHub issue templates:
- **Bug report** — for reproducible failures in WSL2 or Chrome CDP connectivity.
- **Feature request** — for new CDPClient methods or script improvements.

Include your environment details: WSL2 version (`wsl --version`), Windows version, Chrome version (run `powershell.exe -Command "(Get-Item 'C:\Program Files\Google\Chrome\Application\chrome.exe').VersionInfo.FileVersion"` from WSL2), and Python version (`python3 --version`).

## Using Claude Code

This project includes `CLAUDE.md` with full context. Claude Code will read it automatically:

```bash
claude
```

Claude Code is useful for adapting `run_tests.py` to a new application, extending `CDPClient` with additional CDP methods, or debugging CDP connectivity issues.

## Commit Message Format

```
<type>: <short description>

<optional body explaining the why>
```

Types: `feat`, `fix`, `docs`, `chore`, `refactor`, `test`

Examples:
```
feat: add screenshot method to CDPClient
fix: handle ConnectionClosed during navigate timeout
docs: add troubleshooting entry for x86 Chrome path
```
