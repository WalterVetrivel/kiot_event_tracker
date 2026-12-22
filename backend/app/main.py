from pathlib import Path

from fastapi import FastAPI
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api import health
from app.config import PROJECT_DIR
from app.errors import install_error_handlers
from app.web import install_web_app


def create_app(build_dir: Path = PROJECT_DIR / "frontend" / "build") -> FastAPI:
    app = FastAPI(title="KIOT Event Tracker")
    # Refuses requests that reach the laptop under any other name.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    install_error_handlers(app)
    app.include_router(health.router, prefix="/api")
    install_web_app(app, build_dir)
    return app


app = create_app()
