import argparse
import asyncio
import json
from pathlib import Path
import httpx

from monitor.checker import check_target
from monitor.db import init_db


async def run_once(targets_path: Path, db_path: Path) -> None:
    targets = json.loads(targets_path.read_text(encoding="utf-8"))
    conn = init_db(db_path)

    async with httpx.AsyncClient() as client:
        tasks = [
            check_target(
                client=client,
                name=t["name"],
                url=t["url"],
                timeout_seconds=t.get("timeout_seconds", 5.0),
                max_retries=t.get("max_retries", 2),
            )
            for t in targets
        ]
        results = await asyncio.gather(*tasks)

    for r in results:
        status = "UP" if r.is_up else "DOWN"
        latency = f"{r.latency_ms}ms" if r.latency_ms is not None else "N/A"
        print(
            f"[{status}] {r.target_name} | code={r.status_code} | "
            f"{latency} | attempts={r.attempts}"
        )
        conn.execute(
            """
            INSERT INTO health_checks
            (target_name, url, status_code, latency_ms, is_up, attempts, error, checked_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                r.target_name,
                r.url,
                r.status_code,
                r.latency_ms,
                int(r.is_up),
                r.attempts,
                r.error,
                r.checked_at,
            ),
        )
    conn.commit()
    conn.close()


async def main() -> None:
    parser = argparse.ArgumentParser(description="Async API Health & Latency Monitor")
    parser.add_argument("--targets", type=Path, default=Path("targets.json"))
    parser.add_argument("--db", type=Path, default=Path("data/monitor.db"))
    parser.add_argument(
        "--interval",
        type=int,
        default=0,
        help="Repeat every N seconds (0 = run once)",
    )
    args = parser.parse_args()

    while True:
        await run_once(args.targets, args.db)
        if args.interval <= 0:
            break
        await asyncio.sleep(args.interval)


if __name__ == "__main__":
    asyncio.run(main())