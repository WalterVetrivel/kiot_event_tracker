"""Refuses oversized requests before any of the body is stored."""

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.errors import ApiError, error_response

MAX_FILE_BYTES = 25 * 1024 * 1024
# Leaves room for the other form fields around a file of the largest size.
MAX_BODY_BYTES = MAX_FILE_BYTES + 64 * 1024


def too_large() -> ApiError:
    return ApiError(413, "file_too_large", "This file is over 25 MB. Choose a smaller one.")


class BodyLimitMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            headers = Headers(scope=scope)
            length = headers.get("content-length")
            # Browsers always give the length. Without it, the size is unknown until too late.
            if "transfer-encoding" in headers:
                error = ApiError(411, "length_required", "The size of the request is missing.")
                return await error_response(error)(scope, receive, send)
            if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
                return await error_response(too_large())(scope, receive, send)
        await self.app(scope, receive, send)
