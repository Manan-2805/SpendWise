import asyncio
import hmac
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import structlog
from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_refresh_token
from app.models.auth import AccountEmail
from app.models.user import User

logger = structlog.get_logger()


class EmailDeliveryError(Exception):
    pass


def account_email_token(message_id: str, kind: str) -> str:
    """Reconstruct a purpose-bound token without persisting the raw link."""
    return hmac.digest(
        settings.SECRET_KEY.encode(),
        f"account-email:{kind}:{message_id}".encode(),
        "sha256",
    ).hex()


def queue_account_email(
    db: AsyncSession,
    user_id: int,
    kind: str,
    expires_at: datetime,
    *,
    immediate: bool = False,
) -> AccountEmail:
    message = AccountEmail(
        id=uuid4().hex,
        user_id=user_id,
        kind=kind,
        expires_at=expires_at,
        available_at=datetime.now(UTC) + timedelta(seconds=15 if immediate else 0),
        correlation_id=structlog.contextvars.get_contextvars().get("correlation_id"),
    )
    db.add(message)
    return message


async def process_account_email(
    db: AsyncSession,
    send: Callable[[str, str, str, str], None],
    *,
    message_id: str | None = None,
) -> bool | None:
    """Claim one message, validate its current token, and deliver outside the transaction."""
    now = datetime.now(UTC)
    stmt = select(AccountEmail).where(AccountEmail.expires_at > now)
    if message_id is None:
        stmt = stmt.where(AccountEmail.available_at <= now)
    else:
        stmt = stmt.where(
            AccountEmail.id == message_id,
            or_(AccountEmail.attempts == 0, AccountEmail.available_at <= now),
        )
    message = await db.scalar(
        stmt.order_by(AccountEmail.available_at, AccountEmail.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if message is None:
        await db.commit()
        return None

    token = account_email_token(message.id, message.kind)
    verification = message.kind == "verify-email"
    token_column = (
        User.verification_token if verification else User.reset_password_token
    )
    expiry_column = (
        User.verification_token_expires_at
        if verification
        else User.reset_token_expires_at
    )
    recipient = await db.scalar(
        select(User.email).where(
            User.id == message.user_id,
            User.is_active,
            User.deleted_at.is_(None),
            token_column == hash_refresh_token(token),
            expiry_column > now,
        )
    )
    if recipient is None:
        await db.delete(message)
        await db.commit()
        return False

    lease = now + timedelta(minutes=2)
    message.available_at = lease
    message.attempts += 1
    delivery_id, kind, attempts, correlation_id = (
        message.id,
        message.kind,
        message.attempts,
        message.correlation_id,
    )
    await db.commit()
    owned = (AccountEmail.id == delivery_id, AccountEmail.attempts == attempts)
    subject = (
        "Verify your SpendWise email"
        if verification
        else "Reset your SpendWise password"
    )
    with structlog.contextvars.bound_contextvars(correlation_id=correlation_id):
        try:
            await asyncio.to_thread(send, recipient, subject, kind, token)
        except EmailDeliveryError:
            retry_at = datetime.now(UTC) + timedelta(
                seconds=min(30 * 2 ** min(attempts - 1, 5), 600)
            )
            await db.execute(
                update(AccountEmail).where(*owned).values(available_at=retry_at)
            )
            await db.commit()
            logger.warning(
                "account_email_retry_scheduled", email_type=kind, attempts=attempts
            )
            return False

    await db.execute(delete(AccountEmail).where(*owned))
    await db.commit()
    return True
