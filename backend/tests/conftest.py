from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.db import make_engine, update_tables
from app.main import create_app
from app.seed import add_sample_data


@pytest.fixture
def build_dir(tmp_path: Path) -> Path:
    build = tmp_path / "build"
    (build / "_app" / "immutable").mkdir(parents=True)
    (build / "200.html").write_text("<h1>App</h1>")
    (build / "robots.txt").write_text("robots")
    (build / "_app" / "immutable" / "a1.js").write_text("export {}")
    (tmp_path / "secret.txt").write_text("secret")
    return build


@pytest.fixture
def engine(tmp_path: Path):
    engine = make_engine(tmp_path / "data")
    update_tables(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def seeded(engine: Engine) -> Engine:
    with Session(engine) as session, session.begin():
        add_sample_data(session)
    return engine


@pytest.fixture
def client(seeded: Engine, build_dir: Path) -> TestClient:
    return TestClient(create_app(seeded, build_dir), base_url="http://localhost")
