# Async API Health & Latency Monitor

A lightweight Python CLI tool that checks multiple APIs concurrently using `asyncio` and `httpx`, handles retries with exponential backoff, and logs health metrics to SQLite (WAL mode).

## Features
- Concurrent HTTP health checks using `httpx.AsyncClient` and `asyncio.gather`
- Configurable timeout and exponential backoff retries for 5xx/network errors
- Continuous loop via `--interval` and clean `N/A` formatting for failed latency
- Persistent logging in SQLite (WAL mode) with `--summary` reporting
- Unit-tested with `pytest` and `httpx.MockTransport`

## Setup & Run
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m monitor.main
python -m monitor.main --interval 30
python -m monitor.main --summary