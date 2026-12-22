import os
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import make_engine, update_tables
from app.main import create_app
from app.seed import add_sample_data
from app.services import reading
from tests.helpers import Person

# The search model is never downloaded for tests.
os.environ["HF_HUB_OFFLINE"] = "1"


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


@pytest.fixture(scope="session")
def sample_data(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The demo's starting data, made once and copied for each test."""
    folder = tmp_path_factory.mktemp("sample") / "data"
    engine = make_engine(folder)
    update_tables(engine)
    with Session(engine) as session, session.begin():
        add_sample_data(session)
    engine.dispose()
    return folder


@pytest.fixture
def seeded(sample_data: Path, tmp_path: Path):
    shutil.copytree(sample_data, tmp_path / "data")
    engine = make_engine(tmp_path / "data")
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def read_data(sample_data: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The starting data with the text of every file read, which takes a few seconds."""
    folder = tmp_path_factory.mktemp("read") / "data"
    shutil.copytree(sample_data, folder)
    engine = make_engine(folder)
    while reading.read_next(engine):
        pass
    engine.dispose()
    return folder


@pytest.fixture
def read(read_data: Path, tmp_path: Path):
    shutil.copytree(read_data, tmp_path / "data")
    engine = make_engine(tmp_path / "data")
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def no_real_models(monkeypatch: pytest.MonkeyPatch):
    """A key in .env or a running Ollama must not change what the tests do."""
    monkeypatch.setattr(get_settings(), "groq_api_key", SecretStr(""))
    monkeypatch.setattr(get_settings(), "ollama_url", "http://127.0.0.1:9")


@pytest.fixture
def client(seeded: Engine, build_dir: Path) -> TestClient:
    return TestClient(create_app(seeded, build_dir), base_url="http://localhost")


@pytest.fixture
def people(seeded: Engine, build_dir: Path):
    """Signs in as anyone, each in a browser of their own."""
    app = create_app(seeded, build_dir)
    signed_in: dict[int, Person] = {}

    def person(user_id: int) -> Person:
        if user_id not in signed_in:
            signed_in[user_id] = Person(app, user_id)
        return signed_in[user_id]

    return person
