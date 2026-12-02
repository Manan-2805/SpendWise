import asyncio
from datetime import date
from unittest.mock import patch
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import verify_token
from app.main import app
from app.models.auth import RefreshToken
from app.models.transaction import Transaction
from app.models.user import User
from tests.conftest import TestAsyncSessionLocal


async def test_pool_timeout_returns_retryable_503_without_a_partial_write(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delitem(app.dependency_overrides, get_db)
    request_engine = create_async_engine(
        settings.ASYNC_DATABASE_URL, pool_size=1, max_overflow=0, pool_timeout=0.05
    )
    monkeypatch.setattr(
        "app.api.deps.AsyncSessionLocal",
        async_sessionmaker(request_engine, expire_on_commit=False),
    )
    identity = uuid4().hex
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app, raise_app_exceptions=False),
            base_url="http://test",
        ) as client:
            registration = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"{identity}@example.com",
                    "username": identity,
                    "password": "ExamplePass123!",
                    "confirm_password": "ExamplePass123!",
                },
            )
            assert registration.status_code == 201
            token = registration.json()["access_token"]
            user_id = int(verify_token(token, "access")["sub"])
            headers = {"Authorization": f"Bearer {token}"}
            category = await client.post(
                "/api/v1/categories/",
                headers=headers,
                json={"name": "Pool test", "type": "expense"},
            )
            assert category.status_code == 201
            transaction = {
                "category_id": category.json()["id"],
                "amount": "10.00",
                "description": "Pool test",
                "type": "expense",
                "transaction_date": date.today().isoformat(),
            }
            async with request_engine.connect():
                response = await asyncio.wait_for(
                    client.post(
                        "/api/v1/transactions/", headers=headers, json=transaction
                    ),
                    timeout=1,
                )
            assert response.status_code == 503
            assert response.headers["retry-after"] == "1"
            assert response.json()["code"] == "OVERLOADED"
            async with TestAsyncSessionLocal() as reader:
                count = await reader.scalar(
                    select(func.count())
                    .select_from(Transaction)
                    .where(Transaction.user_id == user_id)
                )
            assert count == 0
            retry = await client.post(
                "/api/v1/transactions/", headers=headers, json=transaction
            )
            assert retry.status_code == 201
    finally:
        await request_engine.dispose()


