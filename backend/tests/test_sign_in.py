import hashlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, update
from sqlalchemy.orm import Session

from app.api import auth
from app.config import Settings
from app.models import LoginSession, User

HOD, FACULTY = 1, 2


def sign_in(client: TestClient, user_id: int):
    return client.post("/api/auth/login", json={"user_id": user_id})


def test_people_are_grouped_with_the_hod_first(client: TestClient) -> None:
    departments = client.get("/api/auth/people").json()
    assert len(departments) == 9
    assert departments[0]["code"] == "CSE"
    assert departments[0]["people"][0]["name"] == "Mr. T. Karthikeyan"
    for department in departments:
        assert [p["is_hod"] for p in department["people"]].count(True) == 1
        assert department["people"][0]["is_hod"]


def test_a_department_added_later_has_nobody_to_choose(client: TestClient, seeded: Engine) -> None:
    with Session(seeded) as session, session.begin():
        session.execute(update(User).where(User.department_id == 9).values(active=False))
    assert len(client.get("/api/auth/people").json()) == 8


def test_signing_in_and_out(client: TestClient) -> None:
    assert client.get("/api/auth/me").json()["error"]["code"] == "not_signed_in"

    response = sign_in(client, HOD)
    assert response.json()["is_hod"] is True
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "max-age=43200" in cookie

    me = client.get("/api/auth/me").json()
    assert me["name"] == "Mr. T. Karthikeyan"
    assert me["department"]["code"] == "CSE"

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_only_the_hash_of_the_token_is_stored(client: TestClient, seeded: Engine) -> None:
    sign_in(client, FACULTY)
    token = client.cookies["kiot_session"]
    with Session(seeded) as session:
        stored = session.scalars(select(LoginSession.token_hash)).all()
    assert stored == [hashlib.sha256(token.encode()).hexdigest()]


def test_switching_person_ends_the_old_session(client: TestClient, seeded: Engine) -> None:
    sign_in(client, FACULTY)
    old_token = client.cookies["kiot_session"]
    assert sign_in(client, HOD).json()["is_hod"] is True
    assert client.cookies["kiot_session"] != old_token
    with Session(seeded) as session:
        assert len(session.scalars(select(LoginSession)).all()) == 1


def test_sessions_end_after_twelve_hours(client: TestClient, seeded: Engine) -> None:
    sign_in(client, FACULTY)
    with Session(seeded) as session, session.begin():
        session.execute(update(LoginSession).values(expires_at="2026-01-01T00:00:00Z"))
    assert client.get("/api/auth/me").status_code == 401


def test_unknown_and_inactive_people_cannot_sign_in(client: TestClient, seeded: Engine) -> None:
    assert sign_in(client, 999).status_code == 404
    sign_in(client, FACULTY)
    with Session(seeded) as session, session.begin():
        session.execute(update(User).where(User.id == FACULTY).values(active=False))
    assert client.get("/api/auth/me").status_code == 401
    assert sign_in(client, FACULTY).status_code == 404


def test_demo_sign_in_can_be_turned_off(client: TestClient, monkeypatch) -> None:
    settings = Settings(_env_file=None, demo_login=False)
    monkeypatch.setattr(auth, "get_settings", lambda: settings)
    assert client.get("/api/auth/people").status_code == 404
    assert sign_in(client, HOD).status_code == 404


@pytest.mark.parametrize("origin", ["https://example.com", "http://localhost:9999", "null"])
def test_other_websites_cannot_make_changes(client: TestClient, origin: str) -> None:
    body = {"user_id": HOD}
    response = client.post("/api/auth/login", json=body, headers={"Origin": origin})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "wrong_origin"
    own = client.post("/api/auth/login", json=body, headers={"Origin": "http://localhost"})
    assert own.status_code == 200
