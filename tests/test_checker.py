import httpx
import pytest
from monitor.checker import check_target


@pytest.mark.asyncio
async def test_check_target_success():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": True})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        result = await check_target(client, "test-ok", "https://example.com")

    assert result.is_up is True
    assert result.status_code == 200
    assert result.attempts == 1
    assert result.error is None


@pytest.mark.asyncio
async def test_check_target_retries_on_500():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        result = await check_target(
            client, "test-500", "https://example.com", max_retries=2
        )

    assert result.is_up is False
    assert result.status_code == 500
    assert result.attempts == 3
    assert result.error == "HTTP 500"