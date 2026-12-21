from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
import time
import httpx


@dataclass
class CheckResult:
    target_name: str
    url: str
    status_code: int | None
    latency_ms: float | None
    is_up: bool
    attempts: int
    error: str | None
    checked_at: str


async def check_target(
    client: httpx.AsyncClient,
    name: str,
    url: str,
    timeout_seconds: float = 5.0,
    max_retries: int = 2,
    base_backoff: float = 0.2,
) -> CheckResult:
    checked_at = datetime.now(timezone.utc).isoformat()
    attempts = 0
    last_error: str | None = None
    last_status: int | None = None

    for attempt in range(1, max_retries + 2):
        attempts = attempt
        start = time.perf_counter()
        try:
            response = await client.get(url, timeout=timeout_seconds)
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            last_status = response.status_code

            if 200 <= response.status_code < 400:
                return CheckResult(
                    target_name=name,
                    url=url,
                    status_code=response.status_code,
                    latency_ms=elapsed_ms,
                    is_up=True,
                    attempts=attempts,
                    error=None,
                    checked_at=checked_at,
                )

            last_error = f"HTTP {response.status_code}"
            if response.status_code < 500:
                break
        except httpx.HTTPError as exc:
            last_error = str(exc) or exc.__class__.__name__

        if attempt <= max_retries:
            await asyncio.sleep(base_backoff * (2 ** (attempt - 1)))

    return CheckResult(
        target_name=name,
        url=url,
        status_code=last_status,
        latency_ms=None,
        is_up=False,
        attempts=attempts,
        error=last_error,
        checked_at=checked_at,
    )