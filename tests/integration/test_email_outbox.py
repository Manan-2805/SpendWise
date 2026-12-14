from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import AccountEmail
from app.models.user import User
from app.services.auth import AuthService
from app.services.email_outbox import (
    EmailDeliveryError,
    account_email_token,
    process_account_email,
)


async def test_outbox_drops_superseded_token_and_retries_smtp(
    db_session: AsyncSession, verified_user: User
) -> None:
    auth = AuthService(db_session)
    await auth.forgot_password(verified_user.email)
    await db_session.commit()
    first_id = await db_session.scalar(
        select(AccountEmail.id).where(AccountEmail.user_id == verified_user.id)
    )
    assert first_id is not None
    await auth.forgot_password(verified_user.email)
    await db_session.commit()

    send = MagicMock(side_effect=EmailDeliveryError("relay unavailable"))
    assert await process_account_email(db_session, send, message_id=first_id) is False
    send.assert_not_called()
    message_id = await db_session.scalar(
        select(AccountEmail.id).where(AccountEmail.user_id == verified_user.id)
    )
    assert message_id is not None
    assert await process_account_email(db_session, send, message_id=message_id) is False
    send.assert_called_once()
    pending = await db_session.scalar(
        select(AccountEmail).where(AccountEmail.user_id == verified_user.id)
    )
    assert pending is not None
    assert pending.attempts == 1
    assert pending.available_at > datetime.now(UTC)
    assert await process_account_email(db_session, send, message_id=message_id) is None

    pending.available_at = datetime.now(UTC) - timedelta(seconds=1)
    token = account_email_token(pending.id, pending.kind)
    await db_session.commit()
    send.reset_mock(side_effect=True)
    assert await process_account_email(db_session, send, message_id=message_id) is True
    send.assert_called_once_with(
        verified_user.email, "Reset your SpendWise password", "reset-password", token
    )
    assert await process_account_email(db_session, send, message_id=message_id) is None
