from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.config import settings
from app.models.user import User
from app.worker.tasks import (
    _send_email,
    cleanup_expired_tokens,
    export_audit_logs,
    generate_monthly_report,
    generate_monthly_reports_for_all_users,
    send_password_reset_email,
    send_verification_email,
)


@pytest.mark.parametrize("port, uses_starttls", [(587, True), (465, False)])
def test_smtp_uses_provider_transport_and_sender_name(
    monkeypatch: pytest.MonkeyPatch, port: int, uses_starttls: bool
) -> None:
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.test")
    monkeypatch.setattr(settings, "SMTP_PORT", port)
    monkeypatch.setattr(settings, "SMTP_STARTTLS", True)
    monkeypatch.setattr(settings, "SMTP_USERNAME", "sender")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "example")
    monkeypatch.setattr(settings, "SMTP_FROM", "sender@example.test")
    monkeypatch.setattr(settings, "SMTP_FROM_NAME", "SpendWise")

    with (
        patch("app.worker.tasks.smtplib.SMTP") as smtp,
        patch("app.worker.tasks.smtplib.SMTP_SSL") as smtp_ssl,
    ):
        _send_email("recipient@example.test", "Verify email", "verify-email", "example")

    selected, skipped = (smtp, smtp_ssl) if uses_starttls else (smtp_ssl, smtp)
    selected.assert_called_once()
    skipped.assert_not_called()
    client = selected.return_value.__enter__.return_value
    assert client.starttls.called is uses_starttls
    client.login.assert_called_once_with("sender", "example")
    assert (
        client.send_message.call_args.args[0]["From"]
        == "SpendWise <sender@example.test>"
    )


@pytest.mark.asyncio
async def test_send_verification_email_success() -> None:
    mock_session = AsyncMock()
    mock_user = User(id=1, email="test@test.com", verification_token="verify_token")
    mock_session.get.return_value = mock_user

    mock_session_local = MagicMock()
    # Async context manager mock
    mock_session_local.return_value.__aenter__.return_value = mock_session

    with patch("app.worker.tasks.AsyncSessionLocal", mock_session_local):
        send_verification_email(1, "verification-example")
        mock_session.get.assert_called_once_with(User, 1)


@pytest.mark.asyncio
async def test_send_verification_email_user_not_found() -> None:
    mock_session = AsyncMock()
    mock_session.get.return_value = None

    mock_session_local = MagicMock()
    mock_session_local.return_value.__aenter__.return_value = mock_session

    with patch("app.worker.tasks.AsyncSessionLocal", mock_session_local):
        send_verification_email(99, "verification-example")
        mock_session.get.assert_called_once_with(User, 99)


@pytest.mark.asyncio
async def test_send_password_reset_email_success() -> None:
    mock_session = AsyncMock()
    mock_user = User(id=1, email="test@test.com")
    mock_session.get.return_value = mock_user

    mock_session_local = MagicMock()
    mock_session_local.return_value.__aenter__.return_value = mock_session

    with patch("app.worker.tasks.AsyncSessionLocal", mock_session_local):
        send_password_reset_email(1, "reset_token")
        mock_session.get.assert_called_once_with(User, 1)


@pytest.mark.asyncio
async def test_generate_monthly_report() -> None:
    mock_session = AsyncMock()
    mock_session_local = MagicMock()
    mock_session_local.return_value.__aenter__.return_value = mock_session

    mock_service = MagicMock()
    mock_service.monthly_summary = AsyncMock()
    mock_service.category_breakdown = AsyncMock()

    with (
        patch("app.worker.tasks.AsyncSessionLocal", mock_session_local),
        patch("app.services.report.ReportService", return_value=mock_service),
    ):
        generate_monthly_report(1, 2026, 6)
        mock_service.monthly_summary.assert_called_once_with(1, 2026, 6)
        mock_service.category_breakdown.assert_called_once()


@pytest.mark.asyncio
async def test_cleanup_expired_tokens() -> None:
    mock_session = AsyncMock()
    mock_session_local = MagicMock()
    mock_session_local.return_value.__aenter__.return_value = mock_session

    mock_repo = MagicMock()
    mock_repo.cleanup_expired = AsyncMock(return_value=5)

    with (
        patch("app.worker.tasks.AsyncSessionLocal", mock_session_local),
        patch("app.repositories.auth.AuthRepository", return_value=mock_repo),
    ):
        cleanup_expired_tokens()
        mock_repo.cleanup_expired.assert_called_once()
        mock_session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_export_audit_logs() -> None:
    mock_session = AsyncMock()
    mock_session_local = MagicMock()
    mock_session_local.return_value.__aenter__.return_value = mock_session

    mock_repo = MagicMock()
    mock_repo.get_for_user = AsyncMock(return_value=[])

    with (
        patch("app.worker.tasks.AsyncSessionLocal", mock_session_local),
        patch("app.repositories.audit.AuditRepository", return_value=mock_repo),
    ):
        csv = export_audit_logs(1)
        assert csv.splitlines() == ["id,action,resource_type,resource_id,created_at"]
        mock_repo.get_for_user.assert_called_once_with(1)


@pytest.mark.asyncio
async def test_generate_monthly_reports_for_all_users() -> None:
    mock_session = AsyncMock()
    mock_session_local = MagicMock()
    mock_session_local.return_value.__aenter__.return_value = mock_session

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [1, 2, 3]
    mock_session.execute = AsyncMock(return_value=mock_result)

    with (
        patch("app.worker.tasks.AsyncSessionLocal", mock_session_local),
        patch("app.worker.tasks.generate_monthly_report.delay") as mock_delay,
    ):
        generate_monthly_reports_for_all_users()
        assert mock_delay.call_count == 3


async def test_verification_worker_delivers_current_token() -> None:
    from datetime import UTC, datetime, timedelta

    from app.core.security import hash_refresh_token

    token = "verification-example"
    user = User(
        id=1,
        email="test@example.com",
        is_active=True,
        verification_token=hash_refresh_token(token),
        verification_token_expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    session = AsyncMock()
    session.get.return_value = user
    session_factory = MagicMock()
    session_factory.return_value.__aenter__.return_value = session

    with (
        patch("app.worker.tasks.AsyncSessionLocal", session_factory),
        patch("app.worker.tasks._send_email") as deliver,
    ):
        send_verification_email(user.id, token)
        deliver.assert_called_once_with(
            user.email, "Verify your SpendWise email", "verify-email", token
        )
