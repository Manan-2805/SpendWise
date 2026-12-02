from unittest.mock import MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from limits.storage import RedisStorage

from app.core.rate_limit import limiter
from app.main import app


async def test_rate_limit_exceeded_handler(client: AsyncClient) -> None:
    """Verify that custom rate limit handler formats 429 response correctly."""
    from slowapi.errors import RateLimitExceeded

    # Mock the rate limiter's check method to raise RateLimitExceeded immediately
    with patch("slowapi.Limiter._check_request_limit") as mock_check:
        mock_limit = MagicMock()
        mock_limit.limit = "5/minute"
        mock_check.side_effect = RateLimitExceeded(mock_limit)

        payload = {"email": "test@test.com", "password": "Password123!"}
        response = await client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 429

        data = response.json()
        assert data["code"] == "RATE_LIMIT_EXCEEDED"
        assert "Too many requests" in data["detail"]


async def test_only_trusted_proxy_can_supply_the_rate_limit_client_ip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ipaddress import ip_network

    from app.core.config import settings

    monkeypatch.setattr(
        settings, "TRUSTED_PROXY_NETWORKS", [ip_network("192.0.2.10/32")]
    )
    with patch("slowapi.Limiter._check_request_limit") as check:
        for peer, forwarded, expected in (
            ("192.0.2.11", "198.51.100.11", "192.0.2.11"),
            ("192.0.2.10", "198.51.100.11", "198.51.100.11"),
            ("192.0.2.10", "198.51.100.11, 198.51.100.12", "192.0.2.10"),
        ):
            async with AsyncClient(
                transport=ASGITransport(app=app, client=(peer, 1024)),
                base_url="http://test",
            ) as client:
                await client.post(
                    "/api/v1/auth/login",
                    headers={
                        "X-SpendWise-Client-IP": forwarded,
                        "X-Forwarded-For": "203.0.113.40",
                    },
                    json={
                        "email": "proxy-test@example.com",
                        "password": "TestPassword123!",
                    },
                )
                assert check.call_args.args[0].client.host == expected


async def test_redis_outage_returns_retryable_response(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage = RedisStorage("redis://127.0.0.1:1/0", socket_connect_timeout=0.1)
    monkeypatch.setattr(limiter.limiter, "storage", storage)
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 503
    assert response.headers["retry-after"] == "1"
    assert response.json()["code"] == "SERVICE_UNAVAILABLE"
    assert "set-cookie" not in response.headers
