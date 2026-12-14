from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_db
from app.core.rate_limit import limiter
from app.core.security import clear_auth_cookies
from app.models.user import User
from app.schemas.auth import PasswordChangeRequest
from app.schemas.user import AccountDeleteRequest, UserResponse, UserUpdate
from app.services.auth import AuthService
from app.services.user import UserService

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """Get current authenticated user's profile."""
    return current_user


@router.patch("/me", response_model=UserResponse)
@limiter.limit("5/minute")
async def update_me(
    request: Request,  # noqa: ARG001
    response: Response,
    data: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db, scope="function"),
) -> UserResponse:
    """Update current user's profile."""
    email_changed = bool(data.email and data.email.lower() != current_user.email)
    if data.email is not None:
        await AuthService(db).confirm_account_password(
            current_user, data.current_password
        )
    user_service = UserService(db)
    updated_user: UserResponse = await user_service.update(current_user.id, data)
    if email_changed:
        clear_auth_cookies(response)
    return updated_user


@router.post("/me/password")
@limiter.limit("3/minute")
async def change_password(
    request: Request,  # noqa: ARG001
    data: PasswordChangeRequest,
    response: Response,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db, scope="function"),
) -> dict[str, str]:
    """Change current user's password."""
    await AuthService(db).change_password(
        current_user.id,
        data.current_password,
        data.new_password,
    )
    clear_auth_cookies(response)
    return {"message": "Password changed successfully"}


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("3/minute")
async def delete_me(
    request: Request,  # noqa: ARG001
    response: Response,
    data: AccountDeleteRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db, scope="function"),
) -> None:
    """Soft delete current user's account."""
    await AuthService(db).delete_account(current_user, data.current_password)
    clear_auth_cookies(response)
