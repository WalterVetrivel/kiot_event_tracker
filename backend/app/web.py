"""Serves the built Svelte app."""

import mimetypes
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, PlainTextResponse, Response

from app.errors import ApiError

# Windows can be set up to call JavaScript plain text, which browsers refuse to run.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")


def install_web_app(app: FastAPI, build_dir: Path) -> None:
    """Add this after every API route, because it answers all remaining paths."""
    build_dir = build_dir.resolve()

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def web_app(path: str) -> Response:
        if path == "api" or path.startswith("api/"):
            raise ApiError(404, "not_found", "There is nothing at this address.")

        file = (build_dir / path).resolve()
        if file.is_relative_to(build_dir) and file.is_file():
            # Files in this folder have a new name whenever their content changes.
            lasting = path.startswith("_app/immutable/")
            cache = "public, max-age=31536000, immutable" if lasting else "no-cache"
            return FileResponse(file, headers={"Cache-Control": cache})

        if path.startswith("_app/"):
            return PlainTextResponse("Not found", status_code=404)

        # Any other path is a page, and the Svelte app decides what to show.
        page = build_dir / "200.html"
        if not page.is_file():
            return PlainTextResponse(
                "The web app has not been built. Run start.ps1.", status_code=503
            )
        return FileResponse(page, headers={"Cache-Control": "no-cache"})
