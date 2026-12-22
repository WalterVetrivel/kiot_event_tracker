"""Stops other websites from making changes through a signed-in browser."""

from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.errors import ApiError, error_response

READ_ONLY = {"GET", "HEAD", "OPTIONS"}


class SameOriginMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] not in READ_ONLY:
            headers = Headers(scope=scope)
            # Browsers always send Origin with a change. Tools such as curl do not, and they
            # hold no cookie from the browser, so they are no risk.
            origin = headers.get("origin")
            if origin is not None and urlsplit(origin).netloc != headers.get("host"):
                error = ApiError(403, "wrong_origin", "This request came from another website.")
                await error_response(error)(scope, receive, send)
                return
        await self.app(scope, receive, send)
