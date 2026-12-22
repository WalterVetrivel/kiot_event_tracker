from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import Engine

from app.config import PROJECT_DIR, Settings
from app.errors import install_error_handlers
from app.main import create_app


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"app": "kiot-event-tracker", "status": "ok"}


def test_unknown_api_address_uses_the_error_shape(client: TestClient) -> None:
    response = client.get("/api/nothing")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_form_errors_name_the_field() -> None:
    app = FastAPI()
    install_error_handlers(app)

    @app.get("/items")
    def items(page: int) -> int:
        return page

    response = TestClient(app).get("/items?page=x")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_failed"
    assert "page" in response.json()["error"]["fields"]


@pytest.mark.parametrize("path", ["/", "/calendar", "/reports/4"])
def test_pages_open_the_svelte_app(client: TestClient, path: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert response.text == "<h1>App</h1>"
    assert response.headers["cache-control"] == "no-cache"


def test_built_files(client: TestClient) -> None:
    script = client.get("/_app/immutable/a1.js")
    assert script.headers["content-type"].startswith("text/javascript")
    assert "immutable" in script.headers["cache-control"]
    assert client.get("/robots.txt").text == "robots"
    assert client.get("/_app/immutable/old.js").status_code == 404


@pytest.mark.parametrize("path", ["/%2e%2e/secret.txt", "/..%2fsecret.txt", "/%2e%2e%5csecret.txt"])
def test_files_outside_the_build_are_never_served(client: TestClient, path: str) -> None:
    assert "secret" not in client.get(path).text


def test_other_host_names_are_refused(client: TestClient) -> None:
    client.base_url = "http://example.com"
    assert client.get("/api/health").status_code == 400


def test_missing_build_says_what_to_do(engine: Engine, tmp_path: Path) -> None:
    client = TestClient(create_app(engine, tmp_path / "none"), base_url="http://localhost")
    response = client.get("/")
    assert response.status_code == 503
    assert "start.ps1" in response.text


def test_env_example_is_valid_and_has_no_key() -> None:
    settings = Settings(_env_file=PROJECT_DIR / ".env.example")
    assert settings.demo_login is True
    assert settings.data_dir == PROJECT_DIR / "data"
    assert settings.groq_api_key.get_secret_value() == ""
    assert settings.tesseract_path == r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def test_demo_sign_in_never_leaves_the_laptop() -> None:
    with pytest.raises(ValidationError, match="HOST=localhost"):
        Settings(_env_file=None, host="0.0.0.0", demo_login=True)
    assert Settings(_env_file=None, host="0.0.0.0", demo_login=False).host == "0.0.0.0"
