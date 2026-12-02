import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    AccessDeniedError,
    InactiveUserError,
    InvalidCredentialsError,
    InvalidTokenError,
    OverloadedError,
    ServiceUnavailableError,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
    verify_token,
)
from app.models.user import User
from app.repositories.auth import AuthRepository
from app.schemas.auth import RegisterRequest
from app.services.audit import AuditService
from app.services.email_outbox import (
    account_email_token,
    process_account_email,
    queue_account_email,
)
from app.services.user import UserService

_login_slots = asyncio.Semaphore(settings.LOGIN_BCRYPT_CONCURRENCY)
_DUMMY_HASH = "$2b$12$KM/voy8TSax1XOEtR6/dOufvPnHAFSNSg99mLyVAHh8D4cG7Y0og2"


@dataclass(frozen=True)
class Credentials:
    user_id: int
    hashed_password: str | None
    is_active: bool


async def verify_in_thread(password: str, hashed_password: str) -> bool:
    return await asyncio.to_thread(verify_password, password, hashed_password)


async def verify_login_password(password: str, hashed_password: str) -> bool:
    slots = _login_slots
    if slots.locked():
        raise OverloadedError()
    await slots.acquire()

    async def check() -> bool:
        try:
            return await verify_in_thread(password, hashed_password)
        finally:
            slots.release()

    return await asyncio.shield(check())


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.auth_repo = AuthRepository(db)
        self.user_service = UserService(db)
        self.audit_service = AuditService(db)

    async def register(self, data: RegisterRequest) -> User:
        """Register a new user, delegating to UserService."""
        user = await self.user_service.create_user(data)
        return user

    async def authenticate(
        self,
        email: str,
        password: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[str, str, User]:
        """Verify and issue tokens within the caller's registration transaction."""
        credentials = await self._lookup_credentials(email)
        return await self._verify_and_issue(
            credentials, password, verify_in_thread, ip_address, user_agent
        )

    async def login(
        self,
        email: str,
        password: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[str, str, User]:
        """Use the login request's read transaction to take a credential snapshot."""
        credentials = await self._lookup_credentials(email)
        await self.db.rollback()
        try:
            return await self._verify_and_issue(
                credentials, password, verify_login_password, ip_address, user_agent
            )
        except InvalidCredentialsError:
            # Login's write transaction only contains the failure audit in this case.
            await self.db.commit()
            raise

    async def _lookup_credentials(self, email: str) -> Credentials | None:
        user = await self.user_service.repo.get_by_email(email)
        if user is None:
            return None
        return Credentials(user.id, user.hashed_password, user.is_active)

    async def _verify_and_issue(
        self,
        credentials: Credentials | None,
        password: str,
        verify: Callable[[str, str], Awaitable[bool]],
        ip_address: str | None,
        user_agent: str | None,
    ) -> tuple[str, str, User]:
        if credentials is None:
            await verify(password, _DUMMY_HASH)
            await self.audit_service.log_action(
                action="LOGIN_FAILED",
                resource_type="User",
                resource_id="none",
                new_values={"reason": "user_not_found"},
            )
            raise InvalidCredentialsError()

        user_id = credentials.user_id
        checked_hash = credentials.hashed_password
        if not checked_hash or not await verify(password, checked_hash):
            await self.audit_service.log_action(
                action="LOGIN_FAILED",
                resource_type="User",
                resource_id=user_id,
                user_id=user_id,
                new_values={"reason": "invalid_password"},
            )
            raise InvalidCredentialsError()

        if not credentials.is_active:
            raise InactiveUserError()

        active_user = await self.auth_repo.lock_active_user(user_id)
        if not active_user or active_user.hashed_password != checked_hash:
            raise InvalidCredentialsError()

        refresh_token, jti = create_refresh_token(subject=user_id)
        access_token = create_access_token(
            subject=user_id, auth_version=active_user.auth_version or 0, session_id=jti
        )

        token_hash = hash_refresh_token(refresh_token)
        payload = verify_token(refresh_token, expected_type="refresh")
        expires_at = datetime.fromtimestamp(payload["exp"], tz=UTC)

        await self.auth_repo.create_refresh_token(
            user_id=user_id,
            jti=jti,
            family_id=jti,
            token_hash=token_hash,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        await self.audit_service.log_action(
            action="LOGIN_SUCCESS",
            resource_type="User",
            resource_id=user_id,
            user_id=user_id,
        )
        return access_token, refresh_token, active_user

    async def refresh_tokens(
        self,
        raw_refresh_token: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[str, str]:
        """
        Refresh Token Rotation with Reuse Detection.
        """
        try:
            payload = verify_token(raw_refresh_token, expected_type="refresh")
            user_id = int(payload["sub"])
        except Exception as e:
            raise InvalidTokenError("Invalid refresh token") from e

        user = await self.auth_repo.lock_active_user(user_id)
        token_hash = hash_refresh_token(raw_refresh_token)
        db_token = await self.auth_repo.get_by_hash(token_hash)
        if not user or not db_token or db_token.user_id != user_id:
            raise InvalidTokenError("Refresh token not found or already revoked")

        if db_token.revoked_at is not None:
            await self.auth_repo.revoke_family(db_token.family_id)
            await self.audit_service.log_action(
                action="TOKEN_REVOKED",
                resource_type="RefreshToken",
                resource_id=db_token.jti,
                user_id=db_token.user_id,
                old_values={
                    "family_id": db_token.family_id,
                    "reason": "token_reuse_detected",
                },
            )
            await self.db.commit()
            raise InvalidTokenError("Token reuse detected. Session revoked.")

        if db_token.expires_at < datetime.now(UTC):
            raise InvalidTokenError("Refresh token has expired")

        # Revoke the old token
        await self.auth_repo.revoke_token(db_token.jti)

        # Issue a new pair
        new_access = create_access_token(
            subject=user_id,
            auth_version=user.auth_version or 0,
            session_id=db_token.family_id,
        )
        new_refresh, new_jti = create_refresh_token(subject=user_id)
        new_token_hash = hash_refresh_token(new_refresh)
        new_payload = verify_token(new_refresh, expected_type="refresh")
        new_expires_at = datetime.fromtimestamp(new_payload["exp"], tz=UTC)

        await self.auth_repo.create_refresh_token(
            user_id=user_id,
            jti=new_jti,
            family_id=db_token.family_id,
            token_hash=new_token_hash,
            expires_at=new_expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
            rotated_from_id=db_token.id,
        )
        return new_access, new_refresh

    async def revoke_session(self, user_id: int, session_id: str) -> None:
        """Serialize logout with rotation and revoke this refresh family."""
        if not await self.auth_repo.lock_active_user(user_id):
            return
        await self.auth_repo.revoke_family(session_id)
        await self.audit_service.log_action(
            action="TOKEN_REVOKED",
            resource_type="RefreshToken",
            resource_id=session_id,
            user_id=user_id,
        )

    async def confirm_account_password(
        self, current_user: User, password: str | None
    ) -> None:
        user_id, auth_version = current_user.id, current_user.auth_version
        user = await self.auth_repo.lock_active_user(user_id)
        if (
            not user
            or user.auth_version != auth_version
            or not password
            or not user.hashed_password
            or not await verify_login_password(password, user.hashed_password)
        ):
            raise AccessDeniedError(
                "Confirm your current password to continue.",
                code="REAUTHENTICATION_REQUIRED",
            )

    async def delete_account(self, user: User, password: str) -> None:
        await self.confirm_account_password(user, password)
        await self.auth_repo.invalidate_sessions(user.id)
        await self.user_service.repo.update(
            user.id,
            hashed_password=None,
            verification_token=None,
            verification_token_expires_at=None,
            reset_password_token=None,
            reset_token_expires_at=None,
            is_active=False,
        )
        await self.user_service.soft_delete(user.id)

    async def change_password(
        self, user_id: int, current_password: str, new_password: str
    ) -> None:
        """Change user password and revoke all active refresh tokens."""
        if not await self.auth_repo.lock_active_user(user_id):
            raise InvalidCredentialsError()
        await self.user_service.change_password(user_id, current_password, new_password)
        await self.auth_repo.invalidate_sessions(user_id)

    async def forgot_password(self, email: str) -> None:
        """Commit the reset token and its delivery request together."""
        user = await self.user_service.repo.get_by_email(email, lock=True)
        if not user:
            return

        expires_at = datetime.now(UTC) + timedelta(hours=1)
        message = queue_account_email(self.db, user.id, "reset-password", expires_at)
        token = account_email_token(message.id, message.kind)
        await self.user_service.repo.update(
            user.id,
            reset_password_token=hash_refresh_token(token),
            reset_token_expires_at=expires_at,
        )

        await self.audit_service.log_action(
            action="FORGOT_PASSWORD_REQUESTED",
            resource_type="User",
            resource_id=user.id,
            user_id=user.id,
        )

    async def reset_password(self, token: str, new_password: str) -> None:
        """Validate reset token, update password, and revoke all active refresh tokens."""
        user = await self.user_service.repo.get_by_reset_token(token)
        if not user:
            raise InvalidTokenError("Invalid or expired password reset token")

        if (
            not user.reset_token_expires_at
            or user.reset_token_expires_at <= datetime.now(UTC)
        ):
            raise InvalidTokenError("Password reset token has expired")

        hashed = await asyncio.to_thread(hash_password, new_password)
        await self.user_service.repo.update(
            user.id,
            hashed_password=hashed,
            reset_password_token=None,
            reset_token_expires_at=None,
        )
        await self.auth_repo.invalidate_sessions(user.id)

        await self.audit_service.log_action(
            action="PASSWORD_RESET_SUCCESS",
            resource_type="User",
            resource_id=user.id,
            user_id=user.id,
        )

    async def verify_email(self, token: str) -> None:
        """Verify user email via token."""
        user = await self.user_service.repo.get_by_verification_token(token)
        if (
            not user
            or not user.verification_token_expires_at
            or user.verification_token_expires_at <= datetime.now(UTC)
        ):
            raise InvalidTokenError("Invalid verification token")

        await self.user_service.repo.update(
            user.id,
            is_verified=True,
            verification_token=None,
            verification_token_expires_at=None,
        )

        await self.audit_service.log_action(
            action="EMAIL_VERIFIED",
            resource_type="User",
            resource_id=user.id,
            user_id=user.id,
        )

    async def resend_verification(
        self, email: str, *, confirm_delivery: bool = False
    ) -> bool:
        """Queue registration mail or confirm SMTP acceptance for an explicit resend."""
        user = await self.user_service.repo.get_by_email(email, lock=True)
        if not user or user.is_verified:
            return False
        if confirm_delivery and (not settings.SMTP_HOST or not settings.SMTP_FROM):
            raise ServiceUnavailableError("verification email service")

        expires_at = datetime.now(UTC) + timedelta(days=1)
        message = queue_account_email(
            self.db, user.id, "verify-email", expires_at, immediate=confirm_delivery
        )
        token = account_email_token(message.id, message.kind)
        await self.user_service.repo.update(
            user.id,
            verification_token=hash_refresh_token(token),
            verification_token_expires_at=expires_at,
        )

        if confirm_delivery:
            from app.worker.tasks import _send_email

            await self.db.commit()
            if not await process_account_email(
                self.db, _send_email, message_id=message.id
            ):
                raise ServiceUnavailableError("verification email service")
        return True
