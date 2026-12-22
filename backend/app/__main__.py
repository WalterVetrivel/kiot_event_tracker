"""Starts the app with `python -m app`. It listens only on this laptop."""

import uvicorn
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


if __name__ == "__main__":
    prepare_database()
    uvicorn.run("app.main:app", host="127.0.0.1", port=get_settings().port)
