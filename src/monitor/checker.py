import asyncio
import time
from dataclasses import dataclass
from datetime import datetime, timezone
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
) -> CheckResult:
    attempts = 0
    last_error: str | None = None
    last_status: int | None = None

    for attempt in range(1, max_retries + 2):
        attempts = attempt
        start = time.perf_counter()
        try:
            resp = await client.get(url, timeout=timeout_seconds)
            elapsed_ms = (time.perf_counter() - start) * 1000
            last_status = resp.status_code

            if 200 <= resp.status_code < 500:
                return CheckResult(
                    target_name=name,
                    url=url,
                    status_code=resp.status_code,
                    latency_ms=round(elapsed_ms, 2),
                    is_up=resp.status_code < 400,
                    attempts=attempts,
                    error=None if resp.status_code < 400 else f"HTTP {resp.status_code}",
                    checked_at=datetime.now(timezone.utc).isoformat(),
                )
            last_error = f"HTTP {resp.status_code}"
        except httpx.HTTPError as exc:
            last_error = f"{type(exc).__name__}: {exc}"

        if attempt <= max_retries:
            await asyncio.sleep(0.5 * (2 ** (attempt - 1)))

    return CheckResult(
        target_name=name,
        url=url,
        status_code=last_status,
        latency_ms=None,
        is_up=False,
        attempts=attempts,
        error=last_error,
        checked_at=datetime.now(timezone.utc).isoformat(),
    )