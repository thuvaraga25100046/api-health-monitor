from __future__ import annotations

from pathlib import Path
import sqlite3


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS health_checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_name TEXT NOT NULL,
            url TEXT NOT NULL,
            status_code INTEGER,
            latency_ms REAL,
            is_up INTEGER NOT NULL,
            attempts INTEGER NOT NULL,
            error TEXT,
            checked_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def fetch_summary(db_path: Path) -> list[dict]:
    conn = init_db(db_path)
    rows = conn.execute(
        """
        SELECT
            target_name,
            COUNT(*) AS total_checks,
            ROUND(AVG(is_up) * 100, 1) AS uptime_pct,
            ROUND(AVG(CASE WHEN latency_ms IS NOT NULL THEN latency_ms END), 1) AS avg_latency_ms,
            (
                SELECT is_up
                FROM health_checks hc2
                WHERE hc2.target_name = hc1.target_name
                ORDER BY id DESC
                LIMIT 1
            ) AS last_is_up
        FROM health_checks hc1
        GROUP BY target_name
        ORDER BY target_name
        """
    ).fetchall()
    conn.close()

    return [
        {
            "target_name": r[0],
            "total_checks": r[1],
            "uptime_pct": r[2] if r[2] is not None else 0.0,
            "avg_latency_ms": r[3],
            "last_status": "UP" if r[4] == 1 else "DOWN",
        }
        for r in rows
    ]