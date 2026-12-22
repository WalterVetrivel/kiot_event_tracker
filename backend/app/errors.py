"""The one error shape that every API route returns."""

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


class ApiError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        fields: dict[str, str] | None = None,
        current: object | None = None,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields
        # The event as it is now, when someone else changed it first.
        self.current = current
        self.retry_after = retry_after  # Seconds to wait, when a limit is reached.


def error_body(error: ApiError) -> dict[str, object]:
    body: dict[str, object] = {"code": error.code, "message": error.message}
    if error.fields:
        body["fields"] = error.fields
    if error.current is not None:
        body["current"] = jsonable_encoder(error.current)
    if error.retry_after is not None:
        body["retry_after"] = error.retry_after
    return body


def error_response(error: ApiError) -> JSONResponse:
    return JSONResponse({"error": error_body(error)}, status_code=error.status)


def plain(problem: dict) -> str:
    """Says what to do, instead of what Pydantic calls it."""
    limits = problem.get("ctx", {})
    match problem["type"]:
        case "missing":
            return "This is needed."
        case "string_too_short":
            return f"Enter at least {limits['min_length']} characters."
        case "string_too_long":
            return f"Use at most {limits['max_length']} characters."
        case "date_from_datetime_parsing" | "date_parsing" | "date_type":
            return "Enter a date."
        case "greater_than_equal":
            return f"Enter {limits['ge']} or more."
        case "less_than_equal":
            return f"Enter {limits['le']} or less."
        case "int_parsing" | "int_type" | "int_from_float":
            return "Enter a whole number."
        case "literal_error" | "enum":
            return "Choose one of the listed options."
    return problem["msg"].removeprefix("Value error, ")


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(_: Request, exc: ApiError) -> JSONResponse:
        return error_response(exc)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        fields = {".".join(str(part) for part in e["loc"][1:]): plain(e) for e in exc.errors()}
        return error_response(
            ApiError(422, "validation_failed", "Check the highlighted fields.", fields)
        )

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        code = {404: "not_found", 405: "wrong_method"}.get(exc.status_code, "request_failed")
        response = error_response(ApiError(exc.status_code, code, str(exc.detail)))
        response.headers.update(exc.headers or {})
        return response
