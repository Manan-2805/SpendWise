from ipaddress import ip_address

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import settings


class TrustedProxyMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and (peer := scope.get("client")):
            try:
                address = ip_address(peer[0])
                if any(
                    address in network for network in settings.TRUSTED_PROXY_NETWORKS
                ):
                    forwarded = Headers(scope=scope).getlist("x-spendwise-client-ip")
                    if len(forwarded) == 1 and "%" not in forwarded[0]:
                        scope = {**scope, "client": (str(ip_address(forwarded[0])), 0)}
            except ValueError:
                pass
        await self.app(scope, receive, send)
