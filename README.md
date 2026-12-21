# Async API Health & Latency Monitor

A lightweight Python CLI tool that checks multiple APIs concurrently using `asyncio` and `httpx`, handles retries with exponential backoff, and logs health metrics to SQLite (WAL mode).

## Features
- Concurrent HTTP health checks using `httpx.AsyncClient` and `asyncio.gather`
- Configurable timeout and exponential backoff retries for 5xx/network errors
- Persistent logging in SQLite with WAL mode
- Unit-tested with `pytest` and `httpx.MockTransport`

## Setup & Run
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH="src"
python -m monitor.main