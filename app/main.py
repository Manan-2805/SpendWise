from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any
from urllib.parse import urlsplit

import structlog
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from redis.exceptions import (
    AuthenticationError as RedisAuthenticationError,
)
from redis.exceptions import (
    BusyLoadingError,
    RedisError,
    ResponseError,
)
from redis.exceptions import (
    ConnectionError as RedisConnectionError,
)
from redis.exceptions import (
    TimeoutError as RedisTimeoutError,
)
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from sqlalchemy.exc import IntegrityError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.responses import overload_response
from app.api.v1.router import api_v1_router
from app.core.config import settings
from app.core.exceptions import OverloadedError, SpendWiseError
from app.core.health import monitor_readiness
from app.core.logging import configure_logging
from app.core.rate_limit import (
    custom_rate_limit_handler,
    limiter,
    rate_limit_unavailable,
)
from app.core.redis import close_redis
from app.core.security import clear_auth_cookies
from app.core.tracing import setup_tracing
from app.db.session import engine
from app.middleware.correlation import CorrelationIDMiddleware
from app.middleware.logging import RequestLoggingMiddleware
from app.middleware.overload import AdmissionMiddleware
from app.middleware.proxy import TrustedProxyMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.middleware.timing import RequestTimingMiddleware

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    """
    Manage application startup and shutdown events.
    """
    # Startup logging and tracing configuration
    configure_logging(debug=settings.DEBUG)
    setup_tracing(application, engine)

    try:
        async with monitor_readiness() as readiness:
            application.state.readiness = readiness
            logger.info(
                "application_started",
                app_name=settings.APP_NAME,
                version=settings.APP_VERSION,
                debug=settings.DEBUG,
            )
            yield
    finally:
        await close_redis()
        await engine.dispose()
        logger.info("application_shutdown")


def create_application() -> FastAPI:
    """
    Application factory — creates and configures the FastAPI instance.
    """
    application = FastAPI(
        title=settings.APP_NAME,
        description="Personal expense tracker REST API",
        version=settings.APP_VERSION,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    application.state.limiter = limiter
    application.add_exception_handler(RateLimitExceeded, custom_rate_limit_handler)  # type: ignore[arg-type]
    # SlowAPI looks up the concrete exception type when checking a default limit.
    for error in (
        RedisError,
        RedisConnectionError,
        RedisAuthenticationError,
        RedisTimeoutError,
        BusyLoadingError,
        ResponseError,
    ):
        application.add_exception_handler(error, rate_limit_unavailable)  # type: ignore[arg-type]
    application.add_middleware(SlowAPIMiddleware)
    application.add_middleware(
        AdmissionMiddleware,
        limit=settings.MAX_IN_FLIGHT_REQUESTS,
        api_prefix=settings.API_V1_PREFIX,
    )

    # CORS configuration
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Correlation-ID",
            "X-Requested-With",
        ],
        expose_headers=["X-Process-Time", "X-Correlation-ID", "Retry-After"],
        max_age=600,
    )

    trusted_hosts = list(settings.TRUSTED_HOSTS)
    if settings.ENVIRONMENT == "production" and (
        frontend_host := urlsplit(settings.FRONTEND_URL).hostname
    ):
        trusted_hosts.append(frontend_host)
    if trusted_hosts:
        application.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=[*trusted_hosts, "localhost", "127.0.0.1"],
        )

    # Metrics instrumentation
    Instrumentator().instrument(application).expose(
        application, tags=["Metrics"], include_in_schema=settings.DEBUG
    )

    # ASGI Custom Middleware (Order of execution: CorrelationID -> Timing -> Logging -> SecurityHeaders)
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RequestLoggingMiddleware)
    application.add_middleware(RequestTimingMiddleware)
    application.add_middleware(CorrelationIDMiddleware)
    application.add_middleware(TrustedProxyMiddleware)

    # API Routes
    application.include_router(
        api_v1_router,
        prefix=settings.API_V1_PREFIX,
    )

    # Exception mapping rules
    @application.exception_handler(OverloadedError)
    @application.exception_handler(PoolTimeoutError)
    async def overload_exception_handler(
        request: Request, _: OverloadedError | PoolTimeoutError
    ) -> JSONResponse:
        return overload_response(request)

    @application.exception_handler(SpendWiseError)
    async def spendwise_exception_handler(
        request: Request, exc: SpendWiseError
    ) -> JSONResponse:
        response = JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.message,
                "code": exc.code,
                "request_id": getattr(request.state, "correlation_id", None),
            },
        )
        if getattr(request.state, "clear_auth_cookies", False):
            clear_auth_cookies(response)
        return response

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors: list[dict[str, Any]] = []
        for error in exc.errors():
            field: str = ".".join(str(loc) for loc in error["loc"] if loc != "body")
            errors.append(
                {
                    "field": field,
                    "message": error["msg"],
                    "type": error["type"],
                }
            )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "detail": "Request validation failed",
                "code": "VALIDATION_ERROR",
                "errors": errors,
            },
        )

    @application.exception_handler(IntegrityError)
    async def integrity_exception_handler(
        _: Request, exc: IntegrityError
    ) -> JSONResponse:
        unique_conflict = getattr(exc.orig, "sqlstate", None) == "23505"
        return JSONResponse(
            status_code=409 if unique_conflict else 422,
            content={
                "detail": "The change conflicts with stored data",
                "code": "CONFLICT",
            },
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error(
            "unhandled_exception",
            path=str(request.url.path),
            method=request.method,
            error_type=type(exc).__name__,
            request_id=getattr(request.state, "correlation_id", None),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "An unexpected error occurred",
                "code": "INTERNAL_SERVER_ERROR",
            },
        )

    return application


app: FastAPI = create_application()
