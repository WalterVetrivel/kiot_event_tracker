from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import Engine
from sqlalchemy.orm import Session
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api import assistant, auth, documents, events, health, lists, reports
from app.api.deps import SESSION_COOKIE
from app.config import PROJECT_DIR, get_settings
from app.db import make_engine
from app.errors import ApiError, error_response, install_error_handlers
from app.limits import BodyLimitMiddleware
from app.origin import SameOriginMiddleware
from app.services import sign_in
from app.services.events import VersionConflict
from app.services.worker import Worker
from app.web import install_web_app


def add_routes(app: FastAPI) -> None:
    for area in (health, auth, lists, events, documents, assistant, reports):
        app.include_router(area.router, prefix="/api")


def answer_version_conflict(request: Request, conflict: VersionConflict) -> JSONResponse:
    with Session(request.app.state.engine) as db:
        person = sign_in.find_person(db, request.cookies.get(SESSION_COOKIE, ""))
        try:
            assert person
            return error_response(events.conflict(db, person, conflict.event_id))
        except ApiError as gone:
            return error_response(gone)


@asynccontextmanager
async def run_worker(app: FastAPI) -> AsyncIterator[None]:
    app.state.worker.start()
    yield
    app.state.worker.stop()


def create_app(
    engine: Engine | None = None, build_dir: Path = PROJECT_DIR / "frontend" / "build"
) -> FastAPI:
    app = FastAPI(title="KIOT Event Tracker", lifespan=run_worker)
    app.state.engine = engine or make_engine(get_settings().data_dir)
    app.state.worker = Worker(app.state.engine)
    app.add_middleware(BodyLimitMiddleware)
    app.add_middleware(SameOriginMiddleware)
    # Refuses requests that reach the laptop under any other name.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    install_error_handlers(app)
    app.add_exception_handler(VersionConflict, answer_version_conflict)
    add_routes(app)
    install_web_app(app, build_dir)
    return app
