from __future__ import annotations

import argparse
from pathlib import Path
import sqlite3

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn

from monitor.db import fetch_summary, init_db

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>API Health & Latency Monitor</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 2rem; }
    h1 { margin: 0 0 0.5rem; font-size: 1.6rem; }
    .sub { color: #94a3b8; margin-bottom: 1.5rem; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
    .card { background: #1e293b; border-radius: 12px; padding: 1rem 1.25rem; border: 1px solid #334155; }
    .badge { display: inline-block; padding: 0.2rem 0.6rem; border-radius: 999px; font-size: 0.8rem; font-weight: 700; }
    .up { background: #14532d; color: #86efac; }
    .down { background: #7f1d1d; color: #fca5a5; }
    table { width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 12px; overflow: hidden; }
    th, td { padding: 0.75rem 1rem; text-align: left; border-bottom: 1px solid #334155; }
    th { color: #94a3b8; font-size: 0.85rem; }
    button { background: #2563eb; color: white; border: none; padding: 0.55rem 1rem; border-radius: 8px; cursor: pointer; font-weight: 600; }
    button:hover { background: #1d4ed8; }
    .toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
  </style>
</head>
<body>
  <div class="toolbar">
    <div>
      <h1>API Health &amp; Latency Monitor</h1>
      <div class="sub">Live SQLite summary &amp; recent checks</div>
    </div>
    <button onclick="loadData()">Refresh</button>
  </div>

  <div id="cards" class="grid"></div>

  <table>
    <thead>
      <tr>
        <th>Target</th>
        <th>Status</th>
        <th>Code</th>
        <th>Latency</th>
        <th>Attempts</th>
        <th>Checked At (UTC)</th>
      </tr>
    </thead>
    <tbody id="rows"></tbody>
  </table>

  <script>
    async function loadData() {
      const [sumRes, checksRes] = await Promise.all([
        fetch('/api/summary'),
        fetch('/api/checks?limit=25')
      ]);
      const summary = await sumRes.json();
      const checks = await checksRes.json();

      const cards = document.getElementById('cards');
      cards.innerHTML = summary.map(s => `
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <strong>${s.target_name}</strong>
            <span class="badge ${s.last_status === 'UP' ? 'up' : 'down'}">${s.last_status}</span>
          </div>
          <div style="margin-top:0.75rem;font-size:1.4rem;font-weight:700;">${s.uptime_pct}% uptime</div>
          <div class="sub" style="margin:0.25rem 0 0;">
            Avg: ${s.avg_latency_ms !== null ? s.avg_latency_ms + ' ms' : 'N/A'} · Checks: ${s.total_checks}
          </div>
        </div>
      `).join('');

      const tbody = document.getElementById('rows');
      tbody.innerHTML = checks.map(c => `
        <tr>
          <td>${c.target_name}</td>
          <td><span class="badge ${c.is_up ? 'up' : 'down'}">${c.is_up ? 'UP' : 'DOWN'}</span></td>
          <td>${c.status_code ?? 'N/A'}</td>
          <td>${c.latency_ms !== null && c.latency_ms !== undefined ? c.latency_ms + ' ms' : 'N/A'}</td>
          <td>${c.attempts}</td>
          <td>${c.checked_at}</td>
        </tr>
      `).join('');
    }
    loadData();
    setInterval(loadData, 15000);
  </script>
</body>
</html>
"""


def create_app(db_path: Path = Path("data/monitor.db")) -> FastAPI:
    app = FastAPI(title="API Health Monitor")

    @app.get("/", response_class=HTMLResponse)
    def dashboard() -> str:
        return HTML_PAGE

    @app.get("/api/summary")
    def api_summary() -> list[dict]:
        return fetch_summary(db_path)

    @app.get("/api/checks")
    def api_checks(limit: int = 25) -> list[dict]:
        conn = init_db(db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT target_name, url, status_code, latency_ms, is_up, attempts, error, checked_at
            FROM health_checks
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="Web dashboard for API Health Monitor")
    parser.add_argument("--db", type=Path, default=Path("data/monitor.db"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    uvicorn.run(create_app(args.db), host=args.host, port=args.port)


if __name__ == "__main__":
    main()