from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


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
def client(build_dir: Path) -> TestClient:
    return TestClient(create_app(build_dir), base_url="http://localhost")
