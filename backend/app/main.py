from pathlib import Path

from fastapi import FastAPI
from sqlalchemy import Engine
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api import auth, health
from app.config import PROJECT_DIR, get_settings
from app.db import make_engine
from app.errors import install_error_handlers
from app.origin import SameOriginMiddleware
from app.web import install_web_app


def add_routes(app: FastAPI) -> None:
    for area in (health, auth):
        app.include_router(area.router, prefix="/api")


def create_app(
    engine: Engine | None = None, build_dir: Path = PROJECT_DIR / "frontend" / "build"
) -> FastAPI:
    app = FastAPI(title="KIOT Event Tracker")
    app.state.engine = engine or make_engine(get_settings().data_dir)
    app.add_middleware(SameOriginMiddleware)
    # Refuses requests that reach the laptop under any other name.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    install_error_handlers(app)
    add_routes(app)
    install_web_app(app, build_dir)
    return app
