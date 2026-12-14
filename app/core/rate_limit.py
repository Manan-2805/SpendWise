from fastapi import Request
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.core.config import settings

storage_options = {"socket_connect_timeout": 0.25, "socket_timeout": 0.25}
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=str(settings.REDIS_URL),
    storage_options=storage_options,  # type: ignore[arg-type]  # Redis requires numeric timeouts.
    default_limits=[settings.RATE_LIMIT_DEFAULT],
    strategy="fixed-window",
)


def custom_rate_limit_handler(_: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Too many requests - please slow down",
            "code": "RATE_LIMIT_EXCEEDED",
            "retry_after": getattr(exc, "retry_after", None),
        },
    )


def rate_limit_unavailable(_: Request, _exc: RedisError) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Rate limiting is temporarily unavailable",
            "code": "SERVICE_UNAVAILABLE",
        },
        headers={"Retry-After": str(settings.OVERLOAD_RETRY_AFTER_SECONDS)},
    )