async def test_registration_is_visible_in_an_independent_session(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delitem(app.dependency_overrides, get_db)
    monkeypatch.setattr("app.api.deps.AsyncSessionLocal", TestAsyncSessionLocal)
    email = f"{uuid4().hex}@example.com"
    payload = {
        "email": email,
        "username": uuid4().hex,
        "password": "ExamplePass123!",
        "confirm_password": "ExamplePass123!",
    }

    with patch("app.worker.tasks.send_verification_email.apply_async"):
        response = await client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 201
    async with TestAsyncSessionLocal() as reader:
        persisted = await reader.scalar(select(User).where(User.email == email))
        assert persisted is not None


async def test_report_rejects_unsupported_month(
    client: AsyncClient, verified_user: User, auth_headers
) -> None:
    response = await client.get(
        "/api/v1/reports/monthly-summary",
        params={"year": 2026, "month": 13},
        headers=auth_headers(verified_user),
    )
    assert response.status_code == 422


async def test_cookie_write_rejects_foreign_origin(
    client: AsyncClient, verified_user: User, auth_headers
) -> None:
    access_token = auth_headers(verified_user)["Authorization"].split(" ", 1)[1]
    client.cookies.set("access_token", access_token)
    response = await client.patch(
        "/api/v1/users/me",
        headers={"Origin": "https://other.example"},
        json={"username": "changed_name"},
    )
    assert response.status_code == 403


async def test_cookie_write_allowlist_accepts_only_the_configured_origin(
    client: AsyncClient,
    verified_user: User,
    auth_headers,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    allowed_origin = "https://frontend.example"
    monkeypatch.setattr(settings, "CORS_ORIGINS", [allowed_origin])
    access_token = auth_headers(verified_user)["Authorization"].split(" ", 1)[1]
    client.cookies.set("access_token", access_token)

    allowed = await client.patch(
        "/api/v1/users/me",
        headers={"Origin": allowed_origin},
        json={"username": "allowed_name"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["username"] == "allowed_name"

    rejected = await client.patch(
        "/api/v1/users/me",
        headers={"Origin": "https://other.example"},
        json={"username": "foreign_name"},
    )
    assert rejected.status_code == 403
    assert rejected.json()["code"] == "ACCESS_DENIED"


async def test_concurrent_refresh_creates_one_successor_and_revokes_its_family(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delitem(app.dependency_overrides, get_db)
    monkeypatch.setattr("app.api.deps.AsyncSessionLocal", TestAsyncSessionLocal)
    identity = uuid4().hex
    registration = await client.post(
        "/api/v1/auth/register",
        json={
            "email": f"{identity}@example.com",
            "username": identity,
            "password": "ExamplePass123!",
            "confirm_password": "ExamplePass123!",
        },
    )
    assert registration.status_code == 201
    original = registration.cookies["refresh_token"]

    responses = await asyncio.gather(
        client.post("/api/v1/auth/refresh", json={"refresh_token": original}),
        client.post("/api/v1/auth/refresh", json={"refresh_token": original}),
    )
    assert sorted(response.status_code for response in responses) == [200, 401]

    user_id = int(verify_token(original, "refresh")["sub"])
    async with TestAsyncSessionLocal() as reader:
        tokens = list(
            await reader.scalars(
                select(RefreshToken).where(RefreshToken.user_id == user_id)
            )
        )
        assert len(tokens) == 2
        assert all(token.revoked_at for token in tokens)


async def test_report_reads_new_values_after_transaction_write(
    client: AsyncClient, verified_user: User, auth_headers
) -> None:
    headers = auth_headers(verified_user)
    report = "/api/v1/reports/monthly-summary?year=2026&month=11"
    first = await client.get(report, headers=headers)
    assert first.status_code == 200
    assert float(first.json()["expense"]) == 0

    category = await client.post(
        "/api/v1/categories/",
        headers=headers,
        json={"name": "Groceries", "type": "expense"},
    )
    assert category.status_code == 201
    transaction = await client.post(
        "/api/v1/transactions/",
        headers=headers,
        json={
            "category_id": category.json()["id"],
            "amount": "24.50",
            "description": "Groceries",
            "transaction_date": "2026-11-20",
            "type": "expense",
        },
    )
    assert transaction.status_code == 201
    fresh = await client.get(report, headers=headers)
    assert fresh.status_code == 200
    assert fresh.json()["expense"] == "24.50"


async def test_category_type_race_cannot_create_incompatible_transaction(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delitem(app.dependency_overrides, get_db)
    monkeypatch.setattr("app.api.deps.AsyncSessionLocal", TestAsyncSessionLocal)
    identity = uuid4().hex
    registration = await client.post(
        "/api/v1/auth/register",
        json={
            "email": f"{identity}@example.com",
            "username": identity,
            "password": "ExamplePass123!",
            "confirm_password": "ExamplePass123!",
        },
    )
    assert registration.status_code == 201
    category = await client.post(
        "/api/v1/categories/", json={"name": "Race", "type": "expense"}
    )
    assert category.status_code == 201
    category_id = category.json()["id"]
    create, change = await asyncio.gather(
        client.post(
            "/api/v1/transactions/",
            json={
                "category_id": category_id,
                "type": "expense",
                "transaction_date": date.today().isoformat(),
                "amount": "0.01",
                "description": "Concurrent expense",
            },
        ),
        client.patch(f"/api/v1/categories/{category_id}", json={"type": "income"}),
    )
    assert (create.status_code, change.status_code) in {(201, 409), (409, 200)}


async def test_database_outage_preserves_session_credentials(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from app.core.security import create_access_token

    broken = create_async_engine(
        "postgresql+asyncpg://127.0.0.1:1/unavailable", connect_args={"timeout": 0.1}
    )
    monkeypatch.delitem(app.dependency_overrides, get_db)
    monkeypatch.setattr("app.api.deps.AsyncSessionLocal", async_sessionmaker(broken))
    try:
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {create_access_token(1)}"},
        )
        assert response.status_code == 503
        assert response.json()["code"] == "SERVICE_UNAVAILABLE"
        assert "set-cookie" not in response.headers
    finally:
        await broken.dispose()


@pytest.mark.parametrize("purpose", ["verify-email", "reset-password"])
async def test_concurrent_account_link_has_one_consumer(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch, purpose: str
) -> None:
    from datetime import UTC, datetime, timedelta

    from app.core.security import hash_refresh_token

    monkeypatch.delitem(app.dependency_overrides, get_db)
    monkeypatch.setattr("app.api.deps.AsyncSessionLocal", TestAsyncSessionLocal)
    identity, token = uuid4().hex, uuid4().hex
    digest = hash_refresh_token(token)
    expiry = datetime.now(UTC) + timedelta(hours=1)
    fields = (
        {"verification_token": digest, "verification_token_expires_at": expiry}
        if purpose == "verify-email"
        else {"reset_password_token": digest, "reset_token_expires_at": expiry}
    )
    async with TestAsyncSessionLocal.begin() as writer:
        writer.add(User(email=f"{identity}@example.com", username=identity, **fields))

    async def consume():
        if purpose == "verify-email":
            return await client.get(
                "/api/v1/auth/verify-email", params={"token": token}
            )
        return await client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": token,
                "new_password": "NewPassword123!",
                "confirm_new_password": "NewPassword123!",
            },
        )

    outcomes = await asyncio.gather(consume(), consume())
    assert sorted(result.status_code for result in outcomes) == [200, 401]
