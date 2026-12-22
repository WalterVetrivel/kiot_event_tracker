"""Starts the app with `python -m app`."""

import sys

import uvicorn
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import make_engine, update_tables
from app.seed import add_sample_data, is_empty


def prepare_database() -> None:
    settings = get_settings()
    engine = make_engine(settings.data_dir)
    update_tables(engine)
    if settings.demo_login:
        with Session(engine) as session, session.begin():
            if is_empty(session):
                add_sample_data(session)
    engine.dispose()


def main() -> None:
    try:
        settings = get_settings()
    except ValidationError as error:
        problems = "\n".join(f"- {e['msg'].removeprefix('Value error, ')}" for e in error.errors())
        sys.exit(f"A setting in .env needs attention:\n{problems}")
    prepare_database()
    host = "127.0.0.1" if settings.host == "localhost" else settings.host
    uvicorn.run("app.main:create_app", factory=True, host=host, port=settings.port)


if __name__ == "__main__":
    main()
